import gzip, pickle, collections
import numpy as np, pandas as pd
from scipy.stats import spearmanr
from pymatgen.core import Composition
EH = pd.read_parquet("eh_pred.parquet").drop(columns=["grace-2l-mptrj"]); t = pd.read_parquet("eh_true.parquet").iloc[:, 0]
summ = pd.read_csv("data/wbm-summary.csv.gz", index_col="material_id", usecols=["material_id", "formula", "n_sites"])
sig = EH.sub(t, axis=0); K = 2155

# training-density proxy: number of MP entries containing each element
ppd = pickle.load(gzip.open("data/ppd-mp.pkl.gz", "rb"))
mp_count = collections.Counter(str(e) for ent in ppd.all_entries for e in ent.composition.elements)

sel_all, sel_cat = collections.Counter(), collections.Counter()
nel_all, nel_cat = [], []
for m in EH.columns:
    s = EH[m].dropna().sort_values().index[:K]
    for mid in s:
        els = [str(e) for e in Composition(summ.formula[mid]).elements]
        c = abs(sig.at[mid, m]) > 0.5
        for e in els:
            sel_all[e] += 1
            if c: sel_cat[e] += 1
        (nel_cat if c else nel_all).append(len(els))
tot_all, tot_cat = sum(sel_all.values()), sum(sel_cat.values())
rows = [dict(el=e, n_sel=sel_all[e], enrich=(sel_cat[e] / tot_cat) / (sel_all[e] / tot_all), mp=mp_count.get(e, 0))
        for e in sel_all if sel_all[e] >= 200]
R = pd.DataFrame(rows).sort_values("enrich", ascending=False)
r, p = spearmanr(R.enrich, R.mp)
print(f"elements={len(R)}; Spearman(enrichment in catastrophic picks, MP entry count) = {r:+.2f} (p={p:.1e})")
print("most enriched:", R.head(10)[["el", "enrich", "mp"]].round(2).to_string(index=False))
print("least enriched:", R.tail(6)[["el", "enrich", "mp"]].round(2).to_string(index=False))
print(f"mean #elements: catastrophic picks {np.mean(nel_cat):.2f} vs other top picks {np.mean(nel_all):.2f}")
