#!/bin/bash
# Write guard shared by every family. DATA_ROOT is the original September workspace, which is also the scratch of the
# person running these jobs, so OUT_ROOT (/n/fs/scratch/$USER/matsci-rerun) may lie inside DATA_ROOT. Only the original
# input subfolders are off-limits. Keep this list in step with every $DATA_ROOT/<dir> a job or preflight reads.
DATA_ORIG_DIRS=(ood rlenv cf dft CrystalFormer qeenv uvpython cache)

# in_data_orig <path>: true if <path> is, or lies inside, an original DATA_ROOT subfolder.
# ponytail: without GNU realpath -m (macOS tests) only a trailing slash is normalized, not symlinks or "..".
in_data_orig() {
  local p root d
  p=$(realpath -m "$1" 2>/dev/null) || p=${1%/}
  root=$(realpath -m "$DATA_ROOT" 2>/dev/null) || root=${DATA_ROOT%/}
  for d in "${DATA_ORIG_DIRS[@]}"; do
    case "$p/" in "$root/$d"/*) return 0 ;; esac
  done
  return 1
}
