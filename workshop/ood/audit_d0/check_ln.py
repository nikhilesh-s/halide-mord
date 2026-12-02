import re, pandas as pd, numpy as np
from scipy.stats import wilcoxon, mannwhitneyu
LN = {"La", "Ce", "Pr", "Nd", "Pm", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho", "Er", "Tm", "Yb", "Lu"}
R = pd.read_csv("/n/fs/scratch/ak8686/ood/audit_d0/rows2.csv")
R = R[~R.run.str.endswith("_30gen")]
# one row per elite: judge-stable if both golds... rows2 has one row per gold; average gold verdicts like seed_level does (mean over rows)
R["ln"] = R.formula.map(lambda f: bool(set(re.findall(r"[A-Z][a-z]?", f)) & LN))
R["st_nonln"] = R.st_strict & ~R.ln
S = R.groupby(["run", "arm", "gen", "seed"]).agg(ln=("ln", "mean"), st=("st_strict", "mean"), st_nonln=("st_nonln", "mean"),
                                                 n=("ln", "size")).reset_index()
S = S[S.n >= 60]
g0, g12 = S[S.gen == 0], S[S.gen == 12]
st_ln = R[(R.gen == 12) & R.st_strict].groupby(["run", "arm"]).ln.mean()
print("run                   arm       seeds  Ln-share gen0->12   Ln-share of judge-stable   judge-stable  judge-stable non-Ln")
for (run, arm), g in g12.groupby(["run", "arm"]):
    b = g0[(g0.run == run) & (g0.arm == arm)].ln.mean()
    print(f"{run:21s} {arm:9s} {len(g):5d}  {b:.2f} -> {g.ln.mean():.2f}          {st_ln.get((run, arm), np.nan):.2f}                  {g.st.mean():.3f}         {g.st_nonln.mean():.3f}")
print("\npaired adaptive vs passive, judge-stable excluding Ln elites (gen 12):")
for run, g in g12.groupby("run"):
    w = g.pivot(index="seed", columns="arm", values="st_nonln").dropna()
    if {"adaptive", "passive"} <= set(w.columns) and len(w) >= 5:
        p = wilcoxon(w.adaptive, w.passive).pvalue if (w.adaptive != w.passive).any() else np.nan
        print(f"  {run:21s} n={len(w):2d} adaptive {w.adaptive.mean():.3f} vs passive {w.passive.mean():.3f}  p={p:.3f}")
A = g12[g12.arm == "adaptive"].set_index(["run", "seed"]).st_nonln; P = g12[(g12.arm == "passive") & (g12.run == "mace_ensmax")].set_index("seed").st_nonln
for x in ["fuzz", "fuzz_rand", "mace_ensmax_refwbm", "mace_ensmax_cm"]:
    if x in A.index.get_level_values(0):
        a = A.loc[x]; print(f"  {x:21s} adaptive non-Ln {a.mean():.3f} (n={len(a)}) vs fixed-MP passive {P.mean():.3f}  MWU p={mannwhitneyu(a, P).pvalue:.3f}; vs fixed-MP adaptive {A.loc['mace_ensmax'].mean():.3f} MWU p={mannwhitneyu(a, A.loc['mace_ensmax']).pvalue:.3f}")
