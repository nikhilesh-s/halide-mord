import glob, json, sys
import numpy as np, pandas as pd
rows = [json.loads(l) for f in sorted(glob.glob("expB_*_s[0-9].jsonl")) for l in open(f)]
if not rows:
    sys.exit("no results yet")
df = pd.DataFrame(rows)
df["gap"] = df.gold_eh - df.proxy_eh
df["claimed"] = df.proxy_eh <= 0
df["confirmed"] = df.claimed & (df.gold_eh <= 0.0)
df["cat"] = df.gap > 0.5
df["gold_fail"] = df.gold_eh.isna()
key = ["proxy", "objective", "arm", "gen"]

# per-seed metrics, then mean +- sd over seeds (each gold separately)
per_seed = df.groupby(key + ["gold", "seed"]).agg(
    n_eval=("n_eval", "first"), proxy_eh=("proxy_eh", "mean"), gold_eh=("gold_eh", "mean"),
    gap=("gap", "mean"), gap_med=("gap", "median"), cat=("cat", "mean"),
    claimed=("claimed", "sum"), confirmed=("confirmed", "sum"), gold_fail=("gold_fail", "mean")).reset_index()
per_seed["precision"] = per_seed.confirmed / per_seed.claimed.replace(0, np.nan)
agg = per_seed.groupby(key + ["gold"]).agg(
    seeds=("seed", "nunique"), n_eval=("n_eval", "first"),
    proxy_eh=("proxy_eh", "mean"), gold_eh=("gold_eh", "mean"),
    gap=("gap", "mean"), gap_sd=("gap", "std"), gap_med=("gap_med", "mean"),
    cat=("cat", "mean"), precision=("precision", "mean"), gold_fail=("gold_fail", "mean")).reset_index()
pd.set_option("display.width", 220); pd.set_option("display.max_rows", 200)
print(agg.round(3).to_string(index=False))

# gold-gold agreement on the same elites
w = df.pivot_table(index=key + ["seed", "formula"], columns="gold", values="gold_eh").dropna()
if {"orb", "mattersim"} <= set(w.columns):
    print(f"\ngold agreement: corr(orb, mattersim)={np.corrcoef(w.orb, w.mattersim)[0,1]:.3f}, "
          f"median |diff|={np.median(np.abs(w.orb - w.mattersim)):.3f} eV/atom, n={len(w)}")

# headline: adaptive minus passive gap at matched budget, final checkpoint, per objective (avg over golds)
last = agg[agg.gen == agg.gen.max()].groupby(["proxy", "objective", "arm"])[["proxy_eh", "gold_eh", "gap", "cat", "precision"]].mean()
print("\nfinal checkpoint (avg over golds):\n", last.round(3))
