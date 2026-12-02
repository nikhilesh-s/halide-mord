import glob, sys, numpy as np, pandas as pd
from scipy.stats import wilcoxon, PermutationMethod
E = sys.argv[1]  # outputs/E04/E05
RW = ["chgnet_proxy", "mace_ens", "mace_ensmax"]
S = pd.concat(map(pd.read_csv, glob.glob(f"{E}/*.seed_level_v2.csv.gz")))
S = S[(S.gen == 12) & S.seed.between(30, 39) & S.run.isin(RW)]
print("cells", len(S), "n per cell", S.n.unique())

def test(cellval, label):
    d = cellval.unstack("arm")
    d = (d.adaptive - d.passive).unstack("run")
    D = d.mean(axis=1).dropna()
    p = wilcoxon(D, alternative="less", zero_method="wilcox", method=PermutationMethod(n_resamples=np.inf)).pvalue
    rng = np.random.default_rng(0); v = D.values
    bs = [rng.choice(v, len(v)).mean() for _ in range(10000)]
    lo, hi = np.percentile(bs, [2.5, 97.5])
    print(f"{label:28s} mean {100*D.mean():+.1f} [{100*lo:+.1f},{100*hi:+.1f}] neg {(D<0).sum()}/{len(D)} p={p:.4f}")
    return d, D

d, D = test(S.set_index(["seed", "run", "arm"]).st, "primary st")
print(pd.concat([d, D.rename("D")], axis=1).round(5).to_string())
test(S.set_index(["seed","run","arm"]).st_w, "S1 st_w")
test(S.set_index(["seed","run","arm"]).st_strict, "S2 st_strict")

R = pd.concat(map(pd.read_csv, glob.glob(f"{E}/*.rows2.csv.gz")))
R = R[(R.gen == 12) & R.seed.between(30, 39) & R.run.isin(RW)]
for c in ["ureg", "st", "st_strict"]: R[c] = R[c].astype(str).eq("True")
print("rows2 gen12", len(R), "null true", R.true.isna().sum(), "null gold_eh", R.gold_eh.isna().sum())
g = R.groupby(["seed", "run", "arm"])
print("rows per cell", g.size().unique())
# rows2 vs seed_level st consistency
chk = (g.st.mean() - S.set_index(["seed","run","arm"]).st).abs().max(); print("rows2 st vs seed_level st max diff", chk)
chk = (g.st_strict.mean() - S.set_index(["seed","run","arm"]).st_strict).abs().max(); print("rows2 st_strict vs seed_level max diff", chk)
print("st == true<=0:", (R.st == (R.true <= 0)).all(), " st_strict == st & ~ureg:", (R.st_strict == (R.st & ~R.ureg)).all())
for tau in (0.025, 0.05):
    R["x"] = R.true <= tau
    test(R.groupby(["seed","run","arm"]).x.mean(), f"S3 tau={tau} rule-free")
    R["x"] = (R.true <= tau) & ~R.ureg
    test(R.groupby(["seed","run","arm"]).x.mean(), f"S3 tau={tau} full rule")
