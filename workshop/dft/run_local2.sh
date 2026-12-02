#!/bin/bash
# reordered local DFT queue: fast-track (U-hole/model-hole) first; max 6 concurrent run_qe.py (60 cores)
cd /n/fs/scratch/ak8686/dft
export SLURM_CPUS_PER_TASK=10
PY=/n/fs/scratch/ak8686/qeenv/bin/python
order="$(cat fast_idx.txt) $(seq 0 79 | tr '\n' ' ')"
seen=" "
for i in $order; do
  case "$seen" in *" $i "*) continue;; esac; seen="$seen$i "
  id=$($PY -c "import json;print(json.load(open('dft_plan.json'))['jobs'][$i]['id'])")
  [ -f "results/$id.json" ] && continue
  pgrep -u ak8686 -f "run_qe.py $i( |$)" >/dev/null && continue
  while [ "$(pgrep -u ak8686 -fc 'python run_qe.py [0-9]')" -ge 6 ]; do sleep 20; done
  nice -n 10 $PY run_qe.py $i >> logs/local_$i.out 2>&1 &
  sleep 2
done
wait
echo ALLDONE > logs/local_done.flag
