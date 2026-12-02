#!/bin/bash
# local DFT queue on the login node: 6 concurrent pw.x jobs x 10 ranks (60 of the 64-core per-user cap), niced
cd /n/fs/scratch/ak8686/dft
export SLURM_CPUS_PER_TASK=10
seq 0 79 | xargs -P 6 -I{} sh -c "nice -n 10 /n/fs/scratch/ak8686/qeenv/bin/python run_qe.py {} >> logs/local_{}.out 2>&1"
echo ALLDONE > logs/local_done.flag
