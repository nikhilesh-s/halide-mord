#!/bin/bash
# Shared settings for every job in workshop/experiments. Each .sbatch script sources this file.
# Override any value with `export NAME=value` before running ./submit.sh (sbatch passes the environment through).

# This repo's workshop/ folder, checked out on ionic.
: "${MATSCI_SRC:=$HOME/matsci-rl/workshop}"
# Inputs from the original September runs (Anish's workspace): data, hull caches, env tarballs, model weights.
# Jobs only read the original subfolders (ood, rlenv, cf, dft, CrystalFormer, qeenv, uvpython, cache).
# Note: /n/fs/scratch deletes files older than two weeks, so these inputs must still exist (preflight checks).
: "${DATA_ROOT:=/n/fs/scratch/ak8686}"
# Every new output goes under here, one folder per experiment ID. Never inside the original subfolders above.
: "${OUT_ROOT:=/n/fs/scratch/$USER/matsci-rerun}"
# Node-local disk for unpacked environments and DFT scratch. The CS guide also offers /scratch/$USER, but the original
# jobs unpacked the env to /tmp/$USER/pilot and ran QE in /tmp/$USER, so keep that path: the env was built and tested there.
: "${LOCAL_TMP:=/tmp/$USER}"
# The MLIP environment the original GA, fuzzing, audit and RL-eval jobs used (MACE, CHGNet, ORB, MatterSim).
: "${MLIP_ENV_TAR:=$DATA_ROOT/ood/env.tar}"
# Quantum ESPRESSO driver environment used by dft/run_qe.py.
: "${QE_PYTHON:=$DATA_ROOT/qeenv/bin/python}"
# Model-weight cache. Seeded from DATA_ROOT/cache by preflight.sh so nothing downloads mid-job.
: "${XDG_CACHE_HOME:=$OUT_ROOT/cache}"

export MATSCI_SRC DATA_ROOT OUT_ROOT LOCAL_TMP MLIP_ENV_TAR QE_PYTHON XDG_CACHE_HOME
export PYTHONUNBUFFERED=1 OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}"
MLIP_PYTHON="$LOCAL_TMP/pilot/bin/python"
export MLIP_PYTHON

# Unpack the MLIP env to node-local disk once per node. Same logic as rlenv/env_setup.sh, but path-configurable.
activate_mlip_env() {
  mkdir -p "$LOCAL_TMP"
  exec 9>"$LOCAL_TMP/.unpack.lock"
  flock 9
  _mlip_ok() { "$MLIP_PYTHON" -c "import e3nn, orb_models, mace, chgnet; assert e3nn.__version__ == '0.4.4'" 2>/dev/null; }
  if ! _mlip_ok; then
    rm -rf "$LOCAL_TMP/pilot"
    local avail
    avail=$(df --output=avail -k "$LOCAL_TMP" | tail -1)
    if [ "$avail" -lt 12000000 ]; then echo "ENV_FAIL: $LOCAL_TMP on $(hostname) has only ${avail}KB free"; exit 3; fi
    tar -xf "$MLIP_ENV_TAR" -C "$LOCAL_TMP"
    _mlip_ok || { echo "ENV_FAIL: MLIP env unpack broken on $(hostname)"; exit 3; }
  fi
  flock -u 9
}
