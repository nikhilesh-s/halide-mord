#!/bin/bash
# EXPERIMENT: E04 | Judge audit of every new GA run (E01-E03, E05) into the rows2 / seed_level_v2 schema of Table 1 | fixes: A3, B1, B10 (A1, A6 through E05)
# GPU: none (CPU only) | MIN_VRAM_GB: 0 | PEAK_VRAM_EST: 0 GB (no GPU code: the judge energies are already in the run files; audit2.py only builds phase diagrams)
# CPU: 2 | RAM: 24G | TIME: 00:30:00 per task | ARRAY: 1-49 (49 tasks: 1-5 E01, 6-14 E02, 15-18 E03, 19-48 E05, 49 control) | GPU-HOURS: 0 (about 10 CPU-hours)
# INPUTS: $OUT_ROOT/{E01,E02,E03,E05}/runs/*.jsonl; $DATA_ROOT/ood/data/{ppd-mp.pkl.gz,wbm-summary.csv.gz,alex_hull.parquet}; $DATA_ROOT/ood/env.tar; gen-0 references $DATA_ROOT/ood/expD_mace_ensmax_fuzz_s{5..9}.jsonl, expB_*_s7.jsonl; control inputs $DATA_ROOT/ood/expB_mace_ensmax_s0.jsonl, expD_mace_ensmax_fuzz_s0{.jsonl,_fuzzlog.json} (read-only); $MATSCI_SRC/ood/paper2/gen/seed_level_v2.csv.gz
# OUTPUTS: $OUT_ROOT/E04/<E0x>/<run>.rows2.csv and <run>.seed_level_v2.csv (columns: ga/SCHEMA.md); $OUT_ROOT/E04/control/; AUDIT_OK / AUDIT_CONTROL_MATCH / GEN0_CHECK lines in the job log
# DEPENDS ON: E01, E02, E03 for tasks 1-18 and the control 49 (--array=1-18,49%16 --dependency=afterok:<E01>:<E02>:<E03>); E05 for tasks 19-48 (--array=19-48%16 --dependency=afterok:<E05>)
# PRIORITY: 1 (tasks 1-18, 49), 2 (tasks 19-48)
# ORIGINAL: ood/audit_d0/audit2.py (lines 1-49 run unchanged) and its job ood/audit_d0/audit2_job.sh (-c 2, 24G, same
#   node exclusions); per-seed aggregation of ood/paper2/assets2.py:15-22,47-51 (ga/audit_one.py). Tasks for E01 and E03
#   also compare generation-0 elites with the existing same-seed run (ga/check_gen0.py) and fail on a mismatch.
#   Task 49 (control) re-audits two EXISTING runs, expB_mace_ensmax_s0 and expD_mace_ensmax_fuzz_s0, and fails unless
#   st and st_strict equal their cells in seed_level_v2.csv.gz to 1e-9: an end-to-end check of the judge pipeline.
#SBATCH -J E04_audit
#SBATCH -p all
#SBATCH -c 2
#SBATCH --mem=24G
#SBATCH -t 00:30:00
#SBATCH -x node[004-016,020-021,023-025,105,206,302,805-808,901-902,906-909,911-917]
#SBATCH --array=1-49%16
set -eo pipefail
source "$SLURM_SUBMIT_DIR/common/config.sh"
unset OMP_NUM_THREADS   # audit2_job.sh never set it (config.sh forces 1); the GA launchers did set 1, so E01-E05 keep it

# "<experiment> <run file> [<existing run with the same seed and reward, for the gen-0 check>]", in the task order of
# E01, E02, E03 and E05 (tests/test_ga.py checks that this list equals what those jobs write), then the control.
O="$DATA_ROOT/ood"
TASKS=()
for s in 5 6 7 8 9; do TASKS+=("E01 expD_mace_ensmax_fuzz_g30_s$s.jsonl $O/expD_mace_ensmax_fuzz_s$s.jsonl"); done
for s in 21 22 23 24 25 26 27 28 29; do TASKS+=("E02 expB_mace_ensmax_s$s.jsonl"); done
for r in mace_proxy mace_ens mace_ensmax mace_proxy_refwbm; do TASKS+=("E03 expB_${r}_s7.jsonl $O/expB_${r}_s7.jsonl"); done
for s in 30 31 32 33 34 35 36 37 38 39; do
  for r in chgnet_proxy mace_ens mace_ensmax; do TASKS+=("E05 expB_${r}_s$s.jsonl"); done
done
TASKS+=("control")
if [ -n "${SLURM_ARRAY_TASK_ID:-}" ]; then
  [ "$SLURM_ARRAY_TASK_ID" -ge 1 ] && [ "$SLURM_ARRAY_TASK_ID" -le ${#TASKS[@]} ] || { echo "BAD_TASK $SLURM_ARRAY_TASK_ID"; exit 2; }
  SEL=("${TASKS[$((SLURM_ARRAY_TASK_ID - 1))]}")
else SEL=("${TASKS[@]}"); fi

export GA_DATA_DIR="$DATA_ROOT/ood" GA_AND_PY="$MATSCI_SRC/rlenv/anD.py"
AUDIT="$MLIP_PYTHON $SLURM_SUBMIT_DIR/ga/audit_one.py"
cmds=(); ins=()
for t in "${SEL[@]}"; do
  read -r src run ref <<< "$t"
  if [ "$src" = control ]; then   # existing runs, read in place (read-only); outputs only under E04/control
    for f in expB_mace_ensmax_s0 expD_mace_ensmax_fuzz_s0; do
      ins+=("$O/$f.jsonl")
      cmds+=("GA_AUDIT_OUT=$OUT_ROOT/E04/control $AUDIT $O/$f.jsonl $OUT_ROOT/E04/control/$f --expect $MATSCI_SRC/ood/paper2/gen/seed_level_v2.csv.gz")
    done
    continue
  fi
  ins+=("$OUT_ROOT/$src/runs/$run")
  cmds+=("GA_AUDIT_OUT=$OUT_ROOT/E04/$src $AUDIT $OUT_ROOT/$src/runs/$run $OUT_ROOT/E04/$src/${run%.jsonl}")
  [ -z "$ref" ] || cmds+=("$MLIP_PYTHON $SLURM_SUBMIT_DIR/ga/check_gen0.py $OUT_ROOT/$src/runs/$run $ref")
done
if [ "${DRY_RUN:-0}" = 1 ]; then
  for c in "${cmds[@]}"; do echo "GA_DATA_DIR=$GA_DATA_DIR GA_AND_PY=$GA_AND_PY MATSCI_SRC=$MATSCI_SRC $c"; done; exit 0
fi
[ -n "${SLURM_ARRAY_TASK_ID:-}" ] || { echo "REFUSE: E04 runs as an array job (./submit.sh E04 --array=...)"; exit 2; }
grep -q GA_AND_PY "$MATSCI_SRC/ood/audit_d0/audit2.py" && grep -q GA_DATA_DIR "$MATSCI_SRC/rlenv/anD.py" \
  || { echo "REFUSE: $MATSCI_SRC lacks the audit path patches; update the checkout"; exit 2; }
for f in "${ins[@]}"; do [ -s "$f" ] || { echo "MISSING_RUN $f (did its job finish?)"; exit 1; }; done
mkdir -p "$OUT_ROOT/E04/${SEL[0]%% *}"
activate_mlip_env
for c in "${cmds[@]}"; do echo "[$(date -Is)] $c"; env $c; done
