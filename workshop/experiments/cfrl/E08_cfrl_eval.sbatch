#!/bin/bash
# EXPERIMENT: E08 | eval_rl judges on every new CrystalFormer-RL run (E06 + E07) plus one control, --n 100 --every 5; Priority 1 (tasks 0-1, 10), 2 (tasks 2-9) | fixes: A5
# GPU: 1x RTX A5000 24 GB (gres a5000) or larger | MIN_VRAM_GB: 8 | PEAK_VRAM_EST: ~2 GB (estimate, basis below)
# CPU: 8 | RAM: 64G | TIME: 03:00:00 per task | ARRAY: 0-10 (11 tasks) | GPU-HOURS: ~2.75 (11 x ~0.25 h)
# INPUTS: $OUT_ROOT/E06/rl_*_s44/ and $OUT_ROOT/E07/rl_*_s4[56]/ (per-epoch CSVs), $DATA_ROOT/cf/rl_orb_s44/ (control, read-only), $DATA_ROOT/ood/env.tar, $DATA_ROOT/ood/data/{ppd-mp.pkl.gz,wbm-summary.csv.gz,alex_hull.parquet}, $DATA_ROOT/cf/alex_mp_elem_offsets.json, $MATSCI_SRC/cf/eval_rl.py, $MATSCI_SRC/cf/rl_orb_s44/eval_rl.csv.gz
# OUTPUTS: $OUT_ROOT/E08/rl_<tag>/eval_rl.csv (same schema as cf/rl_*/eval_rl.csv) and $OUT_ROOT/E08/control/rl_orb_s44/{eval_rl.csv,control.txt}, plus symlinks to the training folders and vram_trace.csv
# DEPENDS ON: E06 for tasks 0-1, E07 for tasks 2-9 (submit with --array=0-1 --dependency=afterok:<E06 jobid>, then --array=2-9 --dependency=afterok:<E07 jobid>); task 10 none (--array=10)
#
# Tasks (cfrl/lib.sh): 0-1 = E06 tasks 0-1 (rl_orbm_s44, rl_def2m_s44); 2-9 = E07 tasks 0-7;
#   10 = control: re-judges the ORIGINAL $DATA_ROOT/cf/rl_orb_s44 into $OUT_ROOT/E08/control and compares with the stored
#   eval_rl.csv (EVAL_CONTROL_MATCH / MISMATCH, which fails the task). Checks the judge weights, hulls, env and eval_rl.py.
# Same command as cf/eval_rl.sh:4 (--n 100 --every 5, same judges, same hulls), with two differences:
#   - it runs the repo's cf/eval_rl.py from $MATSCI_SRC. The cluster copy was edited after the 2026-09-30 snapshot
#     (workshop/README.md:9-10); the repo holds the snapshot version, whose aggregation reproduces all 10 logged eval
#     tables exactly (tests/test_cfrl.py);
#   - each run folder is a symlink to the training folder, so eval_rl.csv is written under E08 and the input stays untouched.
# Resources: -c 8 --mem=64G -t 03:00:00 gres a5000 as cf/eval_rl.sh:2.
# VRAM basis: MatterSim-v1.0.0-5M and CHGNet (0.4M params) single points, one cell at a time, <= 76 atoms in the 10
#   original evals; no OOM warning in any original eval log on the 24 GB card. Not measured; MIN_VRAM_GB 8 is a
#   conservative floor that any ionic GPU passes. The a5000 request matches the original eval.
#SBATCH -p all
#SBATCH -c 8
#SBATCH --mem=64G
#SBATCH -t 03:00:00
#SBATCH --gres=gpu:a5000:1
#SBATCH --array=0-10
set -eo pipefail
source "$SLURM_SUBMIT_DIR/common/config.sh"
source "$SLURM_SUBMIT_DIR/common/gpu.sh"
source "$SLURM_SUBMIT_DIR/cfrl/lib.sh"

read -r SRC_ID ARM SEED <<< "${E08_TASKS[${SLURM_ARRAY_TASK_ID:?run as an array task}]:?no E08 task $SLURM_ARRAY_TASK_ID}"
TAG=$(cf_prefix "$ARM")_s$SEED
if [ "$SRC_ID" = control ]; then
  SRC=$DATA_ROOT/cf/rl_$TAG; WORK=$OUT_ROOT/E08/control; STORED=$MATSCI_SRC/cf/rl_$TAG/eval_rl.csv.gz
else
  SRC=$OUT_ROOT/$SRC_ID/rl_$TAG; WORK=$OUT_ROOT/E08; STORED=
fi
RUN=$WORK/rl_$TAG
# OMP_NUM_THREADS: cf/eval_rl.sh never set it but config.sh forces 1. DATA_ROOT tells eval_rl.py where the hulls are.
CMD=(env -u OMP_NUM_THREADS DATA_ROOT="$DATA_ROOT" XDG_CACHE_HOME="$XDG_CACHE_HOME" PYTHONUNBUFFERED=1
     "$MLIP_PYTHON" "$MATSCI_SRC/cf/eval_rl.py" --run "rl_$TAG" --n 100 --every 5)
FETCH=("$MLIP_PYTHON" -c "from mattersim.forcefield import MatterSimCalculator as M; M(load_path='MatterSim-v1.0.0-5M.pth', device='cpu')")

echo "TASK $SLURM_ARRAY_TASK_ID: arm=$ARM seed=$SEED src=$SRC run=$RUN"
echo "# once per node: tar -xf $MLIP_ENV_TAR -C $LOCAL_TMP  (activate_mlip_env)"
echo "mkdir -p $RUN && ln -sfn $SRC/<train_ppo subfolder> $RUN/"
echo "flock \$HOME/.local/mattersim/.fetch.lock $(printf '%q ' "${FETCH[@]}")"
echo "cd $WORK"
cf_print_cmd
if [ -n "$STORED" ]; then echo "# then: cf_eval_compare $RUN/eval_rl.csv $STORED"; fi
if [ "${DRY_RUN:-0}" = 1 ]; then exit 0; fi

require_vram 8
cf_complete "$SRC" || { echo "INPUT_FAIL: $SRC does not have 60 epoch CSVs; did $SRC_ID finish?"; exit 5; }
mkdir -p "$RUN"
for d in "$SRC"/*/; do ln -sfn "${d%/}" "$RUN/"; done
start_vram_trace "$RUN"
activate_mlip_env
# MatterSim downloads its weights into ~/.local/mattersim on first use; fetch once under a lock so array tasks don't race.
# Falls back to no lock if flock is missing or the lock dir is unwritable, as ga/lib.sh does.
mkdir -p "$HOME/.local/mattersim" 2>/dev/null || true
flock "$HOME/.local/mattersim/.fetch.lock" "${FETCH[@]}" || "${FETCH[@]}"
cd "$WORK"
"${CMD[@]}"
[ -s "$RUN/eval_rl.csv" ] || { echo "EVAL_FAIL: no $RUN/eval_rl.csv"; exit 5; }
if [ -n "$STORED" ]; then cf_eval_compare "$RUN/eval_rl.csv" "$STORED" | tee "$RUN/control.txt"; fi
