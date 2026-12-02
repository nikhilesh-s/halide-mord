#!/bin/bash
#SBATCH -J cf_smoke2 -p all --gres=gpu:a5000:1 -c 16 --mem=64G -t 00:59:00 -o /n/fs/scratch/ak8686/cf/smoke2_%j.out
mkdir -p /tmp/ak8686 && cd /tmp/ak8686 && ( /tmp/ak8686/cfenv/bin/python -c "import jax" 2>/dev/null || tar -xf /n/fs/scratch/ak8686/cf/cfenv.tar )
cd /n/fs/scratch/ak8686/cf && PYTHONPATH=/n/fs/scratch/ak8686/CrystalFormer /tmp/ak8686/cfenv/bin/python test_patch.py 2>&1 | grep -v -i warn
rm -rf rl_smoke2; date; ./rl.sh smoke2 3 100; date; cat rl_smoke2/*/data.txt; ls -la --time-style=+%H:%M:%S rl_smoke2/*/
