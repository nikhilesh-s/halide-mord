#!/bin/bash
cd /n/fs/scratch/ak8686/dft
for ksp in 0.25 0.18; do
  rm -rf kconv_$ksp
  KSPACING=$ksp RESDIR=/n/fs/scratch/ak8686/dft/kconv_$ksp SLURM_CPUS_PER_TASK=16 nice /n/fs/scratch/ak8686/qeenv/bin/python run_qe.py $1 > /dev/null 2>&1
  /n/fs/scratch/ak8686/qeenv/bin/python -c "import json,glob; r=json.load(open(glob.glob('kconv_$ksp/*.json')[0])); print(r['formula'], 'kspacing', r['kspacing'], 'kpts', r['kpts'], 'E/atom', round(r['energy_per_atom'],4), 's', round(r['seconds']))"
done
