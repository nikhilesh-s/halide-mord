#!/usr/bin/env python3
"""Submit every rerun at once, spread over whatever GPUs are free, as chains of <= 60-min links in partition "all".

  python3 launch_all.py [--dry-run] [--only E05,E07] [--tasks E05:3,7]

Per task: one chain (CHAIN=1 ./submit.sh <ID> --array=<i> ...), so tasks start independently on different nodes.
GPU types are planned from `sinfo` now: each task takes the first type in its preference list that still has a node with
enough free GPUs and CPUs; when none has room, tasks are spread round-robin over their list and queue.
Downstream jobs are not submitted here: each finished GA run queues its own E04 audit, each finished RL run its E08
evaluation (common/chain.sh chain_trigger). The two controls (E04 task 49, E08 task 10) start now.
DFT (E09-E11) are multi-day CPU jobs; one SCF step can take >40 min, so they cannot be split into 60-min links: they
keep their own walltime, which job_submit.lua routes to partition "cs".
"""
import argparse, os, re, subprocess, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
BIG = ["a6000", "rtx_3090", "a5000", "a40", "l40", "a100"]          # >= 24 GB, node /tmp large enough for the env
JOBS = [  # id, array indices, GPUs, CPUs, mem, GPU preference, links (CHAIN_MAX)
    ("E06", range(0, 2), 1, 16, "40G", ["a6000", "a40", "a100"], 6),
    ("E01", range(1, 6), 5, 30, "64G", BIG, 3),
    ("E03", range(1, 5), 2, 12, "32G", BIG, 3),
    ("E02", range(1, 10), 2, 12, "32G", BIG, 3),
    ("E05", range(1, 31), 2, 12, "32G", ["a5000", "rtx_3090", "a6000"], 3),   # PREREG: 24 GB cards first; <= 3 attempts
    ("E07", range(0, 8), 1, 16, "40G", ["a6000", "a40", "a100"], 6),
    ("E12", range(0, 1), 1, 8, "32G", BIG, 2),
]
EXCLUDE = "node805,node007"   # node-local /tmp too small for the 6.8 GB env (princeton-ionic notes)


def free_nodes():
    out = subprocess.run(["sinfo", "-h", "-N", "-p", "all", "-O", "NodeList:20,Gres:50,GresUsed:70,CPUsState:20,AllocMem:12,Memory:12,StateCompact:12"],
                         capture_output=True, text=True, check=True).stdout
    nodes = {}
    for line in out.splitlines():
        name, gres, used, cpus, amem, mem, state = line.split()
        if name in EXCLUDE.split(",") or re.sub(r"[^a-z]", "", state) not in ("idle", "mix") or not gres.startswith("gpu:"):
            continue
        _, t, tot = re.sub(r"\(.*", "", gres).split(":")[:3]
        u = int(re.sub(r"\(.*", "", used).split(":")[2])
        idle_cpu = int(cpus.split("/")[1])
        nodes[name] = dict(type=t, gpu=int(tot) - u, cpu=idle_cpu, mem=int(mem) - int(amem))
    return nodes


def plan(jobs):
    nodes, rr, out = free_nodes(), defaultdict(int), []
    for jid, idxs, g, c, mem, prefs, links in jobs:
        for i in idxs:
            pick = None
            for t in prefs:
                mb = int(mem[:-1]) * 1024
                fits = [n for n, v in nodes.items() if v["type"] == t and v["gpu"] >= g and v["cpu"] >= c and v["mem"] >= mb]
                if fits:
                    n = max(fits, key=lambda n: nodes[n]["gpu"]); nodes[n]["gpu"] -= g; nodes[n]["cpu"] -= c; nodes[n]["mem"] -= mb
                    pick = (t, "start")
                    break
            if pick is None:
                pick = (prefs[rr[jid] % len(prefs)], "queue"); rr[jid] += 1
            out.append((jid, i, g, c, mem, pick[0], pick[1], links))
    return out


def sh(cmd, env, dry):
    print("+", " ".join(cmd) if isinstance(cmd, list) else cmd, flush=True)
    if dry:
        return "DRY"
    r = subprocess.run(cmd, cwd=HERE, env=env, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout, r.stderr, file=sys.stderr); return "FAIL"
    return r.stdout.strip().splitlines()[-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", default="", help="comma list of IDs (default: everything)")
    ap.add_argument("--tasks", default="", help="ID:i,j to (re)submit only those array indices, e.g. E05:3,7")
    ap.add_argument("--no-controls", action="store_true")
    ap.add_argument("--no-dft", action="store_true")
    a = ap.parse_args()
    only = set(filter(None, a.only.split(",")))
    jobs = [j for j in JOBS if not only or j[0] in only]
    if a.tasks:
        tid, idx = a.tasks.split(":"); want = {int(x) for x in idx.split(",")}
        jobs = [(j[0], [i for i in j[1] if i in want], *j[2:]) for j in JOBS if j[0] == tid]
    base = dict(os.environ, MATSCI_SRC=os.environ.get("MATSCI_SRC", os.path.dirname(HERE)))
    log = []
    for jid, i, g, c, mem, t, how, links in plan(jobs):
        env = dict(base, CHAIN="1", CHAIN_MAX=str(links))
        j = sh(["./submit.sh", jid, f"--array={i}", "-p", "all", "-t", "01:00:00", f"--gres=gpu:{t}:{g}", "-c", str(c),
                f"--mem={mem}", "-x", EXCLUDE], env, a.dry_run)
        log.append(f"{jid}[{i}] {g}x{t} ({how}) -> {j}")
    if not a.no_controls and not a.tasks and (not only or {"E04", "E08"} & only):
        env = dict(base, CHAIN="0")
        log.append("E04[49] control -> " + sh(["./submit.sh", "E04", "--array=49"], env, a.dry_run))
        t = plan([("E08", [10], 1, 8, "32G", BIG, 1)])[0][5]
        log.append("E08[10] control -> " + sh(["./submit.sh", "E08", "--array=10", "-t", "00:30:00", f"--gres=gpu:{t}:1", "-x", EXCLUDE], env, a.dry_run))
    if not a.no_dft and not a.tasks and (not only or {"E09", "E10", "E11"} & only):
        env = dict(base, CHAIN="0")
        for d in ("E09", "E10", "E11"):
            if not only or d in only:
                log.append(f"{d} (cs, own walltime) -> " + sh(["./submit.sh", d], env, a.dry_run))
    print("\n".join(log))


if __name__ == "__main__":
    main()
