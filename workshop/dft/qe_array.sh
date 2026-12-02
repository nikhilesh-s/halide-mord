#!/bin/bash
#SBATCH -J qe_dft -p all -c 16 --mem=32G -t 12:00:00 --array=0-79%24 -o /n/fs/scratch/ak8686/dft/logs/qe_%a.out
cd /n/fs/scratch/ak8686/dft && /n/fs/scratch/ak8686/qeenv/bin/python run_qe.py $SLURM_ARRAY_TASK_ID
rm -rf /tmp/ak8686/qe
