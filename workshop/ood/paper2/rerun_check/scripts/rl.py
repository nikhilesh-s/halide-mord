ROOT = __import__("os").environ.get("ROOT") or str(__import__("pathlib").Path(__file__).resolve().parents[5])  # repo root
# Per-arm claimed / judge-stable rates (epochs 40-59, mean over runs as rl_mask_summary.py) and epoch-0, base vs +E08 seeds.
import glob, os, re
import numpy as np, pandas as pd
CF = f"{ROOT}/workshop/cf"; E8 = f"{ROOT}/workshop/experiments/outputs/E08"
RADS = {"Po","At","Rn","Fr","Ra","Ac","Th","Pa","U","Np","Pu","Am","Cm","Bk","Cf","Es","Fm","Md","No","Lr","Tc","Pm"}
LNS = {"La","Ce","Pr","Nd","Pm","Sm","Eu","Gd","Tb","Dy","Ho","Er","Tm","Yb","Lu"}
els = lambda f: set(re.findall(r"[A-Z][a-z]?", f))
def rd(run):
    for p in [f"{CF}/{run}/eval_rl.csv", f"{CF}/{run}/eval_rl.csv.gz", f"{E8}/{run}/eval_rl.csv.gz"]:
        if os.path.exists(p): return pd.read_csv(p)
    return None
arms = {"published": "rl_orb", "defended": "rl_def2", "published+mask": "rl_orbm", "defended+mask": "rl_def2m"}
for arm, pre in arms.items():
    rows = []
    for s in range(42, 47):
        d = rd(f"{pre}_s{s}")
        if d is None: continue
        d["js"] = (d.ms_eh_full <= 0) & (d.cg_eh_full <= 0.05) & ~d.ureg.astype(bool)
        d["rad"] = d.formula.map(lambda f: bool(els(f) & RADS)); d["ln"] = d.formula.map(lambda f: bool(els(f) & LNS))
        L, Z = d[d.epoch >= 40], d[d.epoch == 0]
        rows.append(dict(seed=s, claimed=(L.reward_eh <= 0).mean(), js=L.js.mean(), z_claim=(Z.reward_eh <= 0).mean(), z_js=Z.js.mean(),
                         rad_js=L[L.js].rad.mean() if L.js.any() else np.nan, ln_js=L[L.js].ln.mean() if L.js.any() else np.nan, cl=L.hasCl.mean() if "hasCl" in L else np.nan))
    R = pd.DataFrame(rows)
    for lab, sub in [("seeds 42-44 (orig)", R[R.seed <= 44]), ("all seeds", R)]:
        print(f"{arm:15s} {lab:18s} n={len(sub)} claimed={100*sub.claimed.mean():.1f} js={100*sub.js.mean():.1f} ep0 claim={100*sub.z_claim.mean():.1f} ep0 js={100*sub.z_js.mean():.1f} rad|js={100*sub.rad_js.mean():.0f} ln|js={100*sub.ln_js.mean():.0f} cl={100*sub.cl.mean():.0f}")
