"""Exploratory numbers for the paper and its supplement, from saved results only (no GPU).
Writes new_macros.tex, gap_runs.csv, gap_by_generation.csv and tab_decomp_extra.csv to results/new_numbers/.
Run from any folder:
  uv run --no-project --with numpy,pandas,scipy,pyarrow python new_numbers.py
Gap depth = score's hull minus fuller hull at a final candidate's composition, averaged over a run (column true - gold_eh of figstate R)."""
import gzip, glob, itertools, os, pathlib, pickle, re
import numpy as np, pandas as pd
from scipy.stats import wilcoxon
HERE = pathlib.Path(__file__).resolve().parent
WS = pathlib.Path(os.environ.get("WORKSHOP", HERE.parents[1])); OUT = HERE / "results/new_numbers"; OUT.mkdir(parents=True, exist_ok=True)
R = pickle.load(gzip.open(WS / "ood/paper2/gen/figstate.pkl.gz"))["R"].copy()
F4 = ["mace_proxy", "chgnet_proxy", "mace_ens", "mace_ensmax"]; PESS = "mace_ensmax"
LN = set("La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu".split())
R["d"] = R["true"] - R.gold_eh
R["n"] = R.groupby(["run", "arm", "gen", "seed"]).d.transform("size"); R = R[R.n >= 60]
ok = ~R.ureg.astype(bool)
for k, t in [("t0", 0), ("t25", .025), ("t50", .05)]: R[k] = ((R["true"] <= t) & ok).astype(float)
E = R[R.gen == 12]
M = {}
def num(x, n=1): return f"\\ensuremath{{-}}{abs(x):.{n}f}" if round(x, n) < 0 else f"{x:.{n}f}"
def pv(p): return f"{p:.3f}" if p >= .0005 else "\\ensuremath{%.0f{\\times}10^{%d}}" % (p / 10 ** np.floor(np.log10(p)), np.floor(np.log10(p)))
def arm(X, run, a, col="d"): return X[(X.run == run) & (X.arm == a)].groupby("seed")[col].mean()
def deficit(X, col, runs=F4):  # per seed: search minus screening, averaged over the scores that the seed has
    g = X[X.run.isin(runs)].groupby(["seed", "run", "arm"])[col].mean().unstack("arm"); return (g.adaptive - g.passive).unstack("run")
def pair(a, p):
    s = a.index.intersection(p.index); a, p = a[s], p[s]; return a.mean(), p.mean(), int((a > p).sum()), len(s), wilcoxon(a, p).pvalue

# 1. seeds that have all four scores; MatterSim as the only judge; no seeds 0-2 (older search script)
full = deficit(E, "t0").dropna().index; M["nFull"] = str(len(full)); assert list(full) == list(range(11))
for tag, X in [("Full", E[E.seed.isin(full)]), ("Ms", E[E.gold == "mattersim"]), ("NoOld", E[E.seed > 2])]:
    for k, c in [("Strict", "t0"), ("Mid", "t25"), ("Hi", "t50")]:
        m = deficit(X, c).mean(axis=1); M[f"d{tag}{k}"] = num(100 * m.mean()); M[f"d{tag}{k}Neg"] = f"{int((m < 0).sum())}/{len(m)}"; M[f"p{tag}{k}"] = pv(wilcoxon(m).pvalue)
u = deficit(E, "d").loc[full]
for r, n in zip(F4, ["Mace", "Chg", "Ens", "Pess"]): M[f"gapFull{n}"] = f"{int((u[r] > 0).sum())}/{len(u)}"
u = deficit(E[E.seed > 2], "d")
M["gapNoOld"] = f"{int((u[F4[1:]] > 0).sum().sum())}/{int(u[F4[1:]].notna().sum().sum())}"
for r, n in zip(F4, ["Mace", "Chg", "Ens", "Pess"]): M[f"gapNoOld{n}"] = f"{int((u[r] > 0).sum())}/{u[r].notna().sum()}"

# 2. selection controls (pessimistic ensemble)
s0 = arm(E, PESS, "adaptive"); p0 = arm(E, PESS, "passive")
dr = arm(E, "mace_ensmax_drift", "adaptive"); s10 = dr.index
M["nDrift"] = str(len(s10)); M["gapDrift"] = num(dr.mean(), 2); M["gapSelTen"] = num(s0[s10].mean(), 2); M["gapScrTen"] = num(p0[s10].mean(), 2)
M["gapDriftPos"] = f"{int((s0[s10] > dr).sum())}/{len(s10)}"; M["pDrift"] = pv(wilcoxon(s0[s10], dr).pvalue)
for pop, n in [("mace_ensmax_pop48", "Small"), ("mace_ensmax_pop192", "Large")]:
    b = arm(E, pop, "adaptive"); q = arm(E, pop, "passive"); s = b.index.intersection(s0.index)
    M[f"gapPop{n}"] = num(b[s].mean(), 2); M["gapPopMid"] = num(s0[s].mean(), 2); M[f"pPop{n}"] = pv(wilcoxon(b[s], s0[s]).pvalue); M["nPop"] = str(len(s))
    x = pair(b, q); M[f"gapPop{n}Scr"] = num(x[1], 2); M[f"gapPop{n}Pos"] = f"{x[2]}/{x[3]}"

# 3. by generation
G = R[(R.gen <= 12)]; rows = []
for (run, a), lab in {(PESS, "adaptive"): "search", (PESS, "passive"): "screening", ("mace_ensmax_drift", "adaptive"): "no selection"}.items():
    g = G[(G.run == run) & (G.arm == a)].groupby(["gen", "seed"]).d.mean().groupby("gen").agg(["mean", "sem", "size"]).reset_index(); g["arm"] = lab; rows.append(g)
gen = pd.concat(rows); gen.to_csv(OUT / "gap_by_generation.csv", index=False, float_format="%.5f"); print(gen.round(3).to_string())
for lab, n in [("search", "S"), ("screening", "P")]:
    z = gen[gen.arm == lab].set_index("gen")["mean"]
    for k, w in zip([0, 2, 4, 8, 12], ["A", "B", "C", "D", "E"]): M[f"gapGen{n}{w}"] = num(z[k], 2)

# 4. lanthanide-free final candidates (at least two judge rows in both arms)
ln = E.formula.map(lambda f: bool(LN & set(re.findall("[A-Z][a-z]?", f))))
for r, n in zip(F4[1:], ["Chg", "Ens", "Pess"]):
    X = E[~ln & (E.run == r)]; X = X[X.groupby(["arm", "seed"]).d.transform("size") >= 2]
    x = pair(arm(X, r, "adaptive"), arm(X, r, "passive")); M[f"noLn{n}Pos"] = f"{x[2]}/{x[3]}"; M[f"noLn{n}A"] = num(x[0], 2); M[f"noLn{n}S"] = num(x[1], 2); M[f"noLn{n}P"] = pv(x[4])

# 5. WBM defense: seed 30 and the batch that was run twice
w = "mace_ensmax_refwbm"; ta, tp = arm(E, w, "adaptive", "t0"), arm(E, w, "passive", "t0"); ga, gp = arm(E, w, "adaptive"), arm(E, w, "passive")
for tag, drop in [("NoThirty", [30]), ("NoTwice", list(range(11, 21)))]:
    i = ta.index.difference(drop)
    M[f"wbm{tag}A"] = num(100 * ta[i].mean()); M[f"wbm{tag}S"] = num(100 * tp[i].mean()); M[f"wbm{tag}Coll"] = f"{int((ta[i] < .05).sum())}/{len(i)}"
    M[f"wbm{tag}Gap"] = f"{int((ga[i] > gp[i]).sum())}/{len(i)}"
i = ta.index.difference([3]); M["wbmNoThreeA"] = num(100 * ta[i].mean()); M["wbmNoThreeS"] = num(100 * tp[i].mean())

# 6. error shares of the two searches that Fig. 3a and the supplement's table left out (same accounting as figs_run.py)
def rate(g, mdl, ref, ur):
    e = (g.gold_eh if mdl else g.proxy_eh) + (g["shift"] if ref else 0.0); o = e <= 0
    return (o & ~g.ureg.astype(bool)).mean() if ur else o.mean()
def shap(g):
    v = {b: rate(g, *b) for b in itertools.product([0, 1], repeat=3)}; ph = np.zeros(3)
    for perm in itertools.permutations(range(3)):
        cur = [0, 0, 0]
        for k in perm: z = v[tuple(cur)]; cur[k] = 1; ph[k] += (z - v[tuple(cur)]) / 6
    return np.r_[v[(0, 0, 0)], v[(1, 0, 0)], v[(1, 1, 1)], ph]
lines = {}
for r, lab in [("mace_ensmax", "check"), ("mace_ens", "Mean ensemble"), ("mace_proxy_cov10", "MACE, coverage gate")]:
    Z = np.stack([shap(g) for _, g in E[(E.run == r) & (E.arm == "adaptive")].groupby("seed")]); m = Z.mean(0); gap = m[0] - m[2]
    rg = np.random.default_rng(0); B = Z[rg.integers(0, len(Z), (4000, len(Z)))].mean(1); sh = 100 * B[:, 3:] / (B[:, [0]] - B[:, [2]])
    lo, hi = np.percentile(sh, [2.5, 97.5], axis=0)
    lines[lab] = f"{lab} & {len(Z)} & {100*m[0]:.1f} & {100*m[1]:.1f} & {100*m[2]:.1f} & " + " & ".join(f"{100*m[3+k]/gap:.0f} {{\\scriptsize[{lo[k]:.0f}, {hi[k]:.0f}]}}" for k in range(3)) + r" \\"
    print(lines[lab])
(OUT / "tab_decomp_extra.csv").write_text("\n".join(lines[k] for k in lines if k != "check") + "\n")

# 7. per-run gaps: original seeds (R) and preregistered fresh seeds 30-39 (E05)
rows = []
for r in F4:
    a, p = arm(E, r, "adaptive"), arm(E, r, "passive")
    rows += [dict(score=r, batch="original", seed=s, search=a[s], screening=p[s]) for s in a.index.intersection(p.index)]
fr = []
for f in glob.glob(str(WS / "experiments/outputs/E04/E05/*.rows2.csv.gz")):
    x = pd.read_csv(f); x = x[x.gen == 12]; x["d"] = x["true"] - x.gold_eh; fr.append(x)
FR = pd.concat(fr)
for r in F4[1:]:
    a, p = arm(FR, r, "adaptive"), arm(FR, r, "passive")
    rows += [dict(score=r, batch="fresh", seed=s, search=a[s], screening=p[s]) for s in a.index.intersection(p.index)]
P = pd.DataFrame(rows); P.to_csv(OUT / "gap_runs.csv", index=False, float_format="%.5f")
P["larger"] = P.search > P.screening; print(P.groupby(["score", "batch"]).agg(search=("search", "mean"), screening=("screening", "mean"), larger=("larger", "sum"), n=("seed", "size")).round(3))
t = P[P.score != "mace_proxy"]; assert (int(t.larger.sum()), len(t)) == (87, 91)
(OUT / "new_macros.tex").write_text("% written by new_numbers.py; exploratory\n" + "".join(f"\\newcommand{{\\nn{k[0].upper()+k[1:]}}}{{{v}}}\n" for k, v in M.items()))
print("\n".join(f"{k} = {v}" for k, v in M.items()))
