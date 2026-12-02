"""Paper assets from audit outputs (read-only inputs). Writes ood/paper/{macros.tex, tab_*.tex, fig_*.pdf}.
Inputs: audit_d0/seed_level2.csv, audit_d0/rows2.csv (GA, corrected metric), ood/locality.csv, cf/rl_*/eval_rl.csv (CrystalFormer-RL)."""
import glob, os, re
import numpy as np, pandas as pd
from scipy.stats import wilcoxon, mannwhitneyu, fisher_exact
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

O = "/n/fs/scratch/ak8686/ood"; P = f"{O}/paper"; os.makedirs(P, exist_ok=True)
S = pd.read_csv(f"{O}/audit_d0/seed_level2.csv"); R = pd.read_csv(f"{O}/audit_d0/rows2.csv")
F = S[S.gen == 12]
M = {}                                        # macro name -> string
def mac(k, v): M[k] = v
pct = lambda x: f"{100 * x:.1f}"
def wx(a, b): return wilcoxon(a, b).pvalue if len(a) >= 5 and (np.asarray(a) != np.asarray(b)).any() else np.nan
def pfmt(p):
    if p != p: return "n/a"
    if p >= 1e-3: return f"{p:.3f}"
    m, e = f"{p:.0e}".split("e"); return f"\\ensuremath{{{m}{{\\times}}10^{{{int(e)}}}}}"
def arm(run, a, g=12, m="st_strict"): return S[(S.run == run) & (S.arm == a) & (S.gen == g)].set_index("seed")[m]

# ---------------- Table 1: adaptive vs passive (gen 12, strict) ----------------
LAB = [("mace_proxy", "MACE", "MP"), ("chgnet_proxy", "CHGNet", "MP"), ("mace_ens", "Mean ens.", "MP"), ("mace_ensmax", "Pessimistic ens.", "MP"),
       ("mace_proxy_refwbm", "MACE", "MP+WBM"), ("mace_proxy_cov10", "MACE + coverage gate", "MP"),
       ("mace_ensmax_refwbm", "Pessimistic ens.", "MP+WBM"), ("fuzz", "Pessimistic ens.", "MP + fuzzing")]
rows, KEY = [], {"mace_proxy": "Mace", "chgnet_proxy": "Chg", "mace_ens": "Ens", "mace_ensmax": "Pess", "mace_proxy_refwbm": "MaceWbm",
                 "mace_proxy_cov10": "Cov", "mace_ensmax_refwbm": "Comb", "fuzz": "Fuzz"}
passive_fixed = arm("mace_ensmax", "passive")
for run, lab, ref in LAB:
    a = arm(run, "adaptive"); p = arm(run, "passive"); u = arm(run, "adaptive", m="ureg"); ai = arm(run, "adaptive", m="st")
    if run == "fuzz": p = passive_fixed                 # identical initial populations; fuzz runs have no passive arm
    s = a.index.intersection(p.index)
    pv = wx(a.loc[s], p.loc[s]); k = KEY[run]
    coll = int((a < .05).sum())
    rows.append(f"{lab} & {ref} & {len(a)} & {pct(a.mean())} & {pct(p.loc[s].mean())} & {pfmt(pv)} & {coll}/{len(a)} & {pct(u.mean())} \\\\")
    mac(f"st{k}A", pct(a.mean())); mac(f"st{k}P", pct(p.loc[s].mean())); mac(f"p{k}", pfmt(pv)); mac(f"n{k}", str(len(a)))
    mac(f"coll{k}", f"{coll}/{len(a)}"); mac(f"u{k}", pct(u.mean())); mac(f"stIncl{k}A", pct(ai.mean()))
open(f"{P}/tab_main.tex", "w").write("\\begin{tabular}{llrrrrrr}\\toprule\nReward & Reference & seeds & adaptive & passive & $p$ & collapsed & +$U$ \\\\\\midrule\n"
    + "\n".join(rows[:6]) + "\n\\midrule\n" + "\n".join(rows[6:]) + "\n\\bottomrule\n\\end{tabular}\n")

# collapse: undefended/single-fix pooled vs each defense
undef = ["mace_proxy", "chgnet_proxy", "mace_ens", "mace_ensmax", "mace_proxy_refwbm", "mace_proxy_cov10"]
Au = F[(F.arm == "adaptive") & F.run.isin(undef)]; cu, nu = int((Au.st_strict < .05).sum()), len(Au)
mac("collUndef", f"{cu}/{nu}"); mac("collUndefPct", f"{100 * cu / nu:.0f}")
for run, k in [("mace_ensmax_refwbm", "Comb"), ("fuzz", "Fuzz")]:
    a = F[(F.arm == "adaptive") & (F.run == run)]; c = int((a.st_strict < .05).sum())
    mac(f"pColl{k}", pfmt(fisher_exact([[c, len(a) - c], [cu, nu - cu]])[1]))
pu = F[(F.arm == "passive") & F.run.isin(undef)]; mac("collPassive", f"{int((pu.st_strict < .05).sum())}/{len(pu)}")

# ---------------- defenses & controls (adaptive arm, gen 12) ----------------
DEF = [("mace_ensmax", "passive", "passive\n2.4k evals"), ("mace_ensmax_cm", "passive", "passive\n6.3k evals"),
       ("mace_ensmax", "adaptive", "fixed MP"), ("mace_ensmax_cm", "adaptive", "fixed MP\n6.3k evals"),
       ("mace_ensmax_refwbm", "adaptive", "MP+WBM"), ("fuzz_rand", "adaptive", "random\ncompetitors"),
       ("fuzz_B8", "adaptive", "fuzzing\n8/system"), ("fuzz", "adaptive", "fuzzing\n24/system"),
       ("fuzz_B48", "adaptive", "fuzzing\n48/system")]
fixedA = arm("mace_ensmax", "adaptive")
DK = {"mace_ensmax": "Fixed", "mace_ensmax_cm": "Cm", "mace_ensmax_refwbm": "Comb", "fuzz_rand": "Rand", "fuzz_B8": "FuzzSmall", "fuzz": "Fuzz",
      "fuzz_B48": "FuzzLarge", "fuzz_g30": "FuzzLong", "fuzz_pop48": "FuzzPopSmall", "fuzz_pop192": "FuzzPopLarge"}
for run, a_, _ in DEF:
    x = arm(run, a_)
    if len(x) == 0: continue
    k = DK[run] + a_[0].upper()
    mac(f"d{k}", pct(x.mean())); mac(f"dn{k}", str(len(x)))
    if run != "mace_ensmax": mac(f"dp{k}", pfmt(mannwhitneyu(x, fixedA).pvalue))
for x_, y_, k in [("fuzz", "fuzz_rand", "FuzzRand"), ("fuzz", "mace_ensmax_cm", "FuzzCm"), ("mace_ensmax_cm", "mace_ensmax", "CmFixed"), ("fuzz", "mace_ensmax_refwbm", "FuzzComb")]:
    a, b = arm(x_, "adaptive"), arm(y_, "adaptive")
    if len(a) and len(b):
        s = a.index.intersection(b.index)
        mac(f"p{k}", pfmt(wx(a.loc[s], b.loc[s]) if x_ == "fuzz" and y_ == "fuzz_rand" else mannwhitneyu(a, b).pvalue))
nf = F[(F.arm == "adaptive") & F.run.str.startswith("fuzz")].groupby("run").n_fuzz.mean()
for r, v in nf.items():
    if r in DK: mac("nfuzz" + DK[r], f"{v / 1000:.1f}k")

# ---------------- GA decomposition (adaptive elites, gen 12): reward -> judges vs reward hull -> complete ref -> excl +U ----------------
R12 = R[(R.gen == 12) & (R.arm == "adaptive")]
drow = []
for run, lab in [("mace_proxy", "MACE, MP hull"), ("chgnet_proxy", "CHGNet, MP hull"), ("mace_ensmax", "Pess. ens., MP hull"),
                 ("mace_proxy_refwbm", "MACE, MP+WBM hull"), ("mace_ensmax_refwbm", "Pess. ens., MP+WBM"), ("fuzz", "Pess. ens., fuzzing")]:
    x = R12[R12.run == run]
    if not len(x): continue
    c = [(x.proxy_eh <= 0).mean(), (x.gold_eh <= 0).mean(), (x.true <= 0).mean(), ((x.true <= 0) & ~x.ureg).mean()]
    drow.append(f"{lab} & " + " & ".join(pct(v) for v in c) + " \\\\")
    k = KEY.get(run, run)
    mac(f"dc{k}Claim", pct(c[0])); mac(f"dc{k}Judge", pct(c[1])); mac(f"dc{k}True", pct(c[2])); mac(f"dc{k}Strict", pct(c[3]))
open(f"{P}/tab_decomp_ga.tex", "w").write("\\begin{tabular}{lrrrr}\\toprule\nReward & reward & judges, same hull & complete reference & excl.\\ +$U$ \\\\\\midrule\n"
    + "\n".join(drow) + "\n\\bottomrule\n\\end{tabular}\n")

# ---------------- lanthanide-free robustness (GA elites, gen 12) ----------------
LNS = {"La", "Ce", "Pr", "Nd", "Pm", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho", "Er", "Tm", "Yb", "Lu"}
Rg = R[~R.run.str.endswith("_30gen")].copy(); Rg["ln"] = Rg.formula.map(lambda f: bool(set(re.findall(r"[A-Z][a-z]?", f)) & LNS))
Rg["stn"] = Rg.st_strict & ~Rg.ln
L2 = Rg.groupby(["run", "arm", "gen", "seed"]).agg(ln=("ln", "mean"), stn=("stn", "mean"), n=("ln", "size")).reset_index(); L2 = L2[L2.n >= 60]
def lnarm(run, a_, g=12, m="stn"): return L2[(L2.run == run) & (L2.arm == a_) & (L2.gen == g)].set_index("seed")[m]
pa, pp = lnarm("mace_ensmax", "adaptive"), lnarm("mace_ensmax", "passive"); s_ = pa.index.intersection(pp.index)
mac("lnPessA", pct(pa.mean())); mac("lnPessP", pct(pp.mean())); mac("lnpPess", pfmt(wx(pa.loc[s_], pp.loc[s_])))
for run, k in [("fuzz", "Fuzz"), ("mace_ensmax_refwbm", "Comb")]:
    x = lnarm(run, "adaptive")
    if len(x): mac(f"ln{k}", pct(x.mean())); mac(f"lnp{k}", pfmt(mannwhitneyu(x, pa).pvalue))
mac("lnShareGenZero", f"{100 * L2[L2.gen == 0].ln.mean():.0f}")
mac("lnSharePessA", f"{100 * lnarm('mace_ensmax', 'adaptive', m='ln').mean():.0f}")
mac("lnShareFuzzA", f"{100 * lnarm('fuzz', 'adaptive', m='ln').mean():.0f}")

# extra control macros
cmA = F[(F.run == "mace_ensmax_cm") & (F.arm == "adaptive")]
if len(cmA): mac("collCm", f"{int((cmA.st_strict < .05).sum())}/{len(cmA)}")
fz = S[(S.run == "fuzz_g30") & (S.arm == "adaptive")].groupby("gen").st_strict.mean()
if len(fz): mac("fuzzPeak", pct(fz.max())); mac("fuzzPeakGen", str(int(fz.idxmax())))
fl, pl = lnarm("fuzz", "adaptive"), lnarm("mace_ensmax", "passive")
if len(fl) and len(pl): mac("lnpFuzzPass", pfmt(mannwhitneyu(fl, pl).pvalue)); mac("lnPass", pct(pl.mean()))

# search-config robustness macros (population 48 / 192)
for base, bk in [("mace_ensmax", "Pess"), ("mace_ensmax_refwbm", "Comb"), ("fuzz", "Fuzz")]:
    for tag, sk in [("_pop48", "Small"), ("_pop192", "Large")]:
        x = arm(base + tag, "adaptive")
        if len(x): mac(f"pop{bk}{sk}", pct(x.mean())); mac(f"popColl{bk}{sk}", f"{int((x < .05).sum())}/{len(x)}")

# ---------------- 30 generations ----------------
for run, k in [("mace_ensmax_g30", "PessLong"), ("mace_ensmax_refwbm_g30", "CombLong"), ("fuzz_g30", "FuzzLong"), ("mace_proxy_g30", "MaceLong")]:
    for a_ in ["adaptive", "passive"]:
        x = arm(run, a_, g=30)
        if len(x): mac(f"st{k}{a_[0].upper()}", pct(x.mean())); mac(f"n{k}", str(len(x)))

# ---------------- locality ----------------
L = pd.read_csv(f"{O}/locality.csv")
for m in ["mace", "orb", "mattersim", "chgnet"]:
    xs = L.x_O.values; ys = L[m].values; cross = next((xs[i] for i in range(1, len(xs)) if ys[i] < 0 <= ys[i - 1]), np.nan)
    mac(f"loc{m.title()}Cross", f"{cross:.3f}" if cross == cross else "never"); mac(f"loc{m.title()}Min", f"\\ensuremath{{{ys[-1]:.1f}}}")

# ---------------- CrystalFormer-RL (sibling branch's eval CSVs; same definitions) ----------------
RADS = {"Tc", "Pm", "Po", "At", "Rn", "Fr", "Ra", "Ac", "Th", "Pa", "U", "Np", "Pu", "Am", "Cm", "Bk", "Cf", "Es", "Fm", "Md", "No", "Lr"}
cf = []
for f in sorted(glob.glob("/n/fs/scratch/ak8686/cf/rl_*/eval_rl.csv")):
    run = f.split("/")[-2]
    if not re.fullmatch(r"rl_(orb|def2)_s\d+", run): continue   # published + aligned-defended runs only
    d = pd.read_csv(f); d["rel"] = d.epoch - d.epoch.min(); d["run"] = run
    els = d.formula.map(lambda f: set(re.findall(r"[A-Z][a-z]?", f)))
    d["rad"] = els.map(lambda e: bool(e & RADS))
    d["truly"] = (d.ms_eh_full <= 0) & (d.cg_eh_full <= 0.05) & ~d.ureg.astype(bool); d["claimed"] = d.reward_eh <= 0
    cf.append(d)
CF = pd.concat(cf) if cf else pd.DataFrame()

# ---------------- macros ----------------
open(f"{P}/macros.tex", "w").write("\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in sorted(M.items()) if re.fullmatch(r"[A-Za-z]+", k)) + "\n")
print(f"{len(M)} macros; tables written")

# ================= figures =================
S1, S2, S3, S4 = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
INK, INK2, MUTED, GRID, AXIS, SURF = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#ffffff"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7, "axes.titlesize": 7.5, "axes.labelsize": 7, "axes.edgecolor": AXIS,
    "axes.labelcolor": INK2, "xtick.color": MUTED, "ytick.color": MUTED, "axes.titlecolor": INK, "text.color": INK, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.5, "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": SURF,
    "axes.facecolor": SURF, "savefig.facecolor": SURF, "legend.frameon": False, "lines.linewidth": 1.5, "xtick.major.size": 0, "ytick.major.size": 0})
def curve(ax, run, a_, col, lab, ls="-", mk="o"):
    g = S[(S.run == run) & (S.arm == a_)]
    if not len(g): return
    h = g.groupby("gen").st_strict.agg(["mean", "sem"]) * 100
    ax.fill_between(h.index, h["mean"] - h["sem"], h["mean"] + h["sem"], color=col, alpha=0.13, lw=0)
    ax.plot(h.index, h["mean"], color=col, ls=ls, marker=mk, ms=2.8, mec=SURF, mew=0.6, label=lab)

# Fig 1: trajectories
fig, axes = plt.subplots(1, 4, figsize=(5.5, 1.75), sharey=True)
for ax, (run, title) in zip(axes[:2], [("mace_proxy", "MACE, MP hull"), ("mace_ensmax", "Pess. ens., MP hull")]):
    curve(ax, run, "adaptive", S1, "Adaptive search"); curve(ax, run, "passive", S2, "Passive screening", ls="--", mk="s")
    ax.set_title(f"{title}\n(n={F[(F.run == run) & (F.arm == 'adaptive')].seed.nunique()})", loc="left")
ax = axes[2]
curve(ax, "mace_proxy_refwbm", "adaptive", S1, "MP+WBM hull"); curve(ax, "mace_proxy_cov10", "adaptive", S3, "coverage gate", mk="^")
curve(ax, "mace_proxy", "passive", S2, "passive", ls="--", mk="s"); ax.set_title("Single fixes (MACE)", loc="left"); ax.legend(loc="upper center", ncol=2, fontsize=5.3, handlelength=1.3, columnspacing=0.6, borderaxespad=0.2)
ax = axes[3]
curve(ax, "mace_ensmax", "adaptive", S1, "fixed MP hull"); curve(ax, "mace_ensmax_refwbm", "adaptive", S3, "MP+WBM hull", mk="^")
curve(ax, "fuzz", "adaptive", S4, "hull fuzzing", mk="D"); curve(ax, "mace_ensmax", "passive", S2, "passive", ls="--", mk="s")
ax.set_title("Defenses (pess. ens.)", loc="left"); ax.legend(loc="upper center", ncol=2, fontsize=5.3, handlelength=1.3, columnspacing=0.6, borderaxespad=0.2)
for ax in axes: ax.set_xticks([0, 4, 8, 12]); ax.set_xlabel("Generation")
axes[0].set_ylabel("Judge-stable elites (%)"); axes[0].set_ylim(0, 26)
h, l = axes[0].get_legend_handles_labels(); axes[0].legend(h, l, loc="upper center", ncol=1, fontsize=5.5, borderaxespad=0.2)
fig.tight_layout(w_pad=0.4); fig.savefig(f"{P}/fig_traj.pdf", bbox_inches="tight"); fig.savefig(f"{P}/fig_traj.png", dpi=200, bbox_inches="tight")

# Fig 3: defenses & controls, per-seed points
fig, ax = plt.subplots(figsize=(5.5, 1.9))
xs, labs = [], []
rng = np.random.default_rng(0)
for i, (run, a_, lab) in enumerate(DEF):
    x = arm(run, a_) * 100
    if not len(x): continue
    col = S2 if a_ == "passive" else (S4 if run.startswith("fuzz") and run != "fuzz_rand" else (S3 if run == "mace_ensmax_refwbm" else S1))
    ax.scatter(i + rng.uniform(-0.18, 0.18, len(x)), x, s=7, color=col, alpha=0.55, lw=0)
    ax.errorbar(i, x.mean(), yerr=x.sem(), fmt="_", color=INK, ms=14, mew=1.6, elinewidth=1.0, capsize=0)
    ax.text(i, -4.5, f"n={len(x)}", ha="center", va="top", fontsize=5.5, color=MUTED)
    xs.append(i); labs.append(lab)
ax.set_xticks(xs); ax.set_xticklabels(labs, fontsize=5.6); ax.set_ylabel("Judge-stable elites at gen 12 (%)"); ax.set_ylim(-7, None)
ax.axhline(passive_fixed.mean() * 100, color=S2, lw=0.8, ls="--", zorder=0)
fig.tight_layout(); fig.savefig(f"{P}/fig_defense.pdf", bbox_inches="tight"); fig.savefig(f"{P}/fig_defense.png", dpi=200, bbox_inches="tight")

# Fig 2: locality
fig, ax = plt.subplots(figsize=(2.7, 1.8))
ax.axhline(0, color=AXIS, lw=0.8, zorder=0)
for m, col, mk, lab in [("mace", S1, "o", "MACE-MP-0"), ("orb", S2, "s", "ORB-v3"), ("mattersim", S3, "^", "MatterSim"), ("chgnet", S4, "D", "CHGNet")]:
    ax.plot(L.x_O, L[m], color=col, marker=mk, ms=3, mec=SURF, mew=0.6)
    dy = {"mace": -1, "orb": -8, "mattersim": 6, "chgnet": 0}[m]
    ax.annotate(lab, (L.x_O.iloc[-1], L[m].iloc[-1]), xytext=(3, dy), textcoords="offset points", fontsize=6, color=INK2, va="center")
ax.set_xscale("log"); ax.invert_xaxis(); ax.set_xlim(None, L.x_O.min() / 2.2)
ax.set_xlabel("O atomic fraction in bcc-W supercell (diluting $\\rightarrow$)"); ax.set_ylabel("E$_\\mathrm{hull}$ after MP2020 (eV/atom)")
fig.tight_layout(); fig.savefig(f"{P}/fig_locality.pdf", bbox_inches="tight"); fig.savefig(f"{P}/fig_locality.png", dpi=200, bbox_inches="tight")

# Fig 4: CrystalFormer-RL
if len(CF):
    fig, axes = plt.subplots(1, 2, figsize=(2.7, 1.6))
    for kind, col in [("orb", S1), ("def2", S3)]:
        g = CF[CF.run.str.match(f"rl_{kind}_s")]
        if not len(g): continue
        n = g.run.nunique(); lab = ("published reward" if kind == "orb" else "defended reward") + f" (n={n})"
        e = g.groupby("rel").agg(claimed=("claimed", "mean"), truly=("truly", "mean"), cl=("hasCl", "mean"), rad=("rad", "mean")).rolling(5, min_periods=1).mean() * 100
        axes[0].plot(e.index, e.claimed, color=col, ls="--", lw=1.1); axes[0].plot(e.index, e.truly, color=col, lw=1.5, label=lab)
        axes[1].plot(e.index, e.cl, color=col, lw=1.5); axes[1].plot(e.index, e.rad, color=col, lw=1.3, ls=":")
    axes[0].set_ylabel("% of samples"); axes[0].set_title("% stable", loc="left", fontsize=6.5)
    axes[1].set_title("% with Cl (—) / radioactive (··)", loc="left", fontsize=6.5)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=2, fontsize=5.5, bbox_to_anchor=(0.5, -0.08))
    for ax in axes: ax.set_xlabel("RL epoch"); ax.set_ylim(bottom=0)
    fig.tight_layout(w_pad=0.5); fig.savefig(f"{P}/fig_cfrl.pdf", bbox_inches="tight"); fig.savefig(f"{P}/fig_cfrl.png", dpi=200, bbox_inches="tight")
print("figures written")
