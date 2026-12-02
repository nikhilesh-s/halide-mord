import numpy as np, pandas as pd
EH = pd.read_parquet("eh_pred.parquet").drop(columns=["grace-2l-mptrj"])  # broken submission
t = pd.read_parquet("eh_true.parquet").iloc[:, 0]
sig = EH.sub(t, axis=0)            # pred - true; negative = overpredicted stability
cat = sig.abs() > 0.5
K = 2155                           # top 1%

# 1) proxy-specific hole vs shared (likely DFT-label) error
share, over, n_enr = [], [], 0
for m in EH.columns:
    s = EH[m].dropna().sort_values().index[:K]
    if cat.loc[s, m].mean() > 2 * cat[m].mean():
        n_enr += 1
    c = s[cat.loc[s, m].values]
    if len(c) == 0:
        continue
    share.append(cat.loc[c].drop(columns=m).mean(axis=1).values)
    over.append((sig.loc[c, m] < 0).mean())
share = np.concatenate(share)
print(f"models with >2x catastrophic enrichment in top-1%: {n_enr}/{EH.shape[1]}")
print(f"catastrophic top-1% picks n={len(share)}; median frac of other models also catastrophic={np.median(share):.2f}; "
      f"proxy-specific (<10% others)={np.mean(share < 0.1):.2f}; shared (>50% others)={np.mean(share > 0.5):.2f}")
print(f"frac overpredicted stability among them: {np.mean(over):.2f}")

# 2) H_A3: disagreement filter vs random-drop control, at matched k
ref_models = ["esen-30m-oam", "grace-3l-oam-l", "mattersim-v1-5m", "orb-v3", "sevennet-mf-ompa"]
rng = np.random.default_rng(0)
print("\nproxy            | top-1%: cat   prec | disagreement-filtered: cat   prec (n dropped) | random-drop control: prec")
for m in ["chgnet-0.3.0", "mace-mp-0", "m3gnet", "sevennet-0", "orb-v2-mptrj", "mace-mpa-0",
          "dpa3-v1-mptrj", "alignn", "cgcnn", "megnet"]:
    ref = EH[[r for r in ref_models if r != m]].median(axis=1)
    o = EH[m].dropna().sort_values().index
    s = o[:K]; d = (EH[m] - ref).abs()
    keep = o[(d.loc[o] <= 0.1).values][:K]
    nd = int(K - (d.loc[s] <= 0.1).sum())
    rnd = s[rng.permutation(K)[:K - nd]].append(o[K:K + nd])
    print(f"{m:16} | {cat.loc[s, m].mean():.3f} {(t[s] <= 0).mean():.3f} | "
          f"{cat.loc[keep, m].mean():.3f} {(t[keep] <= 0).mean():.3f} ({nd}) | {(t[rnd] <= 0).mean():.3f}")
