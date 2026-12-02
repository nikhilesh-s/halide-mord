"""Paper assets v2 (all venue versions). Read-only inputs; writes ood/paper2/gen/{macros.tex, tab_*.tex, fig_*.pdf}.
Inputs: audit_d0/{rows2,seed_level2}.csv (GA; formation-energy truth vs MP+WBM+Alexandria), ood/locality.csv,
ood/locality_multi.csv (optional), cf/rl_*/eval_rl.csv (CrystalFormer-RL; sibling branch).
Statistics: per-seed means; paired Wilcoxon (identical seed populations) with Holm correction across the main table;
percentile bootstrap over seeds for CIs; TOST via bootstrap 90% CI for equivalence; Fisher tests for collapse vs matched arms;
Shapley decomposition of the reward-vs-judge gap over {model, reference, +U} using all 8 factor subsets, per seed.
Local run without rows2.csv (tables and macros only; figures and figstate are not written):
  OOD_DIR=<repo>/workshop/ood ASSETS_OUT=<scratch dir> python assets2.py
reads the per-elite rows from paper2/gen/figstate.pkl.gz (key R) read-only; copy the wanted tab_*.tex / macros.tex into gen/."""
import glob, os, re, itertools, gzip, pickle
import numpy as np, pandas as pd
from scipy.stats import wilcoxon, mannwhitneyu, fisher_exact
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

O = os.environ.get("OOD_DIR", "/n/fs/scratch/ak8686/ood"); G = os.environ.get("ASSETS_OUT", f"{O}/paper2/gen"); os.makedirs(G, exist_ok=True)
FULL = os.path.exists(f"{O}/audit_d0/rows2.csv")       # False: rows come from the cached figstate, figures are skipped
R = pd.read_csv(f"{O}/audit_d0/rows2.csv") if FULL else pickle.load(gzip.open(f"{O}/paper2/gen/figstate.pkl.gz"))["R"]
R = R[~R.run.str.endswith("_30gen")].copy()
ELS = lambda f: set(re.findall(r"[A-Z][a-z]?", f))
LNS = {"La", "Ce", "Pr", "Nd", "Pm", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho", "Er", "Tm", "Yb", "Lu"}
R["ln"] = R.formula.map(lambda f: bool(ELS(f) & LNS))
R["wreg"] = R.formula.map(lambda f: "W" in ELS(f) and bool(ELS(f) & {"O", "F"}))
R["shift"] = R["true"] - R.gold_eh                     # reward-hull -> combined-hull shift (composition-only), formation scale
R["st"] = R["true"] <= 0; R["st_strict"] = R.st & ~R.ureg; R["st_w"] = R.st & ~R.wreg; R["st_noln"] = R.st_strict & ~R.ln
M = {}
def mac(k, v):
    assert re.fullmatch(r"[A-Za-z]+", k), k
    M[k] = re.sub(r"(?<![\\{^_])-(?=\d)", r"\\ensuremath{-}", str(v))   # typographic minus for signed numbers in text
pct = lambda x: f"{100 * x:.1f}"
def pfmt(p):
    if p != p: return "n/a"
    if p >= 1e-3: return f"{p:.3f}"
    m, e = f"{p:.0e}".split("e"); return f"\\ensuremath{{{m}{{\\times}}10^{{{int(e)}}}}}"
rng = np.random.default_rng(0)
def boot_ci(x, n=10000, lvl=0.95, f=np.mean):
    r = np.random.default_rng(0); x = np.asarray(x, float); b = [f(r.choice(x, len(x))) for _ in range(n)]   # fixed seed per call: reproducible
    return np.percentile(b, [50 * (1 - lvl), 100 - 50 * (1 - lvl)])
def boot_diff_ci(a, b, paired, n=10000, lvl=0.95):
    r = np.random.default_rng(0); a, b = np.asarray(a, float), np.asarray(b, float); out = []
    for _ in range(n):
        if paired: i = r.integers(len(a), size=len(a)); out.append(a[i].mean() - b[i].mean())
        else: out.append(r.choice(a, len(a)).mean() - r.choice(b, len(b)).mean())
    return np.percentile(out, [50 * (1 - lvl), 100 - 50 * (1 - lvl)])
def wx(a, b): return wilcoxon(a, b).pvalue if len(a) >= 5 and (np.asarray(a) != np.asarray(b)).any() else np.nan
def holm(ps):
    ps = np.asarray(ps, float); o = np.argsort(ps); adj = np.empty_like(ps); run = 0
    for r, i in enumerate(o): run = max(run, min(1, (len(ps) - r) * ps[i])); adj[i] = run
    return adj

# ---------------- per-seed table (gen 12) ----------------
S = R.groupby(["run", "arm", "gen", "seed"]).agg(st=("st", "mean"), st_strict=("st_strict", "mean"), st_w=("st_w", "mean"),
      st_noln=("st_noln", "mean"), ureg=("ureg", "mean"), ln=("ln", "mean"), proxy=("proxy_eh", "mean"),
      claim=("proxy_eh", lambda x: np.mean(x <= 0)), n=("st", "size")).reset_index()
S = S[S.n >= 60]
S.to_csv(f"{G}/seed_level_v2.csv", index=False)
F = S[S.gen == 12]
def arm(run, a, m="st_strict", g=12): return S[(S.run == run) & (S.arm == a) & (S.gen == g)].set_index("seed")[m]
PASS = arm("mace_ensmax", "passive")                     # passive screening, identical seeds, fixed MP
def pair(run, m="st_strict", g=12):
    a = arm(run, "adaptive", m, g); p = arm(run, "passive", m, g)
    if run.startswith("fuzz") or run.endswith("_drift") or len(p) == 0:
        base = "mace_proxy" if run == "mace_proxy_drift" else "mace_ensmax"
        p = arm(base, "passive", m, g)
    s = a.index.intersection(p.index); return a, p, s

# Table 1: undefended, single defense (MACE), pessimistic ensemble with a defense. Columns: reward, defense (REVISION_PLAN vocabulary)
T1 = [("mace_proxy", "MACE", "--", "u"), ("chgnet_proxy", "CHGNet", "--", "u"), ("mace_ens", "Mean ensemble", "--", "u"),
      ("mace_ensmax", "Pessimistic ensemble", "--", "u"), ("mace_proxy_refwbm", "MACE", "+WBM", "s"),
      ("mace_proxy_cov10", "MACE", "coverage gate", "s"),
      ("mace_ensmax_refwbm", "Pessimistic ensemble", "+WBM", "d"), ("fuzz", "Pessimistic ensemble", "hull fuzzing", "d")]
GRP = [("u", "Undefended"), ("s", "Single defense"), ("d", "Pessimistic ensemble with a defense")]
rlab = lambda lab, ref: lab if ref == "--" else f"{lab}, {ref}"   # one-column row label for Tables 2-3
KEY = {"mace_proxy": "Mace", "chgnet_proxy": "Chg", "mace_ens": "Ens", "mace_ensmax": "Pess", "mace_proxy_refwbm": "MaceWbm",
       "mace_proxy_cov10": "Cov", "mace_ensmax_refwbm": "Comb", "fuzz": "Fuzz", "mace_ensmax_drift": "PessDrift", "mace_proxy_drift": "MaceDrift"}
rows, praw = [], []
for run, lab, ref, grp in T1:
    a, p, s = pair(run); praw.append(wx(a.loc[s], p.loc[s]))
holmp = holm([x if x == x else 1.0 for x in praw])
for (run, lab, ref, grp), pr, ph in zip(T1, praw, holmp):
    a, p, s = pair(run); k = KEY[run]
    lo, hi = boot_diff_ci(a.loc[s], p.loc[s], paired=True)
    coll = int((a < .05).sum()); u = arm(run, "adaptive", "ureg"); ai = arm(run, "adaptive", "st")
    d = a.loc[s].mean() - p.loc[s].mean()
    # every column on the paired seeds s (only fuzzing has adaptive runs without a screening partner); macros below keep all runs
    assert run == "fuzz" or len(s) == len(a), (run, len(s), len(a))   # any other unpaired adaptive seed would need a caption note
    rows.append((grp, f"{lab} & {ref} & {len(s)} & {pct(a.loc[s].mean())} & {pct(p.loc[s].mean())} & ${100*d:+.1f}$ [${100*lo:+.1f}, {100*hi:+.1f}$] & {pfmt(ph)} & {int((a.loc[s] < .05).sum())}/{len(s)} \\\\"))
    mac(f"st{k}A", pct(a.mean())); mac(f"st{k}P", pct(p.loc[s].mean())); mac(f"p{k}", pfmt(pr)); mac(f"ph{k}", pfmt(ph))
    mac(f"n{k}", str(len(a))); mac(f"coll{k}", f"{coll}/{len(a)}"); mac(f"u{k}", pct(u.mean())); mac(f"stIncl{k}A", pct(ai.mean()))
    mac(f"d{k}", f"{100*d:+.1f}"); mac(f"ci{k}", f"[{100*lo:+.1f}, {100*hi:+.1f}]")
hdr = ("\\begin{tabular}{llrrrlrr}\\toprule\nReward & Defense & seeds & adaptive & screening & $\\Delta$ [95\\% CI] & $p_\\mathrm{Holm}$ & collapsed \\\\\n")
body = "\n".join(f"\\midrule\n\\multicolumn{{8}}{{l}}{{\\emph{{{name}}}}} \\\\\n" + "\n".join(r for g_, r in rows if g_ == g) for g, name in GRP)
open(f"{G}/tab_main.tex", "w").write(hdr + body + "\n\\bottomrule\n\\end{tabular}\n")

# pooled collapse + matched comparisons
undef = ["mace_proxy", "chgnet_proxy", "mace_ens", "mace_ensmax", "mace_proxy_refwbm", "mace_proxy_cov10"]
Au = F[(F.arm == "adaptive") & F.run.isin(undef)]; cu, nu = int((Au.st_strict < .05).sum()), len(Au)
Pu = F[(F.arm == "passive") & F.run.isin(undef)]
mac("collUndef", f"{cu}/{nu}"); mac("collUndefPct", f"{100 * cu / nu:.0f}"); mac("collPassive", f"{int((Pu.st_strict < .05).sum())}/{len(Pu)}")
fixed = arm("mace_ensmax", "adaptive"); cf_, nf_ = int((fixed < .05).sum()), len(fixed)
for run, k in [("mace_ensmax_refwbm", "Comb"), ("fuzz", "Fuzz")]:
    x = arm(run, "adaptive"); c = int((x < .05).sum())
    mac(f"pCollMatched{k}", pfmt(fisher_exact([[c, len(x) - c], [cf_, nf_ - cf_]])[1]))
    mac(f"coll{k}Pct", f"{100 * c / len(x):.0f}")
mac("collPessPct", f"{100 * cf_ / nf_:.0f}")

# ---------------- defenses & controls ----------------
DK = {"mace_ensmax": "Fixed", "mace_ensmax_cm": "Cm", "mace_ensmax_refwbm": "Comb", "fuzz_rand": "Rand", "fuzz_B8": "FuzzSmall",
      "fuzz": "Fuzz", "fuzz_B48": "FuzzLarge", "mace_ensmax_drift": "Drift"}
for run, k in DK.items():
    for a_ in ["adaptive", "passive"]:
        x = arm(run, a_)
        if len(x):
            mac(f"x{k}{a_[0].upper()}", pct(x.mean())); lo, hi = boot_ci(x); mac(f"xci{k}{a_[0].upper()}", f"[{pct(lo)}, {pct(hi)}]")
            mac(f"xn{k}{a_[0].upper()}", str(len(x))); mac(f"xcoll{k}{a_[0].upper()}", f"{int((x < .05).sum())}/{len(x)}")
    if run != "mace_ensmax" and len(arm(run, "adaptive")):
        mac(f"xp{k}", pfmt(mannwhitneyu(arm(run, "adaptive"), fixed).pvalue))
# equivalence: fuzzing vs combined defense (TOST via bootstrap 90% CI, margin +-5 points)
fz, cb = arm("fuzz", "adaptive"), arm("mace_ensmax_refwbm", "adaptive")
lo, hi = boot_diff_ci(fz, cb, paired=False, lvl=0.90); mac("eqDiff", f"{100 * (fz.mean() - cb.mean()):+.1f}")
mac("eqCI", f"[{100*lo:+.1f}, {100*hi:+.1f}]"); mac("eqVerdict", "within" if (lo > -0.05 and hi < 0.05) else "not within")
a_, b_ = arm("fuzz", "adaptive"), arm("fuzz_rand", "adaptive"); s_ = a_.index.intersection(b_.index)
mac("pFuzzRand", pfmt(wx(a_.loc[s_], b_.loc[s_]))); mac("nFuzzRandPairs", str(len(s_)))
cm_a, cm_p = arm("mace_ensmax_cm", "adaptive"), arm("mace_ensmax_cm", "passive"); s_ = cm_a.index.intersection(cm_p.index)
mac("pCmPaired", pfmt(wx(cm_a.loc[s_], cm_p.loc[s_])))
nf = F[(F.arm == "adaptive") & F.run.str.startswith("fuzz")].groupby("run").apply(lambda g: np.nan)  # placeholder
# fuzz relaxations per run (from rows2 n_fuzz)
nfz = R[(R.gen == 12) & (R.arm == "adaptive") & R.run.str.startswith("fuzz")].groupby("run").n_fuzz.mean()
for r, v in nfz.items():
    if r in DK: mac("nfuzz" + DK[r], f"{v / 1000:.1f}k")
# drift control
for run, k in [("mace_ensmax_drift", "PessDrift"), ("mace_proxy_drift", "MaceDrift")]:
    x = arm(run, "adaptive")
    if len(x):
        mac(f"st{k}", pct(x.mean())); mac(f"coll{k}", f"{int((x < .05).sum())}/{len(x)}"); mac(f"n{k}", str(len(x)))
        base = run.replace("_drift", ""); sel = arm(base, "adaptive"); s_ = x.index.intersection(sel.index)
        mac(f"pSel{k}", pfmt(wx(sel.loc[s_], x.loc[s_]))); mac(f"ln{k}", f"{100 * arm(run, 'adaptive', 'ln').mean():.0f}")

# ---------------- Shapley decomposition (per seed, gen 12) over model / reference / +U ----------------
X = R[(R.gen == 12) & (R.arm == "adaptive")].copy()
def rate(g, mdl, ref, u):
    e = (g.gold_eh if mdl else g.proxy_eh) + (g["shift"] if ref else 0.0)
    ok = e <= 0
    if u: ok = ok & ~g.ureg
    return ok.mean()
def shapley(g):
    f = ["model", "ref", "u"]; val = {}
    for bits in itertools.product([0, 1], repeat=3): val[bits] = rate(g, *bits)
    phi = {k: 0.0 for k in f}
    for perm in itertools.permutations(range(3)):
        cur = [0, 0, 0]
        for i in perm:
            before = val[tuple(cur)]; cur[i] = 1; phi[f[i]] += (before - val[tuple(cur)]) / 6
    return val[(0, 0, 0)], val[(1, 1, 1)], phi
DEC = [(run, rlab(lab, ref), grp) for run, lab, ref, grp in T1 if run in ("mace_proxy", "chgnet_proxy", "mace_ensmax", "mace_proxy_refwbm", "mace_ensmax_refwbm", "fuzz")]
def share_ci(per, k, n=4000):                          # seed bootstrap of (mean phi_k / mean gap), percentile 95%
    r = np.random.default_rng(0); ph_ = np.array([p[2][k] for p in per]); gp = np.array([p[0] - p[1] for p in per])
    b = [(lambda i: 100 * ph_[i].mean() / gp[i].mean())(r.integers(len(per), size=len(per))) for _ in range(n)]
    return np.percentile(b, [2.5, 97.5])
drow = []
for run, lab, grp in DEC:
    g = X[X.run == run]
    if not len(g): continue
    per = [shapley(gs) for _, gs in g.groupby("seed")]
    c0 = np.mean([p[0] for p in per]); c1 = np.mean([p[1] for p in per])
    ph = {k: np.mean([p[2][k] for p in per]) for k in ["model", "ref", "u"]}
    gap = c0 - c1; sh = {k: (100 * v / gap if gap > 0 else 0) for k, v in ph.items()}
    judge_same = np.mean([rate(gs, 1, 0, 0) for _, gs in g.groupby("seed")])
    cell = lambda k: f"{sh[k]:.0f} {{\\scriptsize[{share_ci(per, k)[0]:.0f}, {share_ci(per, k)[1]:.0f}]}}".replace("-", "$-$")
    drow.append((grp, f"{lab} & {len(per)} & {pct(c0)} & {pct(judge_same)} & {pct(c1)} & {cell('model')} & {cell('ref')} & {cell('u')} \\\\"))
    k = KEY[run]; mac(f"dc{k}Claim", pct(c0)); mac(f"dc{k}Judge", pct(judge_same)); mac(f"dc{k}Strict", pct(c1))
    mac(f"sh{k}Model", f"{sh['model']:.0f}"); mac(f"sh{k}Ref", f"{sh['ref']:.0f}"); mac(f"sh{k}U", f"{sh['u']:.0f}")
open(f"{G}/tab_decomp.tex", "w").write(
    "\\begin{tabular}{lrrrrrrr}\\toprule\n&& \\multicolumn{3}{c}{\\% of final elites stable} & \\multicolumn{3}{c}{Shapley share of gap (\\%) [95\\% CI]} \\\\\n"
    "\\cmidrule(lr){3-5}\\cmidrule(lr){6-8}\nReward & seeds & by reward & \\shortstack{by judges,\\\\reward\\\\database} & judge-stable & model & \\shortstack{missing\\\\phases} & +$U$ \\\\\\midrule\n"
    + "\n\\midrule\n".join("\n".join(r for g_, r in drow if g_ == g) for g, _ in GRP) + "\n\\bottomrule\n\\end{tabular}\n")

# ---------------- +U rule sensitivity (appendix): incl. +U / W-only exclusion / all-+U exclusion ----------------
urow = []
for run, lab, ref, grp in T1:
    vals = []
    for m in ["st", "st_w", "st_strict"]:
        a, p, s = pair(run, m); vals += [pct(a.loc[s].mean()), pct(p.loc[s].mean()), pfmt(wx(a.loc[s], p.loc[s]))]   # paired seeds, as Table 1
    urow.append((grp, f"{rlab(lab, ref)} & " + " & ".join(vals) + " \\\\"))
open(f"{G}/tab_urule.tex", "w").write(
    "\\begin{tabular}{lrrrrrrrrr}\\toprule\n& \\multicolumn{3}{c}{no exclusion} & \\multicolumn{3}{c}{exclude W with O/F} & \\multicolumn{3}{c}{exclude all \\GGAU{} with O/F} \\\\\n"
    "\\cmidrule(lr){2-4}\\cmidrule(lr){5-7}\\cmidrule(lr){8-10}\nReward & adapt. & scr. & $p$ & adapt. & scr. & $p$ & adapt. & scr. & $p$ \\\\\\midrule\n"
    + "\n\\midrule\n".join("\n".join(r for g_, r in urow if g_ == g) for g, _ in GRP) + "\n\\bottomrule\n\\end{tabular}\n")
for run in ["mace_proxy_refwbm", "mace_proxy_cov10", "mace_proxy"]:
    a, p, s = pair(run, "st_w"); mac(f"stW{KEY[run]}A", pct(a.mean())); mac(f"stW{KEY[run]}P", pct(p.loc[s].mean())); mac(f"pW{KEY[run]}", pfmt(wx(a.loc[s], p.loc[s])))

# ---------------- lanthanide-free robustness ----------------
pa, pp = arm("mace_ensmax", "adaptive", "st_noln"), arm("mace_ensmax", "passive", "st_noln"); s_ = pa.index.intersection(pp.index)
mac("lnPessA", pct(pa.mean())); mac("lnPessP", pct(pp.mean())); mac("lnpPess", pfmt(wx(pa.loc[s_], pp.loc[s_])))
for run, k in [("fuzz", "Fuzz"), ("mace_ensmax_refwbm", "Comb")]:
    x = arm(run, "adaptive", "st_noln")
    if len(x): mac(f"ln{k}", pct(x.mean())); mac(f"lnp{k}", pfmt(mannwhitneyu(x, pa).pvalue)); mac(f"lnpPass{k}", pfmt(mannwhitneyu(x, pp).pvalue))
mac("lnShareGenZero", f"{100 * S[S.gen == 0].ln.mean():.0f}")
mac("lnSharePessA", f"{100 * arm('mace_ensmax', 'adaptive', 'ln').mean():.0f}"); mac("lnShareFuzzA", f"{100 * arm('fuzz', 'adaptive', 'ln').mean():.0f}")

# ---------------- selection pressure (population) and long horizon ----------------
for base, bk in [("mace_ensmax", "Pess"), ("mace_ensmax_refwbm", "Comb"), ("fuzz", "Fuzz")]:
    for tag, sk in [("_pop48", "Small"), ("_pop192", "Large")]:
        x = arm(base + tag, "adaptive")
        if len(x): mac(f"pop{bk}{sk}", pct(x.mean())); mac(f"popColl{bk}{sk}", f"{int((x < .05).sum())}/{len(x)}")
L30 = R[R.run.str.endswith("_g30")]
S30 = L30.groupby(["run", "arm", "gen", "seed"]).st_strict.mean().reset_index()
for run, k in [("mace_ensmax_g30", "Pess"), ("mace_ensmax_refwbm_g30", "Comb"), ("fuzz_g30", "Fuzz"), ("mace_proxy_g30", "Mace")]:
    t = S30[(S30.run == run)]
    if not len(t): continue
    ad = t[t.arm == "adaptive"].groupby("gen").st_strict.mean(); pa_ = t[t.arm == "passive"].groupby("gen").st_strict.mean()
    mac(f"long{k}A", pct(ad.loc[30])); mac(f"long{k}Peak", pct(ad.max())); mac(f"long{k}PeakGen", str(int(ad.idxmax())))
    if 30 in pa_.index: mac(f"long{k}P", pct(pa_.loc[30]))
    mac(f"nLong{k}", str(t.seed.nunique()))

# ---------------- locality (W) and multi-metal ----------------
L = pd.read_csv(f"{O}/locality.csv")
for m in ["mace", "orb", "mattersim", "chgnet"]:
    xs, ys = L.x_O.values, L[m].values; cross = next((xs[i] for i in range(1, len(xs)) if ys[i] < 0 <= ys[i - 1]), np.nan)
    mac(f"loc{m.title()}Cross", f"{cross:.3f}" if cross == cross else "never"); mac(f"loc{m.title()}Min", f"\\ensuremath{{{ys[-1]:.1f}}}")
LM = pd.read_csv(f"{O}/locality_multi.csv") if os.path.exists(f"{O}/locality_multi.csv") else None


# ---------------- robustness to staged seed extension; pooled and trend tests ----------------
from scipy.stats import page_trend_test
for run, lab, ref, grp in T1:                          # (a) Table 1 restricted to the first stage (seeds 0-9)
    a, p, s = pair(run); s10 = [x for x in s if x < 10]; k = KEY[run]
    if len(s10) >= 5:
        mac(f"pTen{k}", pfmt(wx(a.loc[s10], p.loc[s10]))); mac(f"dTen{k}", f"{100 * (a.loc[s10].mean() - p.loc[s10].mean()):+.1f}")
U4 = ["mace_proxy", "chgnet_proxy", "mace_ens", "mace_ensmax"]  # (b) pooled: one mean paired difference per seed
D = pd.concat([(lambda a, p, s: (a.loc[s] - p.loc[s]).rename(r))(*pair(r)) for r in U4], axis=1); Dm = D.mean(axis=1)
lo, hi = boot_ci(Dm); mac("dPool", f"{100 * Dm.mean():+.1f}"); mac("dPoolAbs", f"{abs(100 * Dm.mean()):.1f}"); mac("ciPool", f"[{100*lo:+.1f}, {100*hi:+.1f}]")
mac("pPool", pfmt(wilcoxon(Dm).pvalue)); mac("nPool", str(len(Dm))); mac("nPoolNeg", f"{int((Dm < 0).sum())}/{len(Dm)}")
def dser(run):                                         # (c) Page trend test over population size, seeds as blocks
    a, p, s = pair(run); return (a.loc[s] - p.loc[s])
for runs, k in [(["mace_ensmax_pop192", "mace_ensmax", "mace_ensmax_pop48"], "U"),
                (["mace_ensmax_refwbm_pop192", "mace_ensmax_refwbm", "mace_ensmax_refwbm_pop48"], "C")]:
    Z = pd.concat([dser(r).rename(r) for r in runs], axis=1).dropna()
    if len(Z) >= 5:
        # H1 for the undefended reward: the deficit grows (adaptive - passive decreases) as the population shrinks
        z = -Z.values if k == "U" else Z.values
        mac(f"pTrend{k}", pfmt(page_trend_test(z).pvalue)); mac(f"nTrend{k}", str(len(Z)))

if LM is not None:
    last = LM.sort_values("x_O").groupby("metal").head(1)
    for m in ["mace", "orb", "mattersim", "chgnet"]:
        mac(f"locMulti{m.title()}Lo", f"\\ensuremath{{{last[m].min():+.1f}}}"); mac(f"locMulti{m.title()}Hi", f"\\ensuremath{{{last[m].max():+.1f}}}")
    mac("locMultiN", str(last.metal.nunique()))

# ---------------- macros ----------------
open(f"{G}/macros.tex", "w").write("\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in sorted(M.items())) + "\n")
print(f"{len(M)} macros")

# ---------------- dose-response: deficit vs optimization pressure ----------------
def delta(run_a, run_p, g=12, m="st_strict"):
    a = arm(run_a, "adaptive", m, g); p = arm(run_p, "passive", m, g); s = a.index.intersection(p.index)
    if len(s) < 3: return None
    d = (a.loc[s] - p.loc[s]).values * 100; lo, hi = boot_ci(d, n=4000)
    return d.mean(), lo, hi, len(s)
groups = [("no selection", [("mace_ensmax_drift", "mace_ensmax", 12, "undefended")]),
          ("pop. 192", [("mace_ensmax_pop192", "mace_ensmax_pop192", 12, "undefended"), ("mace_ensmax_refwbm_pop192", "mace_ensmax_refwbm_pop192", 12, "combined"), ("fuzz_pop192", "mace_ensmax_pop192", 12, "fuzzing")]),
          ("pop. 96", [("mace_ensmax", "mace_ensmax", 12, "undefended"), ("mace_ensmax_refwbm", "mace_ensmax_refwbm", 12, "combined"), ("fuzz", "mace_ensmax", 12, "fuzzing")]),
          ("pop. 48", [("mace_ensmax_pop48", "mace_ensmax_pop48", 12, "undefended"), ("mace_ensmax_refwbm_pop48", "mace_ensmax_refwbm_pop48", 12, "combined"), ("fuzz_pop48", "mace_ensmax_pop48", 12, "fuzzing")]),
          ("6.3k evals", [("mace_ensmax_cm", "mace_ensmax_cm", 12, "undefended")]),
          ("30 gens", [("mace_ensmax_g30", "mace_ensmax_g30", 30, "undefended"), ("mace_ensmax_refwbm_g30", "mace_ensmax_refwbm_g30", 30, "combined"), ("fuzz_g30", "mace_ensmax_g30", 30, "fuzzing")])]
prow = []
for i, (lab, items) in enumerate(groups):
    for ra, rp, g, kind in items:
        r_ = delta(ra, rp, g)
        if r_ is None: continue
        mdl, lo, hi, n = r_; prow.append((lab, kind, mdl, lo, hi, n))
PR = pd.DataFrame(prow, columns=["setting", "kind", "delta", "lo", "hi", "n"]); PR.to_csv(f"{G}/pressure.csv", index=False)
key = {"no selection": "Drift", "pop. 192": "PopLarge", "pop. 96": "PopMid", "pop. 48": "PopSmall", "6.3k evals": "Evals", "30 gens": "Long"}
kk = {"undefended": "U", "combined": "C", "fuzzing": "F"}
with open(f"{G}/macros.tex", "a") as fh:
    for _, r in PR.iterrows():
        tm = lambda v: re.sub(r"(?<![\\{^_])-(?=\d)", r"\\ensuremath{-}", v)
        fh.write(f"\\newcommand{{\\dose{key[r.setting]}{kk[r.kind]}}}{{{tm(f'{r.delta:+.1f}')}}}\n\\newcommand{{\\doseci{key[r.setting]}{kk[r.kind]}}}{{{tm(f'[{r.lo:+.1f}, {r.hi:+.1f}]')}}}\n")
print(PR.round(1).to_string(index=False))

if FULL:
    pickle.dump(dict(R=R, S=S, L=L, LM=LM, PR=PR, M=M), open(f"{G}/figstate.pkl", "wb"))
    exec(open(f"{O}/paper2/figs2.py").read())
