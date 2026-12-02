#!/bin/bash
# Back-to-back chaining for partition "all". On ionic, job_submit.lua sends every job with a time limit above 60 min to
# partition "cs" (6 nodes); at <= 60 min a job runs in "all" (50 nodes, every GPU type). Chained jobs therefore run as
# <= 60-min links: each link first queues its successor (same script, same array index, same resources,
# --dependency=afterany:<this job>), then works until CHAIN_DEADLINE. A link that finishes the work cancels its
# successor and may trigger the downstream job; a link that is frozen, times out or fails leaves the successor to carry on
# from the saved state (CF-RL) or to retry (GA, which fits one link). CHAIN_MAX bounds the links per task.
#
# Set by submit.sh when CHAIN=1:  CHAIN_SCRIPT (absolute path of the .sbatch), CHAIN_SBATCH_ARGS (resource flags), CHAIN_ID.
# Per link:                       CHAIN_N (1, 2, ...), CHAIN_MAX (default 3), CHAIN_WALL_S (job time limit, default 3600),
#                                 CHAIN_MARGIN_S (seconds kept free before the limit for saving/cleanup, default 240).
# Every link appends one row to $OUT_ROOT/chain_log.csv (the benchmark: link durations, nodes, GPUs, exit codes).

: "${CHAIN_N:=1}" "${CHAIN_MAX:=3}" "${CHAIN_WALL_S:=3600}" "${CHAIN_MARGIN_S:=240}"
CHAIN_T0=$(date +%s)
CHAIN_DEADLINE=$((CHAIN_T0 + CHAIN_WALL_S - CHAIN_MARGIN_S))
CHAIN_SUCC=""
export CHAIN_N CHAIN_MAX CHAIN_WALL_S CHAIN_MARGIN_S CHAIN_DEADLINE

# sbatch from inside a job: drop the SLURM_* variables of this allocation so they do not leak into the new job's options.
_chain_sbatch() {
  local u=() v
  for v in $(compgen -e | grep '^SLURM_' | grep -v '^SLURM_CONF$'); do u+=(-u "$v"); done
  (cd "$SLURM_SUBMIT_DIR" && env "${u[@]}" sbatch --parsable "$@")
}

chain_log() {   # chain_log <event> [rc]
  local f=$OUT_ROOT/chain_log.csv
  [ -s "$f" ] || echo "id,task,link,job,host,gpus,event,rc,start,end,seconds" >> "$f"
  local g; g=$(nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null | sort | uniq -c | awk '{$1=$1; print}' | paste -sd'+' -)
  echo "${CHAIN_ID:-$ID},${SLURM_ARRAY_TASK_ID:-},$CHAIN_N,${SLURM_JOB_ID:-},$(hostname -s),${g:-cpu},$1,${2:-},$(date -d @"$CHAIN_T0" +%FT%T),$(date +%FT%T),$(( $(date +%s) - CHAIN_T0 ))" >> "$f"
}

chain_start() {
  [ "${CHAIN:-0}" = 1 ] || return 0
  trap '_rc=$?; [ -n "${_VRAM_TRACE_PID:-}" ] && kill "$_VRAM_TRACE_PID" 2>/dev/null; chain_on_exit "$_rc"' EXIT
  if [ "$CHAIN_N" -ge "$CHAIN_MAX" ]; then
    echo "CHAIN link $CHAIN_N/$CHAIN_MAX of ${CHAIN_ID}[${SLURM_ARRAY_TASK_ID:-}]: last link, no successor"; return 0
  fi
  # shellcheck disable=SC2086  # CHAIN_SBATCH_ARGS is a flag list
  CHAIN_SUCC=$(_chain_sbatch --export=ALL,CHAIN_N=$((CHAIN_N + 1)) --dependency=afterany:"$SLURM_JOB_ID" \
      --array="$SLURM_ARRAY_TASK_ID" -o "$OUT_ROOT/$CHAIN_ID/logs/%x_%A_%a.out" $CHAIN_SBATCH_ARGS "$CHAIN_SCRIPT") \
    || { echo "CHAIN_WARN: could not queue a successor"; CHAIN_SUCC=""; }
  echo "CHAIN link $CHAIN_N/$CHAIN_MAX of ${CHAIN_ID}[${SLURM_ARRAY_TASK_ID:-}] on $(hostname -s); successor ${CHAIN_SUCC:-none} (runs only if this link does not finish the task); deadline $(date -d @"$CHAIN_DEADLINE" +%T)"
}

# The task is complete: cancel the successor so it never starts.
chain_finish() {
  CHAIN_DONE=1
  [ -n "$CHAIN_SUCC" ] && scancel "$CHAIN_SUCC" 2>/dev/null && echo "CHAIN: task complete, successor $CHAIN_SUCC cancelled"
  CHAIN_SUCC=""
}

chain_on_exit() {
  local rc=$1 ev
  if [ "${CHAIN_DONE:-0}" = 1 ]; then ev=done
  elif [ "${CHAIN_FROZEN:-0}" = 1 ]; then ev=frozen
  elif [ "$rc" = 124 ]; then ev=timeout
  else ev=failed; fi
  chain_log "$ev" "$rc" 2>/dev/null
  # A link that failed on this node (bad/busy GPU, env unpack) sends its successor elsewhere.
  if [ "$ev" = failed ] && [ -n "$CHAIN_SUCC" ] && { [ "$rc" = 3 ] || [ "$rc" = 4 ] || [ "$rc" = 5 ]; }; then
    scontrol update jobid="$CHAIN_SUCC" ExcNodeList="$(hostname -s)" 2>/dev/null \
      && echo "CHAIN: successor $CHAIN_SUCC will avoid $(hostname -s)"
  fi
  if [ "$ev" = failed ] && [ -z "$CHAIN_SUCC" ]; then echo "CHAIN_GAVE_UP: ${CHAIN_ID}[${SLURM_ARRAY_TASK_ID:-}] after $CHAIN_N links"; fi
}

# Seconds left before this link should stop working.
chain_left() { echo $((CHAIN_DEADLINE - $(date +%s))); }

# chain_trigger <ID> <array index> [sbatch flags]: queue a downstream task now (e.g. the audit of a finished GA run).
chain_trigger() {
  local id=$1 idx=$2; shift 2
  local j; j=$(cd "$SLURM_SUBMIT_DIR" && u=(); for v in $(compgen -e | grep '^SLURM_' | grep -v '^SLURM_CONF$'); do u+=(-u "$v"); done; \
               env "${u[@]}" CHAIN=0 ./submit.sh "$id" --array="$idx" "$@") \
    && echo "TRIGGERED $id[$idx] as job $j" || echo "TRIGGER_FAIL $id[$idx]"
}

# pick_gpu_type <GPUs per job> <type>...: the listed gres type with the most GPUs free right now in partition "all"
# (counting only nodes that can host a whole job with >= 32 GB unallocated RAM, skipping $PICK_EXCLUDE and drained/down
# nodes); ties and an all-busy
# cluster go to the first type listed.
: "${PICK_EXCLUDE:=node805 node007}"
pick_gpu_type() {
  local n=$1; shift
  sinfo -h -N -p all -O "NodeList:20,Gres:50,GresUsed:70,StateCompact:12,AllocMem:12,Memory:12" 2>/dev/null | awk -v n="$n" -v types="$*" -v ex="$PICK_EXCLUDE" '
    BEGIN { nt = split(types, T, " "); split(ex, E, " "); for (i in E) X[E[i]] = 1 }
    !($1 in X) && $4 ~ /^(idle|mix)[^a-z]*$/ && ($6 - $5) >= 32768 {
      split($2, g, ":"); t = g[2]; tot = g[3] + 0
      u = $3; sub(/\(.*/, "", u); split(u, h, ":"); free = tot - (h[3] + 0)
      if (free >= n) cap[t] += int(free / n) * n
    }
    END { best = T[1]; for (i = 1; i <= nt; i++) if (cap[T[i]] > cap[best]) best = T[i]; print best }'
}
