ROOT = __import__("os").environ.get("ROOT") or str(__import__("pathlib").Path(__file__).resolve().parents[5])  # repo root
# Recompute council-C2 missing-phase depth macros: old (figstate) vs merged (figstate + E02/E03 rows), plus E05 (exploratory).
import gzip, pickle, glob, sys
import numpy as np, pandas as pd
from scipy.stats import wilcoxon
P2 = f"{ROOT}/workshop/ood/paper2"
OUT = sys.argv[1]
R0 = pickle.load(gzip.open(f"{P2}/gen/figstate.pkl.gz"))["R"]
R0 = R0[~R0.run.str.endswith("_30gen")].copy()
def load(pat):
    fs = sorted(glob.glob(f"{OUT}/{pat}"))
    return pd.concat([pd.read_csv(f) for f in fs]) if fs else pd.DataFrame()
NEW = pd.concat([load("E04/E02/*.rows2.csv.gz"), load("E04/E03/*.rows2.csv.gz")])
E05 = load("E04/E05/*.rows2.csv.gz")
def prep(R):
    R = R.copy(); R["shift"] = R["true"] - R.gold_eh; return R
def table(R, label):
    R = prep(R); G = R[R.gen == 12]
    n = G.groupby(["run","arm","seed"]).size(); keep = n[n >= 60].index
    S = G.groupby(["run","arm","seed"])["shift"].mean().loc[keep]
    print(f"== {label}")
    for run in ["mace_proxy","chgnet_proxy","mace_ens","mace_ensmax","mace_proxy_refwbm","mace_ensmax_refwbm","fuzz"]:
        try: a = S.loc[run, "adaptive"]
        except KeyError: continue
        try:
            p = S.loc["mace_ensmax","passive"] if run == "fuzz" else S.loc[run, "passive"]
        except KeyError: continue
        s = a.index.intersection(p.index)
        if len(s) == 0: continue
        a, p = a.loc[s], p.loc[s]
        pv = wilcoxon(a, p).pvalue if len(s) >= 5 else float("nan")
        print(f"{run:20s} n={len(s):2d} A={a.mean():.2f} S={p.mean():.2f} pos={(a>p).sum()}/{len(s)} p={pv:.2g}")
table(R0, "OLD (figstate, should match manual_macros depth*)")
table(pd.concat([R0, NEW]), "MERGED original seeds (figstate + E02 + E03)")
if len(E05): table(E05, "E05 fresh seeds 30-39 (exploratory, not preregistered)")
