#!/bin/bash
# array task: runs line $SLURM_ARRAY_TASK_ID of the param file ($1) as "python <line>" in ood/
source /n/fs/scratch/ak8686/rlenv/env_setup.sh || exit 3
export XDG_CACHE_HOME=/n/fs/scratch/ak8686/cache PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1 CUDA_DEVICE_ORDER=PCI_BUS_ID
# drop assigned GPUs that fail an NVML query (node915 has one faulty GPU)
if [ -n "$CUDA_VISIBLE_DEVICES" ]; then
  good=""; for d in ${CUDA_VISIBLE_DEVICES//,/ }; do
    used=$(nvidia-smi -i $d --query-gpu=memory.used --format=csv,noheader,nounits 2>/dev/null | tr -d " ")
    if [ -n "$used" ] && [ "$used" -lt 1500 ]; then good="$good,$d"; else echo "GPU $d unhealthy or occupied (${used:-NVML error} MiB used) on $(hostname), skipping"; fi
  done; good=${good#,}
  n_asg=$(echo $CUDA_VISIBLE_DEVICES | tr "," "\n" | grep -c .); n_ok=$(echo $good | tr "," "\n" | grep -c .)
  { [ "$n_ok" -eq 0 ] || { [ "$n_asg" -ge 2 ] && [ "$n_ok" -lt 2 ]; }; } && { echo "TOO_FEW_HEALTHY_GPUS ($n_ok/$n_asg) on $(hostname)"; exit 5; }
  export CUDA_VISIBLE_DEVICES=$good
fi
line=$(sed -n "${SLURM_ARRAY_TASK_ID}p" "$1")
echo "host=$(hostname) gpus=$CUDA_VISIBLE_DEVICES task=$SLURM_ARRAY_TASK_ID args=$line"
[ -n "$GPULOG" ] && { nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv,noheader -l 20 > logs/gpu_${SLURM_JOB_ID}.csv & NV=$!; }
cd /n/fs/scratch/ak8686/ood && /tmp/ak8686/pilot/bin/python $line; rc=$?
[ -n "$NV" ] && kill $NV
exit $rc
