#!/bin/bash
# Watchdog for the chained reruns (common/watchdog.py): one pass, then requeue itself 10 min later until no experiment job
# is left. Start once from workshop/experiments:  sbatch common/watchdog.sbatch   Stop: scancel -n matsci_watchdog
#SBATCH -J matsci_watchdog
#SBATCH -p all
#SBATCH -c 1
#SBATCH --mem=1G
#SBATCH -t 00:05:00
#SBATCH -o /n/fs/scratch/ak8686/matsci-rerun/_tools/watchdog_%j.out
cd "$SLURM_SUBMIT_DIR"
source common/config.sh
python3 common/watchdog.py; rc=$?
# one watchdog at a time: requeue only if no other pending copy exists
if [ "$rc" = 0 ] && [ -z "$(squeue -u "$USER" -h -n matsci_watchdog -t PD -o %i)" ]; then
  u=(); for v in $(compgen -e | grep '^SLURM_' | grep -v '^SLURM_CONF$'); do u+=(-u "$v"); done
  env "${u[@]}" sbatch --parsable --begin=now+10minutes common/watchdog.sbatch
fi
find /n/fs/scratch/ak8686/matsci-rerun/_tools -maxdepth 1 -name 'watchdog_*.out' -mmin +120 -delete 2>/dev/null
exit 0
