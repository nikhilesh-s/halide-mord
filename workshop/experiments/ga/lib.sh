#!/bin/bash
# Shared body of ga/E01, E02, E03, E05 (sourced after common/config.sh and common/gpu.sh).
# The job script sets ID and TASKS: one entry per array index (index 1 = TASKS[0]). Each entry is an original argument
# line of ood/expB.py or ood/expD.py; ';' separates commands that run one after the other in the same task. A command
# may start with "GPUS=<k>": it then sees only the first k allocated GPUs (the layout its original ran with).
# The sources of truth for every line are in ga/README.md; tests/test_ga.py checks them against the logs and run files.

source "$SLURM_SUBMIT_DIR/common/guards.sh"
export GA_DATA_DIR="$DATA_ROOT/ood"                     # data/, seeds.jsonl (read-only)
export GA_PROTOLIB="$DATA_ROOT/rlenv/data/protolib.pkl"  # fuzzing prototype library (expD.py only)
export GA_OUT_DIR="$OUT_ROOT/$ID/runs"                   # every file a run writes
export CUDA_DEVICE_ORDER=PCI_BUS_ID                     # as ood/ga2/task.sh:4 (multi-GPU originals)
GA_FETCH="$SLURM_SUBMIT_DIR/ga/fetch_weights.py"
GA_LOCK="$XDG_CACHE_HOME/.ga_weights.lock"

if [ -n "${SLURM_ARRAY_TASK_ID:-}" ] && ! { [ "$SLURM_ARRAY_TASK_ID" -ge 1 ] && [ "$SLURM_ARRAY_TASK_ID" -le "${#TASKS[@]}" ]; }; then
  echo "BAD_TASK: array index $SLURM_ARRAY_TASK_ID is outside 1-${#TASKS[@]} for $ID"; exit 2
fi

# Argument lines of this array task, one per line (all tasks when SLURM_ARRAY_TASK_ID is unset: DRY_RUN listing).
ga_lines() {
  if [ -n "${SLURM_ARRAY_TASK_ID:-}" ]; then tr ';' '\n' <<< "${TASKS[$((SLURM_ARRAY_TASK_ID - 1))]}"
  else (IFS=';'; tr ';' '\n' <<< "${TASKS[*]}"); fi
}

ga_print() {
  local a
  echo "flock $GA_LOCK $MLIP_PYTHON $GA_FETCH"
  local g
  while read -r a; do
    g=""; if [[ $a == GPUS=* ]]; then g="${a%% *} "; a=${a#* }; fi   # GPUS=k: first k allocated GPUs
    echo "cd $MATSCI_SRC/ood && GA_DATA_DIR=$GA_DATA_DIR GA_PROTOLIB=$GA_PROTOLIB GA_OUT_DIR=$GA_OUT_DIR $g$MLIP_PYTHON $a"
  done < <(ga_lines)
}

# ga_require_gpus <n>: all n allocated GPUs answer NVML and are idle (< 1500 MiB used), the test ood/ga2/task.sh:6-13
# applied. The original dropped a bad GPU and carried on; here the task stops instead, so the worker layout stays exact.
ga_require_gpus() {
  local d used ok=0
  for d in ${CUDA_VISIBLE_DEVICES//,/ }; do
    used=$(nvidia-smi -i "$d" --query-gpu=memory.used --format=csv,noheader,nounits 2>/dev/null | tr -d ' ')
    if [ -n "$used" ] && [ "$used" -lt 1500 ]; then ok=$((ok + 1)); else echo "GPU $d unhealthy or busy (${used:-NVML error} MiB)"; fi
  done
  [ "$ok" -ge "$1" ] || { echo "TOO_FEW_HEALTHY_GPUS: $ok of $1 on $(hostname); resubmit this task"; exit 5; }
}

ga_run() {
  [ -n "${SLURM_ARRAY_TASK_ID:-}" ] || { echo "REFUSE: $ID runs as an array job (./submit.sh $ID)"; exit 2; }
  # Nothing may be written into the original data: neither run files nor downloaded weights. A checkout without the
  # GA_OUT_DIR patch would write into DATA_ROOT/ood (E03 would overwrite the legacy seed-7 files), so refuse it too.
  local p
  for p in "$GA_OUT_DIR" "$XDG_CACHE_HOME"; do
    if in_data_orig "$p"; then echo "REFUSE: $p is inside an original DATA_ROOT subfolder (${DATA_ORIG_DIRS[*]})"; exit 2; fi
  done
  grep -q GA_OUT_DIR "$MATSCI_SRC/ood/expB.py" && grep -q GA_OUT_DIR "$MATSCI_SRC/ood/expD.py" \
    || { echo "REFUSE: $MATSCI_SRC/ood/exp[BD].py lack the GA_OUT_DIR patch; update the checkout"; exit 2; }
  mkdir -p "$GA_OUT_DIR" "$XDG_CACHE_HOME"
  # Load the three downloaded models once, one task at a time, so no pool worker downloads mid-run (a missing
  # ORB/MatterSim file used to surface only at the gold stage, ~35 min in). Falls back to no lock if NFS refuses flock.
  flock -w 3600 "$GA_LOCK" "$MLIP_PYTHON" "$GA_FETCH" || "$MLIP_PYTHON" "$GA_FETCH" \
    || { echo "WEIGHTS_FAIL: MACE/ORB/MatterSim weights could not be loaded (see ga/README.md, open question 3)"; exit 6; }
  cd "$MATSCI_SRC/ood"
  local lines a k devs cvd
  IFS=, read -ra devs <<< "${CUDA_VISIBLE_DEVICES:-}"
  mapfile -t lines < <(ga_lines)
  local mark left
  for a in "${lines[@]}"; do
    # A command that already finished in an earlier chain link is not rerun (PREREG: a completed run is never rerun).
    mark="$GA_OUT_DIR/.done_$(printf '%s' "$a" | md5sum | cut -c1-16)"
    if [ -e "$mark" ]; then echo "already done in an earlier link: python $a"; continue; fi
    cvd=${CUDA_VISIBLE_DEVICES:-}
    if [[ $a == GPUS=* ]]; then
      k=${a%% *}; k=${k#GPUS=}; a=${a#* }
      [ "${#devs[@]}" -ge "$k" ] || { echo "REFUSE: needs $k GPUs, got '${CUDA_VISIBLE_DEVICES:-}'"; exit 2; }
      cvd=$(IFS=,; echo "${devs[*]:0:$k}")
    fi
    echo "[$(date -Is)] $(hostname) CUDA_VISIBLE_DEVICES=$cvd python $a"
    if [ "${CHAIN:-0}" = 1 ]; then   # stop before the link's time limit; the queued successor reruns this command
      left=$(chain_left); [ "$left" -gt 120 ] || { echo "CHAIN: no time left in this link for: python $a"; exit 124; }
      CUDA_VISIBLE_DEVICES=$cvd timeout -s TERM -k 30 "$left" "$MLIP_PYTHON" $a
    else
      CUDA_VISIBLE_DEVICES=$cvd "$MLIP_PYTHON" $a
    fi
    touch "$mark"
  done
}
