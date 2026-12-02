#!/bin/bash
# EXPERIMENT: E02 | Pessimistic ensemble on MP (mace_ensmax), 12 gen, seeds 21-29: the screening arm paired with the fuzzing row | fixes: B1
# GPU: 2x RTX A5000 24 GB (gres a5000:2) or larger | MIN_VRAM_GB: 24 (per GPU) | PEAK_VRAM_EST: ~3 GB steady per GPU, bursts higher. Basis: 12 MACE(+CHGNet) workers spread 6 per GPU, the layout of the 2-GPU originals (ga2_a2r_31539006_*, ga2_light1_31537144_{1,2}: mace_ens s6-10, 0 allocator-OOM warnings); 0.4-0.5 GB per worker in the first ~4 min of a smoke run (ood/ga2/logs/gpu_31536354.csv). The 12-on-1 layout of the B_ runs warned in 5 of 10 B_mace_ensmax runs
# CPU: 12 | RAM: 64G | TIME: 02:00:00 per task | ARRAY: 1-9 (9 tasks) | GPU-HOURS: ~8.4 allocated (2 GPUs x 0.47 h x 9; B_mace_ensmax mean 0.58 h scaled by 0.81, the 2-GPU/1-GPU wall-time ratio of mace_ens)
# INPUTS: $DATA_ROOT/ood/{seeds.jsonl,data/ppd-mp.pkl.gz,env.tar}, $DATA_ROOT/cache (MACE-MP-0 medium)
# OUTPUTS: $OUT_ROOT/E02/runs/expB_mace_ensmax_s{21..29}.jsonl (adaptive and screening arms); $OUT_ROOT/E02/vram/
# DEPENDS ON: none
# PRIORITY: 1
# ORIGINAL: ood/ga2/four.txt lines 1-10 = make_params.py:8 "expB.py --proxy mace --objective ensmax --seed <11-20> --nproc 12";
#   completed logs ga2_four_31536365_{4..8}, ga2_a2080_31536604_{1..5}; run files ood/expB_mace_ensmax_s{0..20}.
#   Only --seed changes. expB.py runs both arms; the screening arm's random stream follows the adaptive arm's, so the
#   full run is needed to reproduce screening exactly. The adaptive arm also extends the Pess row to seeds 21-29.
#   Layout: --nproc 12 over 2 GPUs (6 per GPU), CUDA_DEVICE_ORDER=PCI_BUS_ID, workers round-robin by expB.py:_pick_gpu, as
#   the 2-GPU ga2/task.sh originals (ga2_a2r_31539006_*, ga2_light1_31537144_*). Neither nproc nor the GPU changes a random
#   stream or the result order: rng is used only in the main process (expB.py:129-215) and ppool.map returns in order.
#SBATCH -J E02_pess_s21_29
#SBATCH -p all
#SBATCH -c 12
#SBATCH --mem=64G
#SBATCH -t 02:00:00
#SBATCH --gres=gpu:a5000:2
#SBATCH --array=1-9%5
set -eo pipefail
source "$SLURM_SUBMIT_DIR/common/config.sh"
source "$SLURM_SUBMIT_DIR/common/gpu.sh"
source "$SLURM_SUBMIT_DIR/common/chain.sh"

ID=E02
TASKS=()
for s in 21 22 23 24 25 26 27 28 29; do TASKS+=("GPUS=2 expB.py --proxy mace --objective ensmax --seed $s --nproc 12"); done
source "$SLURM_SUBMIT_DIR/ga/lib.sh"

if [ "${DRY_RUN:-0}" = 1 ]; then ga_print; exit 0; fi
chain_start
require_vram 24
ga_require_gpus 2
start_vram_trace "$OUT_ROOT/E02/vram/task$SLURM_ARRAY_TASK_ID/link${CHAIN_N:-1}"
activate_mlip_env
ga_run
chain_finish
# Audit this run as soon as it exists (E04 task = 5 + this array index) instead of waiting for the whole array.
[ "${CHAIN:-0}" = 1 ] && chain_trigger E04 $((5 + SLURM_ARRAY_TASK_ID))
exit 0
