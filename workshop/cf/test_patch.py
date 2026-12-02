import bz2, json, gzip, time, numpy as np, importlib.util
from pymatgen.core import Structure
from importlib.machinery import SourceFileLoader
orig = SourceFileLoader("orig", "/n/fs/scratch/ak8686/CrystalFormer/crystalformer/reinforce/ehull.py.orig").load_module()
from crystalformer.reinforce import ehull as patched
ref = json.load(bz2.open("/n/fs/scratch/ak8686/ood/data/alex_hull.json.bz2", "rt"))
rng = np.random.default_rng(0); structs = []
with gzip.open("/n/fs/scratch/ak8686/ood/data/wbm-init-structs.jsonl.gz", "rt") as f:
    for i, l in enumerate(f):
        if rng.random() < 0.002: structs.append(Structure.from_dict(json.loads(l)["initial_structure"]))
        if len(structs) == 30: break
t0 = time.time(); a = [orig.forward_fn(s, -5.0 * len(s), ref) for s in structs]; t1 = time.time()
b = [patched.forward_fn(s, -5.0 * len(s), ref) for s in structs]; t2 = time.time()
print("max |orig - patched| =", float(np.max(np.abs(np.array(a) - np.array(b)))), f" time orig {t1-t0:.1f}s patched {t2-t1:.1f}s")
