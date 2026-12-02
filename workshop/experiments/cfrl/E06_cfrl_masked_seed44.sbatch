#!/bin/bash
# EXPERIMENT: E06 | CrystalFormer-RL masked arms at seed 44 (published+mask, defended+mask), 60 epochs; Priority 1 | fixes: A5
# GPU: 1x RTX A5000 24 GB (gres a5000) or larger | MIN_VRAM_GB: 24 | PEAK_VRAM_EST: ~23.5 GB, the whole card (basis below)
# CPU: 16 | RAM: 96G | TIME: 12:00:00 per task | ARRAY: 0-1 (2 tasks) | GPU-HOURS: ~3.5 (2 x ~1.75 h; originals took 1.6-1.7 h)
# INPUTS: $DATA_ROOT/CrystalFormer (patched checkout), $DATA_ROOT/cf/{cfenv.tar,ckpt_conv/epoch_044000.pkl,orb-v3-conservative-inf-mpa-20250404.ckpt,combined_ref_aligned.json.bz2}, $DATA_ROOT/ood/data/alex_hull.json.bz2, $DATA_ROOT/uvpython; $MATSCI_SRC/cf/rl_{orb,def2}_s44 (epoch-0 check)
# OUTPUTS: $OUT_ROOT/E06/rl_{orbm,def2m}_s44/ (train_ppo folder: per-epoch CSVs, data.txt, checkpoints; provenance.txt, checks.txt, vram_trace.csv)
# DEPENDS ON: none
#
# Task 0 = published+mask s44 (rl_orbm_s44), task 1 = defended+mask s44 (rl_def2m_s44); see cfrl/lib.sh.
# Same command as rl_orbm_s42/43 and rl_def2m_s42/43 (cf/rl.sh, cf/rl_def2.sh with CF_BLOCK_RAD=1) except --seed 44.
# Resources: -c 16 --mem=96G gres a5000 as cf/rl_prod.sh:2 and cf/rl_prod_def2.sh:2. Time is the defended launcher's 12 h
#   for both tasks (published used 10 h); only a limit, runs took 1.6-1.7 h.
# VRAM basis: one A5000 holds a 13.8M-param CrystalFormer (JAX, XLA_PYTHON_CLIENT_PREALLOCATE=false, batch 100) and the
#   ORB-v3 reward (torch; + CHGNet when defended). In 8 of the 10 original runs torch logged "allocation failed with OOM
#   ... free: 3-156 MB, total: 25282805760" and retried (logs/cf/rl_*.out), so both pools grow to fill the card. The true
#   working set is not in the logs, so MIN_VRAM_GB is the 24 GB card the originals used (as the GA jobs).
# After training (checks.txt): EPOCH0_MATCH against the original same-seed unmasked run, and MASK_CHECK (fails the job).
#SBATCH -p all
#SBATCH -c 16
#SBATCH --mem=96G
#SBATCH -t 12:00:00
#SBATCH --gres=gpu:a5000:1
#SBATCH --array=0-1
set -eo pipefail
source "$SLURM_SUBMIT_DIR/common/config.sh"
source "$SLURM_SUBMIT_DIR/common/gpu.sh"
source "$SLURM_SUBMIT_DIR/common/chain.sh"
source "$SLURM_SUBMIT_DIR/cfrl/lib.sh"

read -r ARM SEED <<< "${E06_TASKS[${SLURM_ARRAY_TASK_ID:?run as an array task}]:?no E06 task $SLURM_ARRAY_TASK_ID}"
cf_train_cmd "$ARM" "$SEED"
WORK=$OUT_ROOT/E06
RUN=$WORK/rl_$TAG
REF=$MATSCI_SRC/cf/rl_${TAG/m_s/_s}   # original unmasked run of the same seed: identical epoch-0 batch expected

echo "TASK $SLURM_ARRAY_TASK_ID: arm=$ARM seed=$SEED run=$RUN ref=$REF"
echo "# once per node: tar -xf $DATA_ROOT/cf/cfenv.tar -C $LOCAL_TMP  (skipped if $LOCAL_TMP/cfenv already imports jax, crystalformer)"
echo "cd $WORK"
cf_print_cmd
echo "# then: cf_check $RUN $REF 1  (EPOCH0_MATCH, MASK_CHECK)"
if [ "${DRY_RUN:-0}" = 1 ]; then exit 0; fi

chain_start
require_vram 24
# E08 task of this run: 0 + this array index (cfrl/lib.sh E08_TASKS)
cf_run_chained "$RUN" "$REF" "1" $((0 + SLURM_ARRAY_TASK_ID))
