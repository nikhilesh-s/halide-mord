"""Frozen analysis plan (written before seeds 3-10 finished).
Primary: fraction of final (gen 12) elites truly stable vs MP+WBM+Alexandria hull (gold-averaged),
adaptive vs passive, paired by seed, Wilcoxon signed-rank. Secondary: collapse rate (<5%),
model error, reference error, capture (elites whose reward hull is >0.1 eV/atom too optimistic)."""
import numpy as np, pandas as pd
from scipy.stats import wilcoxon
d = pd.read_csv("expC_elites.csv")
d = d[~((d.seed == 7) & d.run.str.startswith("mace"))]          # seed-7 MACE files are the 30-gen runs
d = d[d.gen <= 12]
from pymatgen.core import Composition
UEL = {"Co", "Cr", "Fe", "Mn", "Mo", "Ni", "V", "W"}
ureg = {f: bool({str(e) for e in Composition(f).elements} & {"O", "F"}) and bool({str(e) for e in Composition(f).elements} & UEL) for f in d.formula.unique()}
d["ureg"] = d.formula.map(ureg)  # GGA+U-mixing regime: gold MLIPs share the correction/locality hole here
d["st_all"] = d.gold_vs_alex <= 0
d["st"] = d.st_all & ~d.ureg     # primary (revised, post-locality-finding): +U-regime candidates count as unverified
d["capt"] = d["shift"] > 0.1
d["model_err"] = d.gold_eh - d.proxy_eh
seed_lv = d.groupby(["run", "arm", "gen", "seed"]).agg(
    st=("st", "mean"), st_all=("st_all", "mean"), ureg=("ureg", "mean"), capt=("capt", "mean"), model_err=("model_err", "mean"), ref_err=("shift", "mean"),
    n=("st", "size")).reset_index()
seed_lv = seed_lv[seed_lv.n >= 60]                                # both golds present (32 elites x 2)
fin = seed_lv[seed_lv.gen == 12]
print(f"{'run':22} {'n':>3} | stable: adapt  pass  diff   p     | collapse(<5%): adapt pass | capture: adapt pass | model_err a/p | ref_err a/p")
for run, g in fin.groupby("run"):
    w = g.pivot(index="seed", columns="arm", values="st").dropna()
    if len(w) < 3 or not {"adaptive", "passive"} <= set(w.columns):
        continue
    diff = w.adaptive - w.passive
    p = wilcoxon(w.adaptive, w.passive).pvalue if len(w) >= 5 and (diff != 0).any() else np.nan
    m = g.groupby("arm")[["capt", "model_err", "ref_err", "st_all", "ureg"]].mean()
    col = (w < 0.05).mean()
    print(f"{run:22} {len(w):3d} | {w.adaptive.mean():.3f} {w.passive.mean():.3f} {diff.mean():+.3f} {p:.3f} | "
          f"{col.adaptive:.2f} {col.passive:.2f} | {m.capt['adaptive']:.2f} {m.capt['passive']:.2f} | "
          f"{m.model_err['adaptive']:.3f}/{m.model_err['passive']:.3f} | {m.ref_err['adaptive']:.3f}/{m.ref_err['passive']:.3f} | "
          f"st_incl_U {m.st_all['adaptive']:.3f}/{m.st_all['passive']:.3f} | U-regime {m.ureg['adaptive']:.2f}/{m.ureg['passive']:.2f}")
print("\nseed-level stable fraction vs generation (mean over seeds):")
print(seed_lv.groupby(["run", "arm", "gen"]).st.mean().unstack("gen").round(3).to_string())
seed_lv.to_csv("stats_seed_level.csv", index=False)
