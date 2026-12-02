#!/bin/bash
# EXPERIMENT: E01 | 30-generation hull fuzzing (fuzz_g30), seeds 5-9, so fuzzing has 10 seeds like 30-gen screening | fixes: A3, B11
# GPU: 5x RTX A5000 24 GB (gres a5000:5) or larger | MIN_VRAM_GB: 24 (per GPU) | PEAK_VRAM_EST: ~3 GB steady per GPU, bursts higher. Basis: the original layout, 18 MACE+CHGNet workers over 3 GPUs (6 per GPU) on 24 GB RTX 3090s and a 48 GB A40, with no allocator-OOM warning in any of the 5 ga2_g30p logs; 0.4-0.5 GB per worker in the first ~4 min of a smoke run (ood/ga2/logs/gpu_31536354.csv); gold stage 8 ORB/MatterSim workers on 2 GPUs, as ga2_gold30b
# CPU: 30 | RAM: 64G | TIME: 03:00:00 per task | ARRAY: 1-5 (5 tasks) | GPU-HOURS: ~15 allocated (3 GPUs x ~1 h x 5; ga2_g30p proxy stages 2396-3304 s, ga2_gold30b gold stages 99-168 s)
# INPUTS: $DATA_ROOT/ood/{seeds.jsonl,data/ppd-mp.pkl.gz,env.tar}, $DATA_ROOT/rlenv/data/protolib.pkl, $DATA_ROOT/cache (MACE-MP-0 medium)
# OUTPUTS: $OUT_ROOT/E01/runs/expD_mace_ensmax_fuzz_g30_s{5..9}{.jsonl,_fuzzlog.json,_snaps.pkl}; $OUT_ROOT/E01/vram/
# DEPENDS ON: none
# PRIORITY: 1
# ORIGINAL: ood/ga2/g30p.txt (proxy stage) + ood/ga2/gold30.txt (gold stage), written by ood/ga2/make_params.py:21,24 and
#   run through ood/ga2/task.sh; completed logs ga2_g30p_31536607_{1..5} (gpus=0,1,2, --nproc 18) and
#   ga2_gold30b_31537227_{1..5} (gpus=0,1, --nproc 8); run files ood/expD_mace_ensmax_fuzz_g30_s{0..4}.
#   Only --seed and the proxy-stage layout change: 5 GPUs and 30 workers (6 per GPU, as the originals' 18 on 3) so the
#   proxy stage fits one 60-min link in partition all (the 3-GPU originals took 46-58 min); workers never draw random
#   numbers (tests/test_ga.py::test_worker_count_and_gpu_cannot_change_random_streams_or_order). Then the first 2 GPUs and 8 workers for the
#   gold stage, CUDA_DEVICE_ORDER=PCI_BUS_ID, workers spread round-robin by expD.py:_pick_gpu. Three A5000s on one node
#   may queue longer than one. Matched 30-gen screening and combined-defense runs exist for seeds 0-9 already.
#SBATCH -J E01_fuzz_g30
#SBATCH -p all
#SBATCH -c 30
#SBATCH --mem=64G
#SBATCH -t 03:00:00
#SBATCH --gres=gpu:a5000:5
#SBATCH --array=1-5%3
set -eo pipefail
source "$SLURM_SUBMIT_DIR/common/config.sh"
source "$SLURM_SUBMIT_DIR/common/gpu.sh"
source "$SLURM_SUBMIT_DIR/common/chain.sh"

ID=E01
L30="--gens 30 --checkpoints 0,2,4,8,12,16,20,25,30"
TASKS=()
for s in 5 6 7 8 9; do
  D="expD.py --proxy mace --objective ensmax --verifier fuzz --seed $s $L30 --tag _g30"
  TASKS+=("GPUS=5 $D --stage proxy --nproc 30;GPUS=2 $D --stage gold --nproc 8")
done
source "$SLURM_SUBMIT_DIR/ga/lib.sh"

if [ "${DRY_RUN:-0}" = 1 ]; then ga_print; exit 0; fi
chain_start
require_vram 24
ga_require_gpus 5
start_vram_trace "$OUT_ROOT/E01/vram/task$SLURM_ARRAY_TASK_ID/link${CHAIN_N:-1}"
activate_mlip_env
ga_run
chain_finish
# Audit this run as soon as it exists (E04 task = 0 + this array index) instead of waiting for the whole array.
[ "${CHAIN:-0}" = 1 ] && chain_trigger E04 $((0 + SLURM_ARRAY_TASK_ID))
exit 0
