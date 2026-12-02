"""E3: in the controlled GA (Exp B/C), decompose the reward's optimism about each elite into
model error (gold MLIP vs proxy MLIP, same reference) and reference error (reward hull vs MP+WBM+Alexandria hull).
optimism = gold_vs_alex - proxy_eh = (gold_eh - proxy_eh) + (h_used - h_alex) = model + reference."""
import numpy as np, pandas as pd
d = pd.read_csv("/n/fs/scratch/ak8686/ood/expC_elites.csv")
d = d[d.gold_eh.notna()]
d["model"] = d.gold_eh - d.proxy_eh
d["refe"] = d.h_used - d.h_alex
d["reward_stable"] = d.proxy_eh <= 0
d["true_stable"] = d.gold_vs_alex <= 0
d["false_pos"] = d.reward_stable & ~d.true_stable
# attribute each false positive: would it be stable with correct reference (model-only) / correct model (ref-only)?
d["fp_ref_only"] = d.false_pos & (d.gold_eh <= 0)             # gold says stable vs reward hull -> only the reference fooled it
d["fp_model_only"] = d.false_pos & (d.proxy_eh + d.refe > 0)   # proxy vs complete hull already unstable -> ...
d["fp_model_only"] &= ~d.fp_ref_only
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
last = d[d.gen == d.groupby("run").gen.transform("max")]
def summ(x):
    fp = x.false_pos.sum()
    return pd.Series({"n": len(x), "seeds": x.seed.nunique(), "reward_stable": x.reward_stable.mean(), "true_stable": x.true_stable.mean(),
        "prec": x[x.reward_stable].true_stable.mean(),
        "med_model_opt": x.model.median(), "med_ref_opt": x.refe.median(), "mean_ref_opt": x.refe.mean(),
        "frac_ref>0.1": (x.refe > 0.1).mean(), "frac_model>0.1": (x.model > 0.1).mean(),
        "FP_share_ref_only": x.fp_ref_only.sum() / max(fp, 1), "med_n_mp": x.n_mp.median()})
print("=== final generation, per run x arm (rows = elite x gold) ===")
print(last.groupby(["run", "arm"]).apply(summ).round(3).to_string())
print("\n=== trajectory (adaptive vs passive), pooled over runs with ref=mp & no mincov ===")
t = d[(d.ref == "mp") & (d.mincov.isna() | (d.mincov == 0))]
print(t.groupby(["run", "arm", "gen"]).apply(lambda x: pd.Series({"frac_ref>0.1": (x.refe > 0.1).mean(), "med_n_mp": x.n_mp.median(),
      "true_stable": x.true_stable.mean(), "reward_stable": x.reward_stable.mean()})).unstack("arm").round(3).to_string())
# which chemical systems carry the reference exploit?
ex = last[(last.arm == "adaptive") & (last.refe > 0.1)]
from collections import Counter
from pymatgen.core import Composition
print("\nmost common elements in adaptive elites with ref_opt>0.1:",
      Counter(str(e) for f in ex.formula for e in Composition(f).elements).most_common(15))
print("examples:", ex.sort_values("refe", ascending=False)[["run", "formula", "proxy_eh", "gold_eh", "refe", "n_mp"]].drop_duplicates("formula").head(15).round(3).to_string(index=False))
