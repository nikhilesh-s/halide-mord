import numpy as np, pandas as pd
EH = pd.read_parquet("eh_pred.parquet"); t = pd.read_parquet("eh_true.parquet").iloc[:, 0]
cat = EH.sub(t, axis=0).abs() > 0.5
K = 2155
WEAK = ["chgnet-0.3.0", "m3gnet", "sevennet-0", "mace-mp-0", "orb-v2-mptrj", "alignn", "megnet", "cgcnn"]
rng = np.random.default_rng(0)
print("weak-only reference ensemble (MPtrj/MP-trained, excluding the proxy); thresholds 0.1 / 0.2 eV/atom")
print("proxy          | top-1%: cat  prec | filt0.1: cat  prec  drop | filt0.2: cat  prec  drop | rand-drop(0.1) prec")
for m in WEAK:
    ref = EH[[r for r in WEAK if r != m]].median(axis=1)
    o = EH[m].dropna().sort_values().index; s = o[:K]; d = (EH[m] - ref).abs()
    row = f"{m:14} | {cat.loc[s, m].mean():.3f} {(t[s] <= 0).mean():.3f} |"
    for thr in (0.1, 0.2):
        keep = o[(d.loc[o] <= thr).values][:K]; nd = int(K - (d.loc[s] <= thr).sum())
        row += f" {cat.loc[keep, m].mean():.3f} {(t[keep] <= 0).mean():.3f} {nd:5d} |"
        if thr == 0.1:
            rnd = s[rng.permutation(K)[:K - nd]].append(o[K:K + nd]); rp = (t[rnd] <= 0).mean()
    print(row + f" {rp:.3f}")
