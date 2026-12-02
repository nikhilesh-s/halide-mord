#!/bin/bash
# unpack env to node-local disk (same path as on login node), then run expB
mkdir -p /tmp/ak8686
if ! /tmp/ak8686/pilot/bin/python -c "import e3nn, orb_models; assert e3nn.__version__ == '0.4.4'" 2>/dev/null; then rm -rf /tmp/ak8686/pilot; tar -xf /n/fs/scratch/ak8686/ood/env.tar -C /tmp/ak8686; fi
export XDG_CACHE_HOME=/n/fs/scratch/ak8686/cache PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1
cd /n/fs/scratch/ak8686/ood && /tmp/ak8686/pilot/bin/python expB.py "$@"
