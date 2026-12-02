#!/bin/bash
#SBATCH -J qe_full -p all -c 16 --mem=32G -t 24:00:00 -o /n/fs/scratch/ak8686/dft/logs/full_%a.out
cd /n/fs/scratch/ak8686/dft
IDX=$(tr " " "\n" < full_relax_idx.txt | sed -n "$((SLURM_ARRAY_TASK_ID+1))p")
export CALC=vc-relax NSTEP=150 KSPACING=0.25 RESDIR=/n/fs/scratch/ak8686/dft/results_k2_full PREVDIR=/n/fs/scratch/ak8686/dft/results_k2_relax:/n/fs/scratch/ak8686/dft/results
/n/fs/scratch/ak8686/qeenv/bin/python run_qe.py $IDX
rm -rf /tmp/ak8686/qe
