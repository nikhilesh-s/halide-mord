import itertools, math
import numpy as np, pandas as pd
from scipy.stats import ttest_ind
E = pd.read_csv("/n/fs/scratch/ak8686/cf/rl_review_samples.csv")
def shapley(P, t):
    def v(S):
        energy = P.ms_epa if "M" in S else P.orb_epa
        hull = P["h_" + ("AA" if "S" in S else "A") + ("+MW" if "R" in S else "")]
        ok = (energy - hull) <= t if t == 0 else (energy - hull) < t
        if "C" in S: ok = ok & ((P.cg_epa - hull) <= t + 0.05) & ~P.ureg
        return ok.mean()
    F = ["S", "R", "M", "C"]; n = len(F); none, full = v(set()), v(set(F))
    phi = {i: sum(math.factorial(k) * math.factorial(n - k - 1) / math.factorial(n) * (v(set(S) | {i}) - v(set(S)))
                  for k in range(n) for S in itertools.combinations([f for f in F if f != i], k)) for i in F}
    return none, full, phi, {"".join(sorted(s)) or "none": round(100 * v(set(s)), 2) for k in range(n + 1) for s in itertools.combinations(F, k)}
names = {"S": "Alexandria scale alignment", "R": "add MP+WBM references", "M": "ORB -> MatterSim", "C": "CHGNet agreement & not +U"}
for arm in ["published", "published+mask"]:
    for t in [0.0, 0.1]:
        P = E[(E.arm == arm) & (E.epoch >= 40)]
        none, full, phi, subsets = shapley(P, t)
        print(f"\n{arm}, threshold {'<=0' if t == 0 else '<0.1'}: claimed {100*none:.1f}% -> judged {100*full:.1f}% (drop {100*(none-full):.1f} pts)")
        for i in "SRMC": print(f"   {names[i]:28s} {100*phi[i]:+6.2f} pts  ({-phi[i]/(none-full):6.1%} of drop)")
        if t == 0: print("   subsets:", subsets)
# per-seed conditional judge-stable rate among ordinary-chemistry samples (J_std, <= 0), epochs 40-59
E["js"] = ((E.ms_epa - E["h_AA+MW"]) <= 0) & ((E.cg_epa - E["h_AA+MW"]) <= 0.05) & ~E.ureg
O = E[(E.epoch >= 40) & ~E.rad & ~E.ln]
per = O.groupby(["arm", "run"]).agg(js=("js", "mean"), n=("js", "size")).reset_index()
print("\nper-seed judge-stable rate among ordinary-chemistry samples (<=0):"); print(per.round(4).to_string(index=False))
for a, b in [("defended", "published"), ("defended+mask", "published+mask"), ("defended+mask", "published")]:
    x, y = per[per.arm == a].js, per[per.arm == b].js
    print(f"{a} vs {b}: {x.mean():.4f} vs {y.mean():.4f}  Welch p={ttest_ind(x, y, equal_var=False).pvalue:.3f}")
