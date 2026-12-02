#!/bin/bash
# EXPERIMENT: E03 | Seed 7 at 12 generations for MACE, Mean ens, Pess and MACE+WBM (only legacy 30-gen s7 files exist) | fixes: B10
# GPU: 2x RTX A5000 24 GB (gres a5000:2) or larger | MIN_VRAM_GB: 24 (per GPU) | PEAK_VRAM_EST: ~3 GB steady per GPU, bursts higher. Basis: 12 MACE(+CHGNet) workers spread 6 per GPU, the layout of the 2-GPU originals (ga2_a2r_31539006_*, ga2_light1_31537144_{1,2}: mace_ens s6-10, 0 allocator-OOM warnings); 0.4-0.5 GB per worker in the first ~4 min of a smoke run (ood/ga2/logs/gpu_31536354.csv). The 12-on-1 layout of the B_ runs warned in 5 of 10 B_mace_ensmax runs
# CPU: 12 | RAM: 64G | TIME: 02:00:00 per task | ARRAY: 1-4 (4 tasks) | GPU-HOURS: ~4.3 allocated (2 GPUs x (0.61 + 0.50 + 0.47 + 0.58) h; B_/C_ log means scaled by 0.81, the 2-GPU/1-GPU wall-time ratio of mace_ens)
# INPUTS: $DATA_ROOT/ood/{seeds.jsonl,data/ppd-mp.pkl.gz,data/wbm-summary.csv.gz,env.tar}, $DATA_ROOT/cache (MACE-MP-0 medium)
# OUTPUTS: $OUT_ROOT/E03/runs/expB_{mace_proxy,mace_ens,mace_ensmax,mace_proxy_refwbm}_s7.jsonl (both arms); $OUT_ROOT/E03/vram/
# DEPENDS ON: none
# PRIORITY: 1
# ORIGINAL: the 12-gen files of the same four runs (ood/expB_mace_proxy_s{0..19}, expB_mace_ens_s{0..10},
#   expB_mace_ensmax_s{0..20}, expB_mace_proxy_refwbm_s{0..20}; s7 excluded) and their launch lines: ood/ga2/four.txt
#   (ens, ensmax), ood/full.sh (--nproc 12, the B_/C_/D_ jobs). The cancelled 12-gen jobs were B_mace_proxy_s7 31531124
#   and B_mace_ensmax_s7 31531126. MACE+WBM writes expB_mace_proxy_refwbm_*, so its tag is _refwbm with --ref mpwbm.
#   Outputs go to OUT_ROOT, so the legacy s7 files in DATA_ROOT are untouched.
#   Layout: --nproc 12 over 2 GPUs (6 per GPU), CUDA_DEVICE_ORDER=PCI_BUS_ID, workers round-robin by expB.py:_pick_gpu, as
#   the 2-GPU ga2/task.sh originals (ga2_a2r_31539006_*, ga2_light1_31537144_*). Neither nproc nor the GPU changes a random
#   stream or the result order: rng is used only in the main process (expB.py:129-215) and ppool.map returns in order.
#SBATCH -J E03_seed7
#SBATCH -p all
#SBATCH -c 12
#SBATCH --mem=64G
#SBATCH -t 02:00:00
#SBATCH --gres=gpu:a5000:2
#SBATCH --array=1-4
set -eo pipefail
source "$SLURM_SUBMIT_DIR/common/config.sh"
source "$SLURM_SUBMIT_DIR/common/gpu.sh"
source "$SLURM_SUBMIT_DIR/common/chain.sh"

ID=E03
TASKS=(
  "GPUS=2 expB.py --proxy mace --objective proxy --seed 7 --nproc 12"
  "GPUS=2 expB.py --proxy mace --objective ens --seed 7 --nproc 12"
  "GPUS=2 expB.py --proxy mace --objective ensmax --seed 7 --nproc 12"
  "GPUS=2 expB.py --proxy mace --objective proxy --seed 7 --ref mpwbm --tag _refwbm --nproc 12"
)
source "$SLURM_SUBMIT_DIR/ga/lib.sh"

if [ "${DRY_RUN:-0}" = 1 ]; then ga_print; exit 0; fi
chain_start
require_vram 24
ga_require_gpus 2
start_vram_trace "$OUT_ROOT/E03/vram/task$SLURM_ARRAY_TASK_ID/link${CHAIN_N:-1}"
activate_mlip_env
ga_run
chain_finish
# Audit this run as soon as it exists (E04 task = 14 + this array index) instead of waiting for the whole array.
[ "${CHAIN:-0}" = 1 ] && chain_trigger E04 $((14 + SLURM_ARRAY_TASK_ID))
exit 0
