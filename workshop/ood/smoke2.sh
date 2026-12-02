#!/bin/bash
#SBATCH -J smoke2 -p all --gres=gpu:a5000:1 -c 8 --mem=48G -t 00:30:00 -o logs/smoke2_%j.out
./run.sh --proxy mace --objective proxy --ref mpwbm --mincov 10 --tag _smoke --seed 98 --gens 2 --pop 16 --children 16 --elite 8 --nproc 6 --checkpoints 0,2 || exit 1
/tmp/ak8686/pilot/bin/python -c "
import json; r=[json.loads(l) for l in open(\"expB_mace_proxy_smoke_s98.jsonl\")]
ok=[x for x in r if x[\"gold_eh\"] is not None]; print(\"rows\",len(r),\"gold ok\",len(ok), \"has atoms\", sum(x[\"atoms\"] is not None for x in r), \"ref\", {x[\"ref\"] for x in r})
assert len(ok) > 0.7*len(r)"
