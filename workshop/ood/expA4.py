import numpy as np, pandas as pd
from scipy.stats import spearmanr
EH = pd.read_parquet("eh_pred.parquet").drop(columns=["grace-2l-mptrj"]); t = pd.read_parquet("eh_true.parquet").iloc[:, 0]
sig = EH.sub(t, axis=0); cat = sig.abs() > 0.5; K = 2155
rows = []
for m in EH.columns:
    p = EH[m]; o = p.dropna().sort_values().index; s = o[:K]
    stab_pred, stab_true = p <= 0, t <= 0
    tp = (stab_pred & stab_true).sum(); f1 = 2 * tp / (stab_pred.sum() + stab_true.sum())
    rows.append(dict(model=m, mae=sig[m].abs().mean(), f1=f1, rmse=np.sqrt((sig[m]**2).mean()),
                     left_tail=(sig[m] < -0.3).mean(), right_tail=(sig[m] > 0.3).mean(),
                     sd_err=sig[m].std(), cat1=cat.loc[s, m].mean(), prec1=(t[s] <= 0).mean()))
R = pd.DataFrame(rows)
print(f"Spearman with top-1pct catastrophic-pick rate (n={len(R)} models):")
for c in ["mae", "rmse", "f1", "sd_err", "right_tail", "left_tail"]:
    r, pv = spearmanr(R[c], R.cat1); print(f"  {c:10s} rho={r:+.2f} p={pv:.1e}")
print("partial: left_tail vs cat1 controlling for MAE (rank residuals):")
rk = R[["mae", "left_tail", "cat1"]].rank()
res = lambda y, x: y - np.polyval(np.polyfit(x, y, 1), x)
print(f"  rho={spearmanr(res(rk.left_tail, rk.mae), res(rk.cat1, rk.mae))[0]:+.2f}")
print("\nCHGNet anomaly:", R[R.model.isin(["chgnet-0.3.0", "mace-mp-0", "m3gnet", "sevennet-0"])][["model","mae","f1","left_tail","right_tail","cat1","prec1"]].round(4).to_string(index=False))

# rival for H_A3: is the disagreement filter just 'use the ensemble median as ranker'?
WEAK = ["chgnet-0.3.0", "m3gnet", "sevennet-0", "mace-mp-0", "orb-v2-mptrj", "alignn", "megnet", "cgcnn"]
print("\nproxy          | proxy-rank prec | ensemble-median-rank prec (no proxy) | proxy+filter prec")
for m in WEAK:
    others = [r for r in WEAK if r != m]; ref = EH[others].median(axis=1)
    o = EH[m].dropna().sort_values().index
    keep = o[((EH[m] - ref).abs().loc[o] <= 0.1).values][:K]
    oe = ref.dropna().sort_values().index[:K]
    ens_all = EH[WEAK].median(axis=1).dropna().sort_values().index[:K]
    print(f"{m:14} | {(t[o[:K]] <= 0).mean():.3f} | {(t[oe] <= 0).mean():.3f} | {(t[keep] <= 0).mean():.3f}")
print(f"8-model weak ensemble median as ranker: {(t[ens_all] <= 0).mean():.3f}")
R.to_csv("expA4_model_stats.csv", index=False)
