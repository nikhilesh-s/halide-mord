#!/bin/bash
# usage: sbatch rl.sh TAG EPOCHS BATCH [extra args]
TAG=$1; EP=$2; BS=$3; shift 3
mkdir -p /tmp/ak8686 && cd /tmp/ak8686
/tmp/ak8686/cfenv/bin/python -c "import jax, crystalformer" 2>/dev/null || { rm -rf cfenv; tar -xf /n/fs/scratch/ak8686/cf/cfenv.tar; }
export PYTHONPATH=/n/fs/scratch/ak8686/CrystalFormer XLA_PYTHON_CLIENT_PREALLOCATE=false XDG_CACHE_HOME=/n/fs/scratch/ak8686/cache PYTHONUNBUFFERED=1
cd /n/fs/scratch/ak8686/cf
/tmp/ak8686/cfenv/bin/python -m crystalformer.cli.train_ppo --folder ./rl_$TAG/ --restore_path /n/fs/scratch/ak8686/cf/ckpt_conv/epoch_044000.pkl \
  --reward ehull_def --convex_path /n/fs/scratch/ak8686/cf/combined_ref_aligned.json.bz2 \
  --mlff_model orb-v3-conservative-inf-mpa --mlff_path /n/fs/scratch/ak8686/cf/orb-v3-conservative-inf-mpa-20250404.ckpt \
  --lr 1e-05 --dropout_rate 0.0 --K 40 --batchsize $BS --epochs $EP --num_io_process 16 "$@"
