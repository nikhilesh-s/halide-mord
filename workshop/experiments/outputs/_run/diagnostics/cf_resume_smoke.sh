#!/bin/bash
#SBATCH -J cf_resume_smoke
#SBATCH -p all
#SBATCH -t 01:00:00
#SBATCH -c 16
#SBATCH --mem=96G
#SBATCH -x node805,node007
# Freeze/resume check for cfrl/make_cf_src.py: published arm, seed 44, 3 epochs.
#   A, C: uninterrupted (C measures run-to-run GPU noise);  B: frozen after epoch 1, resumed for epochs 2-3.
set -eo pipefail
cd /n/fs/scratch/ak8686/matsci-rl/workshop/experiments
export SLURM_SUBMIT_DIR=$PWD MATSCI_SRC=/n/fs/scratch/ak8686/matsci-rl/workshop
source common/config.sh; source cfrl/lib.sh
nvidia-smi --query-gpu=name --format=csv,noheader; hostname
activate_cf_env
W=$OUT_ROOT/_smoke; rm -rf "$W"; mkdir -p "$W"/{A,B,C}
cf_train_cmd published 44
for i in "${!CMD[@]}"; do [ "${CMD[$i]}" = --epochs ] && CMD[$((i + 1))]=3; done
cd "$W/A"; env CF_RESUME_STATE="$W/A/state.pkl" "${CMD[@]}" > log.txt 2>&1; echo "A rc=$?"
cd "$W/B"; set +e; env CF_RESUME_STATE="$W/B/state.pkl" CF_DEADLINE=$(( $(date +%s) + 30 )) "${CMD[@]}" > log1.txt 2>&1; echo "B link1 rc=$?"; set -e
grep -h "FROZEN" log1.txt
env CF_RESUME_STATE="$W/B/state.pkl" "${CMD[@]}" > log2.txt 2>&1; echo "B link2 rc=$?"; grep -h RESUME log2.txt
cd "$W/C"; env CF_RESUME_STATE="$W/C/state.pkl" "${CMD[@]}" > log.txt 2>&1; echo "C rc=$?"
"$LOCAL_TMP/cfenv/bin/python" - "$W" <<'PY'
import glob, sys, pandas as pd
from pymatgen.core import Structure
W = sys.argv[1]
def run(x):
    d = glob.glob(f"{W}/{x}/rl_orb_s44/*/")[0]
    rows = [l.split() for l in open(d + "data.txt") if l.split() and l.split()[0].isdigit()]
    f = {e: [Structure.from_dict(eval(s)).composition.reduced_formula for s in pd.read_csv(f"{d}relaxed_structures_ehull_{e}.csv").relaxed_cif] for e in (44001, 44002, 44003)}
    return rows, f
A, B, C = run("A"), run("B"), run("C")
print("data.txt epochs A/B/C:", [r[0] for r in A[0]], [r[0] for r in B[0]], [r[0] for r in C[0]])
for name, X in (("B(resumed)", B), ("C(rerun)", C)):
    for e in (44001, 44002, 44003):
        k = sum(a == b for a, b in zip(A[1][e], X[1][e]))
        print(f"{name} vs A epoch {e}: {k}/{len(A[1][e])} formulas identical")
    print(f"{name} vs A data.txt rows identical: {[a == b for a, b in zip(A[0], X[0])]}")
PY
