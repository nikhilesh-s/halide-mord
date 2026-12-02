import glob, re, sys, numpy as np, pandas as pd
from scipy.stats import wilcoxon, PermutationMethod
E = sys.argv[1]
R = pd.concat(map(pd.read_csv, glob.glob(f"{E}/*.rows2.csv.gz"))); R = R[R.seed.between(30, 39)]
R["st"] = R.st.astype(str).eq("True")
n = R.groupby(["run", "seed", "arm", "gen"]).size(); print("cells !=64 rows:\n", n[n != 64])
g = R[R.gen == 12].copy()
def hal(f):
    c = {e: int(k or 1) for e, k in re.findall(r"([A-Z][a-z]?)(\d*)", f)}
    tot = sum(c.values()); return sum(v for e, v in c.items() if e in ("Cl", "Br", "I")) / tot
g["halfrac"] = g.formula.map(hal)
g["X10"] = g.halfrac >= 10/12 - 1e-9
s = g[g.seed == 35]
print("\nseed 35 st by judge:"); print(s.groupby(["run", "arm", "gold"]).st.mean().unstack().round(3))
print("\nseed 35: halogen-rich (>=10/12 halide) elites and their share of stable rows")
print(s.groupby(["run", "arm"]).apply(lambda x: pd.Series(dict(n_X10_elites=x.X10.sum() // 2, stable_rows=x.st.sum(), stable_from_X10=(x.st & x.X10).sum()))).to_string())
print("\nall seeds, adaptive gen12: # halogen-rich (>=10/12) elites per (run, seed)")
print(g[g.arm == "adaptive"].groupby(["seed", "run"]).X10.sum().div(2).unstack().astype(int).to_string())
print("\nmost negative 'true' among seed-35 adaptive stable rows:"); print(s[s.arm == "adaptive"].nsmallest(12, "true")[["run", "formula", "gold", "true", "proxy_eh"]].to_string())
# st if X10 elites treated as not stable (diagnostic only)
S = g.assign(st2=g.st & ~g.X10).groupby(["seed", "run", "arm"])[["st", "st2"]].mean()
for col in ["st", "st2"]:
    d = S[col].unstack("arm"); D = (d.adaptive - d.passive).unstack("run").mean(axis=1)
    for lab, DD in [("all", D), ("no35", D.drop(35))]:
        p = wilcoxon(DD, alternative="less", zero_method="wilcox", method=PermutationMethod(n_resamples=np.inf)).pvalue
        print(f"{col:4s} {lab:5s} n={len(DD)} mean={100*DD.mean():+.2f} neg={(DD<0).sum()} p1={p:.4f}")
