import glob, sys, numpy as np, pandas as pd
from scipy.stats import wilcoxon
ws = sys.argv[1]
U4 = ["mace_proxy", "chgnet_proxy", "mace_ens", "mace_ensmax"]
orig = pd.read_csv(f"{ws}/ood/paper2/gen/seed_level_v2.csv.gz")
new = pd.concat(pd.read_csv(f) for d in ("E02", "E03") for f in glob.glob(f"{ws}/experiments/outputs/E04/{d}/*.seed_level_v2.csv.gz"))
K = ["run", "arm", "gen", "seed"]
print("overlap orig/new keys:", len(orig.merge(new, on=K)))
A = pd.concat([orig, new]); A = A[(A.gen == 12) & A.run.isin(U4) & (A.n >= 60)]
print("gen12 U4 cells with n<64:", (A.n < 64).sum())
for col in ("st_strict", "st"):
    d = A.pivot_table(index=["seed", "run"], columns="arm", values=col)
    d = (d.adaptive - d.passive).dropna()
    D = d.groupby("seed").mean()
    r = wilcoxon(D)   # scipy default, two-sided
    ra = wilcoxon(D, method="asymptotic")
    print(f"{col}: n={len(D)} mean={100*D.mean():+.3f} neg={(D<0).sum()} p_default={r.pvalue:.6g} p_asym={ra.pvalue:.6g}")
print("per-seed reward counts:", d.groupby("seed").size().value_counts().to_dict())
