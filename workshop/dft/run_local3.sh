#!/bin/bash
# converged-k DFT queue (results_k2): fast-track (U-hole/model-hole) first; max 5 concurrent run_qe.py x 10 ranks
cd /n/fs/scratch/ak8686/dft
export SLURM_CPUS_PER_TASK=10 KSPACING=0.25 RESDIR=/n/fs/scratch/ak8686/dft/results_k2
PY=/n/fs/scratch/ak8686/qeenv/bin/python
nrun() { ps -u ak8686 -o args | awk '$2=="run_qe.py"' | wc -l; }
order="$(cat fast_idx.txt) $(seq 0 79 | tr '\n' ' ')"
seen=" "
for i in $order; do
  case "$seen" in *" $i "*) continue;; esac; seen="$seen$i "
  id=$($PY -c "import json;print(json.load(open('dft_plan.json'))['jobs'][$i]['id'])")
  [ -f "$RESDIR/$id.json" ] && continue
  while [ "$(nrun)" -ge 5 ]; do sleep 20; done
  nice -n 10 $PY run_qe.py $i >> logs/k2_$i.out 2>&1 &
  sleep 2
done
wait
echo ALLDONE > logs/k2_done.flag
