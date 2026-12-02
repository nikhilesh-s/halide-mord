#!/bin/bash
# residual-relaxation check: full vc-relax at converged k for two refuted +U candidates (after the small-reference driver ends)
cd /n/fs/scratch/ak8686/dft
while ps -u ak8686 -o args | awk '$2=="./run_small.sh"' | grep -q .; do sleep 60; done
export SLURM_CPUS_PER_TASK=6 KSPACING=0.25 RESDIR=/n/fs/scratch/ak8686/dft/results_k2_relax CALC=vc-relax
PY=/n/fs/scratch/ak8686/qeenv/bin/python
for f in Tl2W6O2 W6As2O2; do
  i=$($PY -c "import json;J=json.load(open('dft_plan.json'))['jobs'];print([k for k,j in enumerate(J) if j['id']=='cand_A_Uhole_$f'][0])")
  nice -n 10 $PY run_qe.py $i relaxcheck >> logs/relaxcheck_$f.out 2>&1 &
done
wait
