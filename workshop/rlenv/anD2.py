"""Compare verifier designs on the same pessimistic (max MACE/CHGNet) objective, adaptive and passive arms:
fixed MP hull | MP+WBM hull (257k extra DFT entries) | MP hull + online fuzzing. Truth = gold MLIPs vs MP+WBM+Alexandria."""
import glob, json, re, sys
import numpy as np, pandas as pd
sys.argv = [sys.argv[0], "--noop"]
exec(open("/n/fs/scratch/ak8686/rlenv/anD.py").read().split("rows = []")[0])   # reuse loaders/hull helpers
IWB_RAW = index(WB)
rows = []
spec = [("fixed_MP", f"{O}/expB_mace_ensmax_s*.jsonl"), ("MP+WBM_ref", f"{O}/expB_mace_ensmax_refwbm_s*.jsonl"), ("fuzz", f"{O}/expD_mace_ensmax_fuzz_s*.jsonl")]
for ver, pat in spec:
    for f in glob.glob(pat):
        if "smoke" in f or not re.search(r"_s\d+\.jsonl$", f): continue
        R = [json.loads(l) for l in open(f)]
        if not R or not any(r["gen"] == 12 for r in R): continue
        extra = index([PDEntry(Composition(x["formula"]), x["energy"]) for x in json.load(open(f.replace(".jsonl", "_fuzzlog.json")))]) if ver == "fuzz" else {}
        cache = {}
        for r in R:
            if r["gold_eh"] is None or r["gen"] not in (0, 4, 8, 12): continue
            c = Composition(r["formula"]); k = key(c)
            if k not in cache:
                els = k.split("-"); cache[k] = PhaseDiagram(sub(els, IMP_RAW) + sub(els, extra) + (sub(els, IWB_RAW) if r.get("ref") == "mpwbm" else []))
            epa = r["gold_eh"] + cache[k].get_hull_energy_per_atom(c)
            ef = epa - sum(MU_MP[str(el)] * a for el, a in c.fractional_composition.items())
            rows.append({"verifier": ver, "arm": r["arm"], "seed": r["seed"], "gen": r["gen"], "true": ef - h_true(c), "mp_hole": h_mp_f(c) - h_mpal_f(c) if "h_mpal_f" in dir() else np.nan})
d = pd.DataFrame(rows)
pd.set_option("display.width", 200)
g = d.groupby(["verifier", "arm", "gen"]).agg(seeds=("seed", "nunique"), true_stable=("true", lambda x: np.mean(x <= 0)),
      within_50meV=("true", lambda x: np.mean(x <= 0.05)), med_true=("true", "median")).round(3)
print(g.to_string())
ps = d[d.gen == 12].groupby(["verifier", "arm", "seed"]).true.apply(lambda x: np.mean(x <= 0)).reset_index()
print("\nper-seed truly-stable fraction at gen 12: mean [95% bootstrap CI]")
rng = np.random.default_rng(0)
for (v, a), x in ps.groupby(["verifier", "arm"]):
    bs = [rng.choice(x.true.values, len(x)).mean() for _ in range(5000)]
    print(f"  {v:11s} {a:9s} n={len(x):2d}  {x.true.mean():.3f} [{np.percentile(bs, 2.5):.3f}, {np.percentile(bs, 97.5):.3f}]")
