#!/bin/bash
# EXPERIMENT: E05 | Preregistered replication: CHGNet, Mean ens, Pess on MP, 12 gen, fresh seeds 30-39 (ga/PREREG.md) | fixes: A1, A6, C (data-dependent seed extension)
# GPU: 2x RTX A5000 24 GB (gres a5000:2) or larger | MIN_VRAM_GB: 24 (per GPU) | PEAK_VRAM_EST: ~3 GB steady per GPU, bursts higher. Basis: 12 MACE(+CHGNet) workers spread 6 per GPU, the layout of the 2-GPU originals (ga2_a2r_31539006_*, ga2_light1_31537144_{1,2}: mace_ens s6-10, 0 allocator-OOM warnings); 0.4-0.5 GB per worker in the first ~4 min of a smoke run (ood/ga2/logs/gpu_31536354.csv). The 12-on-1 layout of the B_ runs warned in 5 of 10 B_mace_ensmax runs
# CPU: 12 | RAM: 64G | TIME: 02:00:00 per task | ARRAY: 1-30 (30 tasks) | GPU-HOURS: ~29 allocated (2 GPUs x 10 x (0.48 + 0.50 + 0.47) h; B_ log means scaled by 0.81, the 2-GPU/1-GPU wall-time ratio of mace_ens)
# INPUTS: $DATA_ROOT/ood/{seeds.jsonl,data/ppd-mp.pkl.gz,env.tar}, $DATA_ROOT/cache (MACE-MP-0 medium)
# OUTPUTS: $OUT_ROOT/E05/runs/expB_{chgnet_proxy,mace_ens,mace_ensmax}_s{30..39}.jsonl (both arms); $OUT_ROOT/E05/provenance/task<i>.txt (git HEAD, PREREG.md blob); $OUT_ROOT/E05/vram/
# DEPENDS ON: none (commit ga/PREREG.md before submitting)
# PRIORITY: 2
# ORIGINAL: Table 1 launch lines, only --seed changes: ood/ga2/four.txt (make_params.py:8-10) "expB.py --proxy chgnet
#   --objective proxy", "--proxy mace --objective ens", "--proxy mace --objective ensmax", each "--seed <s> --nproc 12";
#   completed logs ga2_a2080_31536604_*, ga2_four_31536365_*, ga2_light1_31537144_*, ga2_a2r_31539006_*.
#   Task order is seed-major (task 1-3 = seed 30), so a partial batch still yields complete seeds.
#   Layout: --nproc 12 over 2 GPUs (6 per GPU), CUDA_DEVICE_ORDER=PCI_BUS_ID, workers round-robin by expB.py:_pick_gpu, as
#   the 2-GPU ga2/task.sh originals (ga2_a2r_31539006_*, ga2_light1_31537144_*). Neither nproc nor the GPU changes a random
#   stream or the result order: rng is used only in the main process (expB.py:129-215) and ppool.map returns in order.
#SBATCH -J E05_confirm
#SBATCH -p all
#SBATCH -c 12
#SBATCH --mem=64G
#SBATCH -t 02:00:00
#SBATCH --gres=gpu:a5000:2
#SBATCH --array=1-30%6
set -eo pipefail
source "$SLURM_SUBMIT_DIR/common/config.sh"
source "$SLURM_SUBMIT_DIR/common/gpu.sh"
source "$SLURM_SUBMIT_DIR/common/chain.sh"

ID=E05
REWARDS=("--proxy chgnet --objective proxy" "--proxy mace --objective ens" "--proxy mace --objective ensmax")
TASKS=()
for s in 30 31 32 33 34 35 36 37 38 39; do
  for r in "${REWARDS[@]}"; do TASKS+=("GPUS=2 expB.py $r --seed $s --nproc 12"); done
done
source "$SLURM_SUBMIT_DIR/ga/lib.sh"

if [ "${DRY_RUN:-0}" = 1 ]; then ga_print; exit 0; fi
chain_start
require_vram 24
ga_require_gpus 2
# PREREG.md must be committed, unchanged, before any E05 run. Record the commits so that can be checked afterwards.
P="$OUT_ROOT/E05/provenance"; mkdir -p "$P"
blob=$(git -C "$SLURM_SUBMIT_DIR" rev-parse "HEAD:./ga/PREREG.md") && file=$(git -C "$SLURM_SUBMIT_DIR" hash-object ga/PREREG.md) \
  || { echo "REFUSE: ga/PREREG.md is not committed in $SLURM_SUBMIT_DIR"; exit 2; }
[ "$blob" = "$file" ] || { echo "REFUSE: ga/PREREG.md differs from its committed version ($blob)"; exit 2; }
{ echo "experiments_head=$(git -C "$SLURM_SUBMIT_DIR" rev-parse HEAD)"; echo "code_head=$(git -C "$MATSCI_SRC" rev-parse HEAD)"
  echo "prereg_blob=$blob"; echo "prereg_commit=$(git -C "$SLURM_SUBMIT_DIR" log -1 --format="%H %cI" -- ga/PREREG.md)"
  echo "job=${SLURM_ARRAY_JOB_ID:-}_$SLURM_ARRAY_TASK_ID started=$(date -Is)"; } > "$P/task$SLURM_ARRAY_TASK_ID.txt"
start_vram_trace "$OUT_ROOT/E05/vram/task$SLURM_ARRAY_TASK_ID/link${CHAIN_N:-1}"
activate_mlip_env
ga_run
chain_finish
# Audit this run as soon as it exists (E04 task = 18 + this array index) instead of waiting for the whole array.
[ "${CHAIN:-0}" = 1 ] && chain_trigger E04 $((18 + SLURM_ARRAY_TASK_ID))
exit 0
