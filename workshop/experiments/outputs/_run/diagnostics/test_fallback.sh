#!/bin/bash
#SBATCH -J cf_fallback_test
#SBATCH -p all
#SBATCH -t 00:30:00
#SBATCH -c 4
#SBATCH --mem=24G
#SBATCH --gres=gpu:a6000:1
#SBATCH -x node805,node007
#SBATCH -o /n/fs/scratch/ak8686/matsci-rerun/_tools/fallback_test_%j.out
cd /n/fs/scratch/ak8686/matsci-rl/workshop/experiments
export SLURM_SUBMIT_DIR=$PWD MATSCI_SRC=/n/fs/scratch/ak8686/matsci-rl/workshop
source common/config.sh; source cfrl/lib.sh
activate_cf_env
PYTHONPATH=$CF_SRC "$LOCAL_TMP/cfenv/bin/python" /n/fs/scratch/ak8686/matsci-rerun/_tools/test_fallback.py /n/fs/scratch/ak8686/cf/orb-v3-conservative-inf-mpa-20250404.ckpt 2>&1 | grep -v -i warn
