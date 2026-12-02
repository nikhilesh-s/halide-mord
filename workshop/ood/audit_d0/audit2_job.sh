#!/bin/bash
#SBATCH -J audit2_d0 -p all -c 2 --mem=24G -t 00:20:00 -x node[004-010,012-016,020-021,023-025,105,206,302,805-808,901-902,906-909,911-914] -o /n/fs/scratch/ak8686/ood/audit_d0/slurm_%j.out
source /n/fs/scratch/ak8686/rlenv/env_setup.sh || exit 3
cd /n/fs/scratch/ak8686/ood && /tmp/ak8686/pilot/bin/python audit_d0/audit2.py > audit_d0/audit2.log 2>&1
