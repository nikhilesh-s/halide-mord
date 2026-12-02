#!/bin/bash
#SBATCH -J cf_smoke_def -p all --gres=gpu:a5000:1 -c 16 --mem=64G -t 00:59:00 -o /n/fs/scratch/ak8686/cf/smoke_def_%j.out
cd /n/fs/scratch/ak8686/cf
mkdir -p /tmp/ak8686 && ( /tmp/ak8686/cfenv/bin/python -c "import jax" 2>/dev/null || (cd /tmp/ak8686 && tar -xf /n/fs/scratch/ak8686/cf/cfenv.tar) )
PYTHONPATH=/n/fs/scratch/ak8686/CrystalFormer /tmp/ak8686/cfenv/bin/python test_patch.py 2>&1 | grep -v -i warn | tail -2
rm -rf rl_smokedef
./rl_def.sh smokedef 2 50 2>&1 | grep -E "Traceback|Error|epoch" | tail -5
cat rl_smokedef/*/data.txt; head -c 400 rl_smokedef/*/relaxed_structures_ehull_44001.csv
