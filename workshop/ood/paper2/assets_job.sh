#!/bin/bash
#SBATCH -J assets2 -p all -c 2 --mem=16G -t 00:20:00 -x node[004-010,012-016,020-021,023-025,105,206,302,805-808,901-902,906-909,911-914] -o /n/fs/scratch/ak8686/ood/paper2/assets_%j.out
source /n/fs/scratch/ak8686/rlenv/env_setup.sh || exit 3
cd /n/fs/scratch/ak8686/ood/paper2 && /tmp/ak8686/pilot/bin/python assets2.py 2>&1 | grep -vi warn
