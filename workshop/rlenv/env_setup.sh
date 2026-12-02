#!/bin/bash
# Unpack the MLIP env to node-local /tmp exactly once per node (flock guards concurrent jobs on the same node).
mkdir -p /tmp/ak8686
exec 9>/tmp/ak8686/.unpack.lock
flock 9
ok() { /tmp/ak8686/pilot/bin/python -c "import e3nn, orb_models, mace, chgnet; assert e3nn.__version__ == '0.4.4'" 2>/dev/null; }
if ! ok; then
  rm -rf /tmp/ak8686/pilot            # remove any partial unpack left by an earlier failed job before checking space
  avail=$(df --output=avail -k /tmp | tail -1)
  if [ "$avail" -lt 12000000 ]; then echo "ENV_FAIL: /tmp on $(hostname) has only ${avail}KB free"; exit 3; fi
  tar -xf /n/fs/scratch/ak8686/ood/env.tar -C /tmp/ak8686
  ok || { echo "ENV_FAIL: unpack broken on $(hostname)"; exit 3; }
fi
flock -u 9
