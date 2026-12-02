#!/bin/bash
# EXPERIMENT: E07 | CrystalFormer-RL seeds 45 and 46 for all four arms (8 runs), 60 epochs; Priority 2 | fixes: A5 (seed power)
# GPU: 1x RTX A5000 24 GB (gres a5000) or larger | MIN_VRAM_GB: 24 | PEAK_VRAM_EST: ~23.5 GB, the whole card (basis in E06)
# CPU: 16 | RAM: 96G | TIME: 12:00:00 per task | ARRAY: 0-7 (8 tasks) | GPU-HOURS: ~14 (8 x ~1.75 h; originals took 1.6-1.7 h)
# INPUTS: $DATA_ROOT/CrystalFormer (patched checkout), $DATA_ROOT/cf/{cfenv.tar,ckpt_conv/epoch_044000.pkl,orb-v3-conservative-inf-mpa-20250404.ckpt,combined_ref_aligned.json.bz2}, $DATA_ROOT/ood/data/alex_hull.json.bz2, $DATA_ROOT/uvpython
# OUTPUTS: $OUT_ROOT/E07/rl_{orb,def2,orbm,def2m}_s{45,46}/ (train_ppo folder: per-epoch CSVs, data.txt, checkpoints; provenance.txt, vram_trace.csv; checks.txt for +mask)
# DEPENDS ON: none
#
# Tasks, seed-major so a half-finished array still gives complete seeds (cfrl/lib.sh):
#   0 published s45 (rl_orb_s45)   1 defended s45 (rl_def2_s45)   2 published+mask s45 (rl_orbm_s45)   3 defended+mask s45 (rl_def2m_s45)
#   4-7 the same arms at s46. With E06 every arm then has seeds 42-46.
# Same command per arm as the original s42/43/44 runs (cf/rl.sh, cf/rl_def2.sh; CF_BLOCK_RAD=1 for +mask) except --seed.
# Resources as E06 (cf/rl_prod.sh:2, cf/rl_prod_def2.sh:2; 12 h limit for all tasks). VRAM basis: see E06.
# +mask tasks run MASK_CHECK after training (fails the job). No EPOCH0_MATCH: there is no original run at s45/s46.
#SBATCH -p all
#SBATCH -c 16
#SBATCH --mem=96G
#SBATCH -t 12:00:00
#SBATCH --gres=gpu:a5000:1
#SBATCH --array=0-7%4
set -eo pipefail
source "$SLURM_SUBMIT_DIR/common/config.sh"
source "$SLURM_SUBMIT_DIR/common/gpu.sh"
source "$SLURM_SUBMIT_DIR/common/chain.sh"
source "$SLURM_SUBMIT_DIR/cfrl/lib.sh"

read -r ARM SEED <<< "${E07_TASKS[${SLURM_ARRAY_TASK_ID:?run as an array task}]:?no E07 task $SLURM_ARRAY_TASK_ID}"
cf_train_cmd "$ARM" "$SEED"
WORK=$OUT_ROOT/E07
RUN=$WORK/rl_$TAG

echo "TASK $SLURM_ARRAY_TASK_ID: arm=$ARM seed=$SEED run=$RUN"
echo "# once per node: tar -xf $DATA_ROOT/cf/cfenv.tar -C $LOCAL_TMP  (skipped if $LOCAL_TMP/cfenv already imports jax, crystalformer)"
echo "cd $WORK"
cf_print_cmd
case $ARM in *+mask) echo "# then: cf_check $RUN '' 1  (MASK_CHECK)" ;; esac
if [ "${DRY_RUN:-0}" = 1 ]; then exit 0; fi

chain_start
require_vram 24
# E08 task of this run: 2 + this array index (cfrl/lib.sh E08_TASKS)
cf_run_chained "$RUN" "" "$(case $ARM in *+mask) echo 1 ;; *) echo 0 ;; esac)" $((2 + SLURM_ARRAY_TASK_ID))
