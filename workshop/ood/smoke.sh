#!/bin/bash
#SBATCH -J smokeB -p all --gres=gpu:l40:1 -c 8 --mem=40G -t 00:30:00 -o logs/smoke_%j.out
rm -f expB_mace_ens_s99.jsonl
./run.sh --proxy mace --objective ens --seed 99 --gens 2 --pop 16 --children 16 --elite 8 --nproc 6 --checkpoints 0,2 || exit 1
/tmp/ak8686/pilot/bin/python -c "
import json; r=[json.loads(l) for l in open(\"expB_mace_ens_s99.jsonl\")]
ok=[x for x in r if x[\"gold_eh\"] is not None]; print(\"rows\",len(r),\"gold ok\",len(ok), set(x[\"gold\"] for x in ok))
assert len(ok) > 0.7*len(r) and {x[\"gold\"] for x in ok}=={\"orb\",\"mattersim\"}"
