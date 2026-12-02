#!/bin/bash
#SBATCH -J cf_build -p all --gres=gpu:a5000:1 -c 8 --mem=32G -t 01:00:00 -o /n/fs/scratch/ak8686/cf/build_%j.out
set -e
export PATH=$HOME/.local/bin:$PATH UV_CACHE_DIR=/tmp/ak8686/uvcache_cf
mkdir -p /tmp/ak8686 && cd /tmp/ak8686
[ -x pilot/bin/python ] || tar -xf /n/fs/scratch/ak8686/ood/env.tar
rm -rf cfenv && cp -a pilot cfenv
sed -i "s|/tmp/ak8686/pilot|/tmp/ak8686/cfenv|g" cfenv/bin/activate
for f in cfenv/bin/*; do [ -f "$f" ] && head -c 80 "$f" | grep -q "/tmp/ak8686/pilot" && sed -i "1s|/tmp/ak8686/pilot|/tmp/ak8686/cfenv|" "$f"; done
. cfenv/bin/activate
uv pip install -q "jax[cuda12]" "dm-haiku==0.0.15" "optax==0.2.6" "pyxtal==1.1.1" joblib "git+https://github.com/zdcao121/BatchRelaxer.git"
cd /n/fs/scratch/ak8686/CrystalFormer && uv pip install -q --no-deps .
export XLA_PYTHON_CLIENT_PREALLOCATE=false
python -c "import torch, jax, haiku, optax, crystalformer, BatchRelaxer, orb_models; print(\"jax\", jax.__version__, jax.devices()); print(\"torch cuda\", torch.cuda.is_available())"
rm -rf /tmp/ak8686/uvcache_cf
cd /tmp/ak8686 && tar -cf /n/fs/scratch/ak8686/cf/cfenv.tar cfenv && ls -la /n/fs/scratch/ak8686/cf/cfenv.tar
