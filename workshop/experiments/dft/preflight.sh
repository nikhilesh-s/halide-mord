#!/bin/bash
# Login-node preflight for the DFT reruns E09-E11. Run from anywhere:  workshop/experiments/dft/preflight.sh
# Checks QE_PYTHON, the QE binaries, the SSSP pseudopotentials (md5 against sssp.json), the plan structures every job
# needs, and the original results that the restarts and post-steps read. Prints a MISSING list; exit 1 if non-empty.
# Takes the job lists from the scripts' own DRY_RUN output, so it cannot drift from what the jobs run.
cd "$(dirname "$0")/.." || exit 1
export SLURM_SUBMIT_DIR=$PWD
source common/config.sh
source common/guards.sh
QE_BIN=${QE_BIN:-$(dirname "$QE_PYTHON")}
MISSING=()
miss() { MISSING+=("$1"); echo "MISSING: $1"; }

echo "== QE environment"
if [ -x "$QE_PYTHON" ] && "$QE_PYTHON" -c 'import ase, numpy; print("ok: QE_PYTHON with ase", ase.__version__, "numpy", numpy.__version__)'; then
  PY=$QE_PYTHON
else
  miss "QE_PYTHON with ase+numpy ($QE_PYTHON)"; PY=python3
fi
for b in pw.x mpirun; do if [ -x "$QE_BIN/$b" ]; then echo "ok: $QE_BIN/$b"; else miss "QE binary $QE_BIN/$b"; fi; done
if [ -x "$QE_BIN/pw.x" ]; then
  v=$(timeout 60 "$QE_BIN/pw.x" < /dev/null 2>&1 | grep -m1 -o "PWSCF v[.0-9]*")
  echo "   pw.x reports ${v:-no version}; the original runs used PWSCF v.7.5"
fi
command -v flock >/dev/null || miss "flock (util-linux) on PATH"
if in_data_orig "$OUT_ROOT"; then miss "OUT_ROOT ($OUT_ROOT) must not be inside an original DATA_ROOT subfolder (${DATA_ORIG_DIRS[*]})"; fi
if mkdir -p "$OUT_ROOT" 2>/dev/null && [ -w "$OUT_ROOT" ]; then echo "ok: OUT_ROOT $OUT_ROOT writable"; else miss "writable OUT_ROOT $OUT_ROOT"; fi

echo "== Structures, pseudopotentials and original results"
dry=$(mktemp)
for s in dft/E[0-9][0-9]_*.sbatch; do echo "SCRIPT $s"; DRY_RUN=1 bash "$s"; done > "$dry"
out=$(DFT_DIR=$DATA_ROOT/dft DFT_PLAN=$MATSCI_SRC/dft/dft_plan.json SNAP=$MATSCI_SRC/dft "$PY" - "$dry" <<'EOF'
import hashlib, json, os, sys
D, S = os.environ["DFT_DIR"], os.environ["SNAP"]
plan = json.load(open(os.environ["DFT_PLAN"]))
jobs = {j["id"]: (i, j) for i, j in enumerate(plan["jobs"])}
cands = {c["id"]: c for c in plan["candidates"]}
live_plan = json.load(open(f"{D}/dft_plan.json")) if os.path.exists(f"{D}/dft_plan.json") else None
live_jobs = {j["id"]: j for j in live_plan["jobs"]} if live_plan else {}
sssp = json.load(open(f"{D}/sssp.json")) if os.path.exists(f"{D}/sssp.json") else None
if sssp is None: print(f"MISSING {D}/sssp.json")
miss = lambda m: print("MISSING", m)
symbols = "X H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi".split()
need_ids, script = set(), None
def load(p):
    return json.load(open(p)) if os.path.exists(p) else None
for line in open(sys.argv[1]):
    w = line.split()
    if not w: continue
    if w[0] == "SCRIPT": script = w[1]
    if w[0] == "JOB":
        f = dict(x.split("=", 1) for x in w[1:])
        i, jid = int(f["index"]), f["id"]
        if i >= len(plan["jobs"]) or plan["jobs"][i]["id"] != jid: miss(f"{script}: plan index {i} is not {jid}")
        need_ids.add(jid)
        if live_plan and jid in live_jobs and live_jobs[jid]["atoms"]["positions"] != jobs[jid][1]["atoms"]["positions"]:
            print(f"WARNING {jid}: {D}/dft_plan.json has other atoms than the repo snapshot plan; the jobs use the snapshot plan")
        snap = load(f"{S}/results/{jid}.json")   # the protocol start (PREVDIR ...:results) for this job
        if snap and "final_atoms" in snap and not os.path.exists(f"{D}/results/{jid}.json"): miss(f"{D}/results/{jid}.json (protocol start geometry)")
        alt = lambda layer: f"{os.environ['OUT_ROOT']}/qe_outputs/dft/{layer}/{jid}.pw.out"   # repo copy, see README
        if os.path.exists(f"{S}/results_k2_full/{jid}.json") and not any(map(os.path.exists, [f"{D}/results_k2_full/{jid}.pw.out", alt("results_k2_full")])):
            miss(f"{D}/results_k2_full/{jid}.pw.out or {alt('results_k2_full')} (geometry to restart from)")
        if not any(map(os.path.exists, [f"{D}/results_k2/{jid}.pw.out", alt("results_k2")])):
            miss(f"{D}/results_k2/{jid}.pw.out or {alt('results_k2')} (reference for the first-SCF check)")
    if w[0] == "REACTION":
        c = cands[w[1]]
        for pid in [c["id"]] + [p for p, _ in c["products"]]:
            need_ids.add(pid)
            r = load(f"{D}/results_k2/{pid}.json")
            if not r or "energy_per_atom" not in r: miss(f"{D}/results_k2/{pid}.json with an energy (post-step)"); continue
            s = load(f"{S}/results_k2/{pid}.json")
            if s and s.get("energy_per_atom") != r["energy_per_atom"]: print(f"WARNING {pid}: results_k2 energy differs from the repo snapshot")
            if os.path.exists(f"{S}/results_k2_full/{pid}.json") and not os.path.exists(f"{D}/results_k2_full/{pid}.json"):
                miss(f"{D}/results_k2_full/{pid}.json (original relaxed energy used by dE_relaxed)")
elements = sorted({symbols[z] for jid in need_ids for z in jobs[jid][1]["atoms"]["numbers"]})
for el in elements if sssp else []:
    f = f"{D}/sssp/{sssp[el]['filename']}"
    if not os.path.exists(f): miss(f"pseudopotential {f}")
    elif hashlib.md5(open(f, "rb").read()).hexdigest() != sssp[el]["md5"]: miss(f"pseudopotential {f} with md5 {sssp[el]['md5']} (SSSP 1.3 efficiency)")
print(f"checked {len(need_ids)} structures, pseudopotentials for {' '.join(elements)}")
EOF
)
echo "$out" | grep -v "^MISSING"
while IFS= read -r m; do [ -n "$m" ] && miss "${m#MISSING }"; done < <(echo "$out" | grep "^MISSING")
rm -f "$dry"

echo "== Summary"
if [ ${#MISSING[@]} -eq 0 ]; then echo "MISSING: none. Ready: ./submit.sh E09, ./submit.sh E10, ./submit.sh E11"; echo "PREFLIGHT OK"; exit 0; fi
echo "MISSING (${#MISSING[@]}):"; printf '  - %s\n' "${MISSING[@]}"
echo "PREFLIGHT FAILED: ${#MISSING[@]} missing"; exit 1
