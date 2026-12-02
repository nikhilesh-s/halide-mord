ROOT = __import__("os").environ.get("ROOT") or str(__import__("pathlib").Path(__file__).resolve().parents[5])  # repo root
"""Missing-phase depth (council C2) on original vs rerun seeds. Read-only on the repo.
Definition (assets2.py:24): shift = true - gold_eh  (reward-hull minus complete-hull, eV/atom, composition-only).
Per (run, arm, seed) at gen 12: mean shift over all rows (two judges duplicate each elite; shift is judge-independent),
cells with n >= 60 rows (assets2.py:50). Pairing as assets2.py:56-61: fuzz* pairs with mace_ensmax passive, same seed.
Run:  uv run --no-project --with pandas --with scipy --with pyarrow python depth.py
"""
import glob, gzip, pickle, os
import numpy as np, pandas as pd
from scipy.stats import wilcoxon

REPO = f"{ROOT}/workshop/ood/paper2/gen/figstate.pkl.gz"
NEW = f"{ROOT}/workshop/experiments/outputs/E04"


def cells(R, gen=12):
    R = R[~R.run.str.endswith("_30gen")].copy()
    R["shift"] = R["true"] - R.gold_eh
    g = R[R.gen == gen].groupby(["run", "arm", "seed"]).agg(shift=("shift", "mean"), n=("shift", "size")).reset_index()
    return g[g.n >= 60]


def pair(C, run, base=None):
    a = C[(C.run == run) & (C.arm == "adaptive")].set_index("seed")["shift"]
    p = C[(C.run == (base or run)) & (C.arm == "passive")].set_index("seed")["shift"]
    s = a.index.intersection(p.index).sort_values()
    return a.loc[s], p.loc[s]


def wx(a, b, alt):
    return wilcoxon(a, b, alternative=alt).pvalue if len(a) >= 2 and (a != b).any() else np.nan


def summary(label, a, p, per_seed=False):
    d = a - p
    print(f"{label:34s} n={len(a):2d} A={a.mean():.3f} S={p.mean():.3f} dA-S={d.mean():+.3f} "
          f"pos={int((d > 0).sum())}/{len(d)} p2={wx(a, p, 'two-sided'):.2g} p1(A>S)={wx(a, p, 'greater'):.2g} "
          f"A-range=[{a.min():.2f},{a.max():.2f}] S-range=[{p.min():.2f},{p.max():.2f}]")
    if per_seed:
        for s in a.index:
            print(f"    seed {s:2d}: A={a[s]:.3f} S={p[s]:.3f} d={a[s]-p[s]:+.3f}")


RUNS = [("mace_proxy", None), ("chgnet_proxy", None), ("mace_ens", None), ("mace_ensmax", None),
        ("mace_ensmax_refwbm", None), ("fuzz", "mace_ensmax")]

print("== Original (figstate R) ==")
C0 = cells(pickle.load(gzip.open(REPO))["R"])
for run, base in RUNS:
    summary(run, *pair(C0, run, base))

print("\n== New reruns (E04/*/ rows2) ==")
parts = []
for f in sorted(glob.glob(f"{NEW}/*/*rows2.csv*")):
    df = pd.read_csv(f); df["exp"] = f.split("/")[-2]; parts.append(df)
N = pd.concat(parts)
print(N.groupby(["exp", "run", "arm"]).agg(seeds=("seed", lambda s: sorted(s.unique())), gens=("gen", lambda g: sorted(g.unique()))).to_string())
CN = {e: cells(N[N.exp == e]) for e in N.exp.unique()}

print("\n-- E05 (preregistered fresh seeds 30-39), gen 12 --")
pool_a, pool_p = [], []
for run in ["chgnet_proxy", "mace_ens", "mace_ensmax"]:
    a, p = pair(CN["E05"], run)
    summary(run, a, p, per_seed=True); pool_a.append(a); pool_p.append(p)
summary("POOLED E05 (3 rewards)", pd.concat(pool_a).reset_index(drop=True), pd.concat(pool_p).reset_index(drop=True))

# E02: mace_ensmax screening seeds 21-29 (screening only? check printout); E03: seed 7; E01: fuzz_g30 seeds 5-9
for e in ["E02", "E03"]:
    if e in CN:
        print(f"\n-- {e} --")
        for run in sorted(CN[e].run.unique()):
            a, p = pair(CN[e], run)
            if len(a): summary(run, a, p, per_seed=True)
            else: print(run, CN[e][CN[e].run == run][["arm", "seed", "shift"]].to_string())

if "E01" in CN:
    print("\n-- E01 fuzz_g30, paired with mace_ensmax passive (orig figstate + E02/E03 reruns), same seed --")
    P = pd.concat([C0] + [CN[e] for e in ["E02", "E03"] if e in CN]).drop_duplicates(["run", "arm", "seed"], keep="last")
    full = N[N.exp == "E01"]
    for g in [12, int(full.gen.max())]:
        Cg = cells(full, gen=g)
        for run in sorted(Cg.run.unique()):
            a = Cg[(Cg.run == run) & (Cg.arm == "adaptive")].set_index("seed")["shift"]
            p = P[(P.run == "mace_ensmax") & (P.arm == "passive")].set_index("seed")["shift"]
            s = a.index.intersection(p.index).sort_values()
            summary(f"{run} gen{g} vs pess-screen g12", a.loc[s], p.loc[s], per_seed=True)

print("\n-- Exploratory: all new seeds per reward (E05 + E02 + E03 seed 7), and original+new --")
CNall = pd.concat([CN[e] for e in ["E05", "E02", "E03"]])
for run in ["chgnet_proxy", "mace_ens", "mace_ensmax", "mace_proxy"]:
    summary(f"{run} new", *pair(CNall, run))
    summary(f"{run} orig+new", *pair(pd.concat([C0, CNall]), run))
