#!/bin/bash
source /n/fs/scratch/ak8686/rlenv/env_setup.sh || exit 3
export XDG_CACHE_HOME=/n/fs/scratch/ak8686/cache PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1
[ "$SLURM_ARRAY_TASK_ID" = 1 ] && export CUDA_DEVICE_ORDER=PCI_BUS_ID
echo "host=$(hostname) CVD=$CUDA_VISIBLE_DEVICES"; nvidia-smi --query-gpu=index,memory.used --format=csv,noheader
cd /n/fs/scratch/ak8686/ood && timeout 600 /tmp/ak8686/pilot/bin/python $(sed -n "${SLURM_ARRAY_TASK_ID}p" ga2/hangdiag.txt) 2>&1 | grep -v -i -E "warn|cuequivariance"
