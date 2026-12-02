#!/bin/bash
#SBATCH -J hull_diag
#SBATCH -p all
#SBATCH -t 01:00:00
#SBATCH -c 2
#SBATCH --mem=48G
#SBATCH -o /n/fs/scratch/ak8686/matsci-rerun/_tools/hull_diag_%j.out
B=$(ls /n/fs/scratch/ak8686/matsci-rerun/E07/rl_orb_s45/*/relaxed_structures_ehull_44001.csv | head -1)
OMP_NUM_THREADS=1 /n/fs/scratch/ak8686/qeenv/bin/python /n/fs/scratch/ak8686/matsci-rerun/_tools/hull_diag.py /n/fs/scratch/ak8686/cf/combined_ref_aligned.json.bz2 "$B"
