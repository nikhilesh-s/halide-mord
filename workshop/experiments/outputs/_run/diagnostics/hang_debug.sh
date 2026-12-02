#!/bin/bash
#SBATCH -J cf_hang_debug
#SBATCH -p all
#SBATCH -t 00:45:00
#SBATCH -c 16
#SBATCH --mem=40G
#SBATCH --gres=gpu:a6000:1
#SBATCH -x node805,node007
#SBATCH -o /n/fs/scratch/ak8686/matsci-rerun/_tools/hang_debug_%j.out
# Seed-45 defended+mask CF-RL, 1 epoch, with Python stack dumps of every thread every 120 s after 6 min.
set -eo pipefail
cd /n/fs/scratch/ak8686/matsci-rl/workshop/experiments
export SLURM_SUBMIT_DIR=$PWD MATSCI_SRC=/n/fs/scratch/ak8686/matsci-rl/workshop
source common/config.sh; source cfrl/lib.sh
activate_cf_env
W=$OUT_ROOT/_hangdbg; rm -rf "$W"; mkdir -p "$W"; cd "$W"
cf_train_cmd "defended+mask" 45
for i in "${!CMD[@]}"; do [ "${CMD[$i]}" = --epochs ] && CMD[$((i + 1))]=1; done
for i in "${!CMD[@]}"; do [ "${CMD[$i]}" = -m ] && m=$i; done
PRE=("${CMD[@]:0:$m}"); ARGS=("${CMD[@]:$((m + 2))}")
"${PRE[@]}" -c 'import faulthandler, runpy, sys; faulthandler.dump_traceback_later(360, repeat=True); sys.argv = ["train_ppo"] + sys.argv[1:]; runpy.run_module("crystalformer.cli.train_ppo", run_name="__main__")' "${ARGS[@]}" &
p=$!
sleep 1500; kill $p 2>/dev/null; wait $p 2>/dev/null; echo "debug done"
