#!/bin/bash
source /n/fs/scratch/ak8686/rlenv/env_setup.sh || exit 3
export XDG_CACHE_HOME=/n/fs/scratch/ak8686/cache PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1
cd /n/fs/scratch/ak8686/ood && nvidia-smi --query-gpu=index,compute_mode,memory.used --format=csv,noheader; /tmp/ak8686/pilot/bin/python ga2/gpudiag.py 2>&1 | grep -v -i -E "warn|INFO"
