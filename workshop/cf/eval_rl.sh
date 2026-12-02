#!/bin/bash
#SBATCH -p all --gres=gpu:a5000:1 -c 8 --mem=64G -t 03:00:00 -o /n/fs/scratch/ak8686/cf/%x_%j.out
mkdir -p /tmp/ak8686 && cd /tmp/ak8686 && ( /tmp/ak8686/pilot/bin/python -c "import mattersim" 2>/dev/null || tar -xf /n/fs/scratch/ak8686/ood/env.tar )
cd /n/fs/scratch/ak8686/cf && XDG_CACHE_HOME=/n/fs/scratch/ak8686/cache PYTHONUNBUFFERED=1 /tmp/ak8686/pilot/bin/python eval_rl.py --run $1 --n 100 --every 5
