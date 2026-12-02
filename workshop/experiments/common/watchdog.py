#!/usr/bin/env python3
"""Keeps the chained reruns moving; runs as a tiny Slurm job every 10 min (common/watchdog.sbatch requeues it).

Each pass:
  1. Rebalance: a task pending on Resources/Priority whose GPU type has no node with room right now is moved (scontrol
     update TresPerNode; job_submit.lua allows gres changes) to another allowed type that has room. E05 stays on its
     preregistered 24 GB cards first (a5000, rtx_3090), then a6000.
  2. Status: $OUT_ROOT/status.txt (queue counts, chain events, control/audit/check lines from the job logs).
Read-only otherwise: it never resubmits a failed task (a chain that gives up needs a diagnosis, see chain_log.csv).
"""
import csv, glob, os, re, subprocess, time
from collections import Counter, defaultdict

OUT = os.environ.get("OUT_ROOT", f"/n/fs/scratch/{os.environ['USER']}/matsci-rerun")
EXCLUDE = {"node805", "node007"}
BIG = ["a6000", "rtx_3090", "a5000", "a40", "l40", "a100"]
CF_GPUS = ["a6000", "a40", "a100"]   # CF-RL: JAX OOM/hang on 24 GB rtx_3090 and stalls on l40 (2026-10-07)
ALLOWED = {"E05": ["a5000", "rtx_3090", "a6000"], "E06": CF_GPUS, "E07": CF_GPUS}
EXP = re.compile(r"^E\d\d_")
# Memory per link from measured peaks (sacct/seff of the September jobs): CF-RL 24-28 GB, 12-worker GA <= 28 GB,
# 18-worker GA ~40 GB. The PR asked 64-96 GB, which kept tasks off nodes that had free GPUs but little unallocated RAM.
MEM_MB = {"E01": 65536, "E02": 32768, "E03": 32768, "E05": 32768, "E06": 40960, "E07": 40960, "E08": 32768, "E12": 32768}


def mem_mb(s):
    m = re.match(r"([\d.]+)([KMGT]?)", s)
    return int(float(m.group(1)) * {"K": 1 / 1024, "M": 1, "G": 1024, "T": 1024 ** 2, "": 1}[m.group(2)]) if m else 0


def run(*a):
    return subprocess.run(a, capture_output=True, text=True).stdout


def free_nodes():
    nodes = {}
    for line in run("sinfo", "-h", "-N", "-p", "all", "-O", "NodeList:20,Gres:50,GresUsed:70,CPUsState:20,AllocMem:12,Memory:12,StateCompact:12").splitlines():
        name, gres, used, cpus, amem, mem, state = line.split()
        if name in EXCLUDE or re.sub(r"[^a-z]", "", state) not in ("idle", "mix") or not gres.startswith("gpu:"):
            continue
        _, t, tot = re.sub(r"\(.*", "", gres).split(":")[:3]
        u = int(re.sub(r"\(.*", "", used).split(":")[2])
        nodes[name] = dict(type=t, gpu=int(tot) - u, cpu=int(cpus.split("/")[1]), mem=int(mem) - int(amem))
    return nodes


def rebalance(log):
    nodes = free_nodes()
    def room(t, g, c, mb):
        return [n for n, v in nodes.items() if v["type"] == t and v["gpu"] >= g and v["cpu"] >= c and v["mem"] >= mb]
    pend = [l.split("|") for l in run("squeue", "-u", os.environ["USER"], "-h", "-t", "PD", "-p", "all",
                                      "-o", "%i|%j|%r|%b|%C|%V|%m").splitlines()]
    for jid, name, reason, tres, cpus, submit, mem in sorted(pend, key=lambda r: r[5]):
        if not EXP.match(name):
            continue
        want = MEM_MB.get(name[:3])
        if want and mem_mb(mem) > want:   # right-size memory (also for links still waiting on their predecessor)
            r = subprocess.run(["scontrol", "update", f"jobid={jid}", f"MinMemoryNode={want}"], capture_output=True, text=True)
            log.append(f"{time.strftime('%F %T')} mem {jid} {name} {mem} -> {want}M: {'ok' if r.returncode == 0 else r.stderr.strip()}")
            if r.returncode == 0:
                mem = f"{want}M"
        m = re.match(r"gres/gpu:([^:]+):(\d+)", tres)
        if not m or (reason not in ("Resources", "Priority", "None") and m.group(1) in ALLOWED.get(name[:3], BIG)):
            continue
        t, g, c, mb = m.group(1), int(m.group(2)), int(cpus), mem_mb(mem)
        allowed = ALLOWED.get(name[:3], BIG)
        if t not in allowed:   # e.g. a chain link inherited a GPU type that CF-RL cannot use: move even if it has room
            alt = next((a for a in allowed if room(a, g, c, mb)), allowed[0])
            r = subprocess.run(["scontrol", "update", f"jobid={jid}", f"TresPerNode=gres/gpu:{alt}:{g}"], capture_output=True, text=True)
            log.append(f"{time.strftime('%F %T')} move {jid} {name} {t}x{g} -> {alt}x{g} (type not allowed): {'ok' if r.returncode == 0 else r.stderr.strip()}")
            continue
        if room(t, g, c, mb):
            n = room(t, g, c, mb)[0]; nodes[n]["gpu"] -= g; nodes[n]["cpu"] -= c; nodes[n]["mem"] -= mb   # starts where it is
            continue
        for alt in ALLOWED.get(name[:3], BIG):
            fits = room(alt, g, c, mb)
            if alt != t and fits:
                r = subprocess.run(["scontrol", "update", f"jobid={jid}", f"TresPerNode=gres/gpu:{alt}:{g}"], capture_output=True, text=True)
                ok = r.returncode == 0 or "no longer pending" in r.stderr
                log.append(f"{time.strftime('%F %T')} move {jid} {name} {t}x{g} -> {alt}x{g}: {'ok' if ok else r.stderr.strip()}")
                if ok:
                    nodes[fits[0]]["gpu"] -= g; nodes[fits[0]]["cpu"] -= c; nodes[fits[0]]["mem"] -= mb
                break


def status(moves):
    q = [l.split("|") for l in run("squeue", "-u", os.environ["USER"], "-h", "-o", "%j|%T|%r").splitlines()]
    q = [r for r in q if EXP.match(r[0])]
    by = Counter((r[0][:3], r[1] if r[1] != "PENDING" else ("waiting-link" if r[2].startswith("Depend") else "PENDING")) for r in q)
    lines = [f"# matsci-rerun status {time.strftime('%F %T')}", "## queue (experiment, state): count"]
    lines += [f"{k[0]} {k[1]}: {v}" for k, v in sorted(by.items())]
    ev = defaultdict(Counter)
    try:
        for r in csv.DictReader(open(f"{OUT}/chain_log.csv")):
            ev[r["id"]][r["event"]] += 1
    except FileNotFoundError:
        pass
    lines += ["## chain links finished (experiment: events)"] + [f"{k}: {dict(v)}" for k, v in sorted(ev.items())]
    pat = re.compile(r"(CONTROL_(MATCH|MISMATCH)|AUDIT_OK|AUDIT_FAIL|GEN0_CHECK|MASK_CHECK|EPOCH0_MATCH|SCF0_|CHAIN_GAVE_UP|TRIGGER_FAIL|RUN_FAIL|TRAIN_FAIL|GPU_FAIL|ENV_FAIL|WEIGHTS_FAIL|TOO_FEW|NOT CONVERGED|accepted:|Traceback)")
    hits = []
    for f in sorted(glob.glob(f"{OUT}/E*/logs/*.out")):
        try:
            for l in open(f, errors="replace"):
                if pat.search(l) and not l.startswith("#"):
                    hits.append(f"{os.path.basename(f)}: {l.strip()[:220]}")
        except OSError:
            pass
    lines += ["## checks and failures in job logs"] + hits[-80:] + ["## GPU-type moves (last 20)"] + moves[-20:]
    open(f"{OUT}/status.txt.tmp", "w").write("\n".join(lines) + "\n")
    os.replace(f"{OUT}/status.txt.tmp", f"{OUT}/status.txt")
    return len(q)


def retry_env_faults(log, max_retries=2):
    """Downstream one-shot jobs (E04 audits, E08 evals) are not chained. When the newest log of such a task ends in an
    environment fault on its node (ENV_FAIL: node /tmp too small; GPU_FAIL; TOO_FEW_HEALTHY_GPUS), resubmit that task
    once more, avoiding the node. Result failures (AUDIT_FAIL, GEN0_CHECK FAIL, MISMATCH) are never retried."""
    rf = f"{OUT}/watchdog_retries.txt"
    done = Counter(open(rf).read().split()) if os.path.exists(rf) else Counter()
    queued = {l.split("|")[0] + "_" + l.split("|")[1] for l in run("squeue", "-u", os.environ["USER"], "-h", "-o", "%j|%K").splitlines()}
    for eid in ("E04", "E08"):
        newest = {}
        for f in glob.glob(f"{OUT}/{eid}/logs/*.out"):
            m = re.search(r"_(\d+)_(\d+)\.out$", f)
            if m and int(m.group(1)) > newest.get(m.group(2), (0, ""))[0]:
                newest[m.group(2)] = (int(m.group(1)), f)
        for idx, (jid, f) in newest.items():
            txt = open(f, errors="replace").read()
            fault = re.search(r"(ENV_FAIL|GPU_FAIL|TOO_FEW_HEALTHY_GPUS).*?on (node\d+)", txt) or re.search(r"(ENV_FAIL|GPU_FAIL).*(node\d+)", txt)
            key = f"{eid}:{idx}"
            if not fault or done[key] >= max_retries or any(q.startswith(eid) and q.endswith("_" + idx) for q in queued):
                continue
            args = ["./submit.sh", eid, f"--array={idx}"]
            if eid == "E08":
                args += ["-t", "00:30:00", "--mem=32G", "--gres=gpu:a6000:1", "-x", f"node805,node007,{fault.group(2)}"]
            else:
                args += ["-x", f"node[004-016,020-021,023-025,105,206,302,805-808,901-902,906-909,911-917],{fault.group(2)}"]
            r = subprocess.run(args, cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), capture_output=True, text=True,
                               env={k: v for k, v in os.environ.items() if not k.startswith("SLURM_") or k == "SLURM_CONF"} | {"CHAIN": "0"})
            log.append(f"{time.strftime('%F %T')} retry {key} after {fault.group(1)} on {fault.group(2)}: {r.stdout.strip() or r.stderr.strip()}")
            open(rf, "a").write(key + "\n")


if __name__ == "__main__":
    logf = f"{OUT}/watchdog_moves.log"
    moves = []
    rebalance(moves)
    retry_env_faults(moves)
    if moves:
        open(logf, "a").write("\n".join(moves) + "\n")
    allm = open(logf).read().splitlines() if os.path.exists(logf) else []
    left = status(allm)
    print(f"WATCHDOG pass done: {len(moves)} moves, {left} experiment jobs in queue")
    raise SystemExit(0 if left else 3)   # 3 = nothing left, stop requeueing
