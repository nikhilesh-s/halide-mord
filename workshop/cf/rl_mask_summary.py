"""Masked RL (radioactive elements blocked) vs unmasked: does closing the radioactive hole let the defended reward
produce more judge-stable materials, or does RL move to the next hole?"""
import numpy as np, pandas as pd
from scipy.stats import ttest_ind
from pymatgen.core import Composition, Element
CF = "/n/fs/scratch/ak8686/cf"
RAD = lambda f: any(Element(str(e)).Z >= 84 or str(e) in ("Tc", "Pm") for e in Composition(f).elements)
LN = lambda f: any(57 <= Element(str(e)).Z <= 71 for e in Composition(f).elements)
arms = {"published": ["rl_orb_s42", "rl_orb_s43", "rl_orb_s44"], "defended": ["rl_def2_s42", "rl_def2_s43", "rl_def2_s44"],
        "published+mask": ["rl_orbm_s42", "rl_orbm_s43"], "defended+mask": ["rl_def2m_s42", "rl_def2m_s43"]}
rows, tops = [], {}
for arm, runs in arms.items():
    js_all = []
    for r in runs:
        d = pd.read_csv(f"{CF}/{r}/eval_rl.csv")
        d["js"] = (d.ms_eh_full <= 0) & (d.cg_eh_full <= 0.05) & ~d.ureg
        d["rad"] = d.formula.map(RAD); d["ln"] = d.formula.map(LN)
        L, E = d[d.epoch >= 40], d[d.epoch <= 10]
        rows.append(dict(arm=arm, run=r, claimed=(L.reward_eh <= 0).mean(), js=L.js.mean(), js_nonrad=(L.js & ~L.rad).mean(),
                         js_nonrad_nonLn=(L.js & ~L.rad & ~L.ln).mean(), rad=L.rad.mean(), ln_early=E.ln.mean(), ln_late=L.ln.mean(),
                         cl_late=L.hasCl.mean(), ln_among_js=L[L.js].ln.mean() if L.js.any() else np.nan))
        js_all.append(L[L.js].formula)
    tops[arm] = pd.concat(js_all).value_counts().head(6).to_dict()
R = pd.DataFrame(rows)
pd.set_option("display.width", 250)
print(R.round(3).to_string(index=False))
print()
g = R.groupby("arm", sort=False).mean(numeric_only=True)
print(g.round(3).to_string())
print()
for a, b in [("defended+mask", "published+mask"), ("defended+mask", "defended"), ("published+mask", "published")]:
    for k in ["js", "js_nonrad", "js_nonrad_nonLn", "claimed"]:
        x, y = R[R.arm == a][k], R[R.arm == b][k]
        print(f"{a:15s} vs {b:15s} {k:16s} {x.mean():.3f} vs {y.mean():.3f}  Welch p={ttest_ind(x, y, equal_var=False).pvalue:.3f}")
print()
for a, t in tops.items(): print(a, "top judge-stable:", t)
R.to_csv(f"{CF}/rl_mask_summary.csv", index=False)
