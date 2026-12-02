#!/bin/bash
#SBATCH -J audit_d0 -p all -c 4 --mem=40G -t 00:59:00 -w node101 -o /n/fs/scratch/ak8686/ood/audit_d0/slurm_%j.out
source /n/fs/scratch/ak8686/rlenv/env_setup.sh || exit 3
cd /n/fs/scratch/ak8686/ood && /tmp/ak8686/pilot/bin/python audit_d0/audit.py > audit_d0/audit.log 2>&1
