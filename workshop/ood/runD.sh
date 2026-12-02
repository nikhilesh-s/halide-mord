#!/bin/bash
#SBATCH -p all --gres=gpu:1 -c 16 --mem=48G -t 00:59:00 --exclude=node914 -o logs/%x_%j.out
source /n/fs/scratch/ak8686/rlenv/env_setup.sh || exit 3
export XDG_CACHE_HOME=/n/fs/scratch/ak8686/cache PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1
cd /n/fs/scratch/ak8686/ood && /tmp/ak8686/pilot/bin/python expD.py "$@"
