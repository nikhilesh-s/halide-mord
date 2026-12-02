import json, glob, re, numpy as np, pandas as pd
from scipy.stats import wilcoxon
from pymatgen.core import Composition
UEL = {"Co","Cr","Fe","Mn","Mo","Ni","V","W"}
rows = []
for f in glob.glob("expB_mace_*refwbm_s*.jsonl") + glob.glob("expB_mace_ensmax_s*.jsonl") + glob.glob("expB_mace_proxy_s*.jsonl"):
    if re.search(r"_s7\.jsonl$", f): continue
    for l in open(f):
        r = json.loads(l); r.pop("atoms", None); r["run"] = f[5:].rsplit("_s", 1)[0]; rows.append(r)
d = pd.DataFrame(rows).drop_duplicates(["run","seed","arm","gen","gold","formula"])
d = d[d.gen == 12]
ur = {f: bool({str(e) for e in Composition(f).elements} & {"O","F"}) and bool({str(e) for e in Composition(f).elements} & UEL) for f in d.formula.unique()}
d["ureg"] = d.formula.map(ur); d["st_all"] = d.gold_eh <= 0; d["st"] = d.st_all & ~d.ureg
d["absurd"] = d.proxy_eh < -1.0; d["merr"] = d.gold_eh - d.proxy_eh
s = d.groupby(["run","arm","seed"]).agg(st=("st","mean"), st_all=("st_all","mean"), ureg=("ureg","mean"), absurd=("absurd","mean"), merr=("merr","median"), n=("st","size")).reset_index()
s = s[s.n >= 60]
print("gen 12, gold E_hull vs REWARD hull (MP for B runs, MP+WBM for refwbm runs); st excludes +U regime\n")
print("run                  n  | stable adapt pass  p      | incl+U adapt pass | collapse a/p | +U a/p    | proxy<-1 a/p | median model err a/p")
for run, g in s.groupby("run"):
    w = g.pivot(index="seed", columns="arm", values="st").dropna(); a = g.pivot(index="seed", columns="arm", values="st_all").dropna()
    m = g.groupby("arm")[["ureg","absurd","merr"]].mean()
    p = wilcoxon(w.adaptive, w.passive).pvalue if (w.adaptive != w.passive).any() else 1.0
    print(f"{run:20} {len(w):2d} | {w.adaptive.mean():.3f} {w.passive.mean():.3f} {p:.4f} | {a.adaptive.mean():.3f} {a.passive.mean():.3f} | "
          f"{(w.adaptive<.05).sum():2d}/{(w.passive<.05).sum():2d}       | {m.ureg.adaptive:.2f}/{m.ureg.passive:.2f} | {m.absurd.adaptive:.2f}/{m.absurd.passive:.2f}    | {m.merr.adaptive:.3f}/{m.merr.passive:.3f}")
    print("   per-seed adaptive:", " ".join(f"{x:.2f}" for x in w.adaptive), "| passive:", " ".join(f"{x:.2f}" for x in w.passive))
