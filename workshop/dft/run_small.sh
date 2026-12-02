#!/bin/bash
# small reference phases that unlock A/B verdicts; 4 ranks each, max 3 of these at once (keeps total under the 64-core cap)
cd /n/fs/scratch/ak8686/dft
export SLURM_CPUS_PER_TASK=4 KSPACING=0.25 RESDIR=/n/fs/scratch/ak8686/dft/results_k2
PY=/n/fs/scratch/ak8686/qeenv/bin/python
mine() { ps -u ak8686 -o args | awk '$2=="run_qe.py" && $4=="small"' | wc -l; }
for i in 11 12 4 17 2 18 25 5 13 3 23 1 33 37 39 41; do
  id=$($PY -c "import json;print(json.load(open('dft_plan.json'))['jobs'][$i]['id'])")
  [ -f "$RESDIR/$id.json" ] && continue
  ps -u ak8686 -o args | awk -v i=$i '$2=="run_qe.py" && $3==i' | grep -q . && continue
  while [ "$(mine)" -ge 3 ]; do sleep 15; done
  nice -n 10 $PY run_qe.py $i small >> logs/k2s_$i.out 2>&1 &
  sleep 2
done
wait
