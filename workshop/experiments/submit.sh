#!/bin/bash
# Submit one experiment by ID, from anywhere:  ./submit.sh E01 [extra sbatch args, e.g. --gres=gpu:l40:1]
# Use DRY_RUN=1 to print the sbatch command without submitting.
# CHAIN=1 makes the job a chain of <= 60-min links in partition "all" (common/chain.sh): pass the per-link resources
# (e.g. -t 01:00:00 --gres=gpu:a6000:2 -c 12 --mem=48G); every successor link reuses them. launch_all.sh does this.
# Jobs are submitted from this folder, so each script finds common/ through $SLURM_SUBMIT_DIR.
set -euo pipefail
cd "$(dirname "$0")"
id=${1:?usage: ./submit.sh <experiment ID, e.g. E01> [sbatch args]}
shift
shopt -s nullglob
scripts=(*/"${id}"_*.sbatch)
[ ${#scripts[@]} -eq 1 ] || { echo "Expected exactly one */${id}_*.sbatch, found: ${scripts[*]:-none}"; exit 1; }
source common/config.sh
[ "${DRY_RUN:-0}" = 1 ] || mkdir -p "$OUT_ROOT/$id/logs"
if [ "${CHAIN:-0}" = 1 ]; then
  keep=()
  for a in "$@"; do case $a in --array=*|--dependency=*|-d*) ;; *) keep+=("$a") ;; esac; done
  export CHAIN=1 CHAIN_ID=$id CHAIN_SCRIPT=$PWD/${scripts[0]} CHAIN_SBATCH_ARGS="${keep[*]}"
fi
cmd=(sbatch --parsable -o "$OUT_ROOT/$id/logs/%x_%A_%a.out" "$@" "${scripts[0]}")
if [ "${DRY_RUN:-0}" = 1 ]; then echo "${cmd[*]}"; else "${cmd[@]}"; fi
