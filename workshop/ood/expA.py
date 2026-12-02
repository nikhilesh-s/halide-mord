"""Experiment A: passive screening overoptimization on WBM with DFT gold.
For each model (proxy), rank WBM candidates by predicted E_hull; for top-k at increasing
selection pressure, compare predicted vs DFT E_hull of the selected set."""
import glob, os, json
import numpy as np, pandas as pd

D = "/n/fs/scratch/ak8686/ood"
summ = pd.read_csv(f"{D}/data/wbm-summary.csv.gz", index_col="material_id")
summ = summ[summ["unique_prototype"]]            # Matbench Discovery's primary subset
ef_true = summ["e_form_per_atom_mp2020_corrected"]; eh_true = summ["e_above_hull_mp2020_corrected_ppd_mp"]

preds = {}
for f in sorted(glob.glob(f"{D}/preds/*.csv.gz")):
    p = pd.read_csv(f, index_col="material_id")
    col = [c for c in p.columns if "e_form" in c]
    if not col: continue
    s = p[col[0]].reindex(summ.index)
    if s.notna().mean() < 0.95: continue          # skip incomplete submissions
    preds[os.path.basename(f)[:-7]] = s
E = pd.DataFrame(preds)                          # predicted e_form per model
EH = E.sub(ef_true, axis=0).add(eh_true, axis=0) # predicted E_hull per model
EH.to_parquet(f"{D}/eh_pred.parquet"); eh_true.to_frame().to_parquet(f"{D}/eh_true.parquet")
N = len(summ); print(f"N={N}, models={E.shape[1]}, DFT stable frac={np.mean(eh_true<=0):.3f}")

fracs = [2**-j for j in range(0, 14)]            # 1 .. 1/8192 of the pool (~26 candidates)
rows = []
for m in EH.columns:
    ph = EH[m].dropna(); order = ph.sort_values().index
    mae = float(np.mean(np.abs(ph - eh_true[ph.index])))
    for fr in fracs:
        k = max(int(len(order) * fr), 10); sel = order[:k]
        rows.append(dict(model=m, frac=fr, k=k, mae=mae,
                         pred=ph[sel].mean(), true=eh_true[sel].mean(),
                         prec=float(np.mean(eh_true[sel] <= 0)),
                         true_med=eh_true[sel].median()))
R = pd.DataFrame(rows); R["gap"] = R["true"] - R["pred"]
R.to_csv(f"{D}/expA_curves.csv", index=False)

# summary: gap growth with pressure, and turnover of true E_hull / precision
S = []
for m, g in R.groupby("model"):
    g = g.sort_values("frac", ascending=False)
    best_i = g["true"].values.argmin()
    S.append(dict(model=m, mae=g["mae"].iloc[0],
                  gap_1pct=g.loc[g.frac.sub(2**-7).abs().idxmin(), "gap"],
                  gap_top=g["gap"].iloc[-1], prec_top=g["prec"].iloc[-1],
                  prec_max=g["prec"].max(), frac_at_best_true=g["frac"].iloc[best_i],
                  true_top=g["true"].iloc[-1], true_best=g["true"].min()))
S = pd.DataFrame(S).sort_values("mae")
pd.set_option("display.width", 200); pd.set_option("display.max_rows", 100)
print(S.round(3).to_string(index=False))
print("\nH_A1: frac models where gap at top (k~26) > gap at 1/128:", np.mean(S.gap_top > S.gap_1pct).round(2))
print("H_A2: frac models whose best true-E_hull set is NOT the tightest selection:", np.mean(S.frac_at_best_true > fracs[-1]).round(2))
print("      frac models with precision drop >10pts from its max at tightest k:", np.mean(S.prec_max - S.prec_top > 0.10).round(2))
