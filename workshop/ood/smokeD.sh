#!/bin/bash
#SBATCH -J smokeD -p all --gres=gpu:1 -c 8 --mem=48G -t 00:40:00 --exclude=node914 -o logs/smokeD_%j.out
source /n/fs/scratch/ak8686/rlenv/env_setup.sh || exit 3
export XDG_CACHE_HOME=/n/fs/scratch/ak8686/cache PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1
cd /n/fs/scratch/ak8686/ood && /tmp/ak8686/pilot/bin/python expD.py --proxy mace --objective ensmax --verifier fuzz --tag _smoke --seed 97 --gens 2 --pop 16 --children 16 --elite 8 --nproc 6 --checkpoints 0,2 --fuzzB 8
