#!/bin/bash
# GPU guard for experiment jobs. Source it, then call:
#   require_vram <GB>      fail fast if any allocated GPU has less than <GB> of memory
#   start_vram_trace <dir> sample this job's GPUs every 30 s into <dir>/vram_trace.csv (stopped automatically at exit)
#
# ionic GPU types: CS guide (csguide.cs.princeton.edu/resources/clusters) plus the gres inventory recorded in
# September 2026 (workshop/ood/ga2/inv.txt). Memory is what nvidia-smi reports; require_vram rounds it to the nearest GB.
# Request a type with: sbatch --gres=gpu:<gres>:N
#   ~11 GB (11264 MiB): gres gtx_1080 (GTX 1080 Ti), rtx_2080 (RTX 2080 Ti)
#   ~24 GB (24564 MiB): gres a5000 (RTX A5000, used by every job here), rtx_3090, rtx_6000 (Quadro RTX 6000)
#   ~45 GB (46068 MiB): gres a40, l40
#   ~48 GB (49140 MiB): gres a6000
#   ~80 GB (81920 MiB): gres a100 (A100 80GB)
# So MIN_VRAM_GB <= 24 accepts an A5000, and <= 45 accepts every 48 GB-class card.
# Confirm the current names and counts on cycles with:  sinfo -N -o "%N %G" | sort -u -k2

require_vram() {
  local need_gb=$1
  if ! command -v nvidia-smi >/dev/null; then echo "GPU_FAIL: nvidia-smi not found on $(hostname); was --gres=gpu requested?"; exit 4; fi
  # Check every GPU Slurm allocated to this job, not just the first.
  local lines line name mib gb n=0
  lines=$(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits -i "$CUDA_VISIBLE_DEVICES" 2>/dev/null) \
    || lines=$(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits)
  while IFS= read -r line; do
    [ -n "$line" ] || continue
    name=${line%,*}
    mib=${line##*, }
    gb=$(((mib + 512) / 1024))
    n=$((n + 1))
    echo "GPU $n: $name, ${gb} GB (${mib} MiB) on $(hostname); job needs >= ${need_gb} GB per GPU"
    if [ "$gb" -lt "$need_gb" ]; then
      echo "GPU_FAIL: $name has ${gb} GB, below the ${need_gb} GB this job needs. Resubmit with a larger --gres type."
      exit 4
    fi
  done <<< "$lines"
  [ "$n" -gt 0 ] || { echo "GPU_FAIL: no GPU visible on $(hostname)"; exit 4; }
}

start_vram_trace() {
  local dir=$1
  mkdir -p "$dir"
  nvidia-smi --query-gpu=index,timestamp,memory.used,memory.total,utilization.gpu --format=csv -l 30 \
    ${CUDA_VISIBLE_DEVICES:+-i "$CUDA_VISIBLE_DEVICES"} > "$dir/vram_trace.csv" 2>/dev/null &
  _VRAM_TRACE_PID=$!
  trap '_rc=$?; kill $_VRAM_TRACE_PID 2>/dev/null; [ "${CHAIN:-0}" = 1 ] && chain_on_exit "$_rc"' EXIT
}
