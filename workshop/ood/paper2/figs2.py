# Figures for paper2 (exec'd at the end of assets2.py; uses R, S, arm, PASS, L, LM, PR, M, G, O, rng from there).
# One semantic palette for the whole paper; each hue keeps one meaning in every figure (audit details/figs.md #28, writing.md #18-19):
#   error terms   model = BLUE, missing phases / reference = ORANGE, GGA+U correction = VIOLET, judge-stable = INK2
#   MLIP energies after the MP2020 correction: MACE / ORB / MatterSim = VIOLET shades with distinct line styles; CHGNet (no correction) = CYAN
#   (INK = undefended adaptive search / published RL reward only; it no longer marks CHGNet)
#   search arms   undefended adaptive = INK, screening = GRAY (dashed), no selection = GRAY_L (dotted),
#                 combined defense / defended RL reward = AQUA, hull fuzzing = MAGENTA (random competitors MAGENTA_L),
#                 +WBM = OLIVE, coverage gate = BROWN
#   RL chemistry  ordinary = INK2, lanthanide = AMBER, radioactive = RED, claimed but not judge-stable = FOG
# Text always wears ink, never a series color; identity comes from the mark beside it.
import numpy as np, pandas as pd, matplotlib as mpl, matplotlib.pyplot as plt, glob
from matplotlib.patches import Patch, Rectangle
from matplotlib.lines import Line2D

BLUE, ORANGE, AQUA, AMBER, VIOLET, RED = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#4a3aa7", "#e34948"
VIOLET_L, VIOLET_M = "#9085e9", "#6d5fcf"
CYAN = "#0a8fb0"                       # CHGNet gets its own colour; INK stays "undefended adaptive search"
MAGENTA, MAGENTA_L, OLIVE, BROWN = "#c2368c", "#e7a3cd", "#7d8a1c", "#8f5b2e"
INK, INK2, MUTED, GRID, AXIS, SURF = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#ffffff"
GRAY, GRAY_L, FOG = "#898781", "#b9b8b1", "#e6e5df"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 6.8, "axes.titlesize": 7.0, "axes.labelsize": 6.8, "axes.titleweight": "bold",
    "axes.titlepad": 6, "axes.edgecolor": AXIS, "axes.linewidth": 0.6, "axes.labelcolor": INK2, "xtick.color": MUTED, "ytick.color": MUTED,
    "xtick.labelsize": 6.2, "ytick.labelsize": 6.2, "axes.titlecolor": INK, "text.color": INK, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.5, "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": SURF, "axes.facecolor": SURF,
    "savefig.facecolor": SURF, "legend.frameon": False, "legend.fontsize": 6.2, "legend.handlelength": 1.6, "lines.linewidth": 1.4,
    "lines.solid_capstyle": "round", "lines.dash_capstyle": "round", "xtick.major.size": 0, "ytick.major.size": 0,
    "xtick.major.pad": 2.5, "ytick.major.pad": 2.5, "pdf.fonttype": 42, "axes.axisbelow": True,
    "figure.constrained_layout.use": True, "figure.constrained_layout.h_pad": 0.02, "figure.constrained_layout.w_pad": 0.02})
import os
TW = float(os.environ.get("FIGTW", "5.5"))   # text width (in) the figures are drawn for; placed at \linewidth
SUF = os.environ.get("FIGSUF", "")           # file suffix of the width variant ("-n": LNCS, 4.8 in)
MLIPS = [("mace", VIOLET, "o", "MACE", "-"), ("orb", VIOLET_M, "s", "ORB", (0, (4, 1.6))), ("mattersim", VIOLET_L, "^", "MatterSim", (0, (1, 1.3))),
         ("chgnet", CYAN, "D", "CHGNet", "-")]
mlip_handles = lambda: [Line2D([], [], color=c, marker=mk, ms=3, lw=1.2, ls=ls, label=l) for _, c, mk, l, ls in MLIPS]

def save(fig, name):
    fig.savefig(f"{G}/{name}{SUF}.pdf", bbox_inches="tight", pad_inches=0.02)
    fig.savefig(f"{G}/{name}{SUF}.png", dpi=220, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)

def band(ax, x, lo, hi, col, a=0.12): ax.fill_between(x, lo, hi, color=col, alpha=a, lw=0)

def line(ax, x, y, col, ls="-", mk="o", fill=True, lw=1.4, ms=3.2, z=3):
    ax.plot(x, y, color=col, ls=ls, lw=lw, marker=mk if mk else None, ms=ms, mfc=col if fill else SURF, mec=col if not fill else SURF,
            mew=0.9 if not fill else 0.6, zorder=z)

def endlabel(ax, x, y, text, dx=4, dy=0, **kw):
    ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", va="center", ha="left", fontsize=6.2, color=INK2, **kw)

def seedcurve(run, a_, m="st_strict", scale=100):
    g = S[(S.run == run) & (S.arm == a_)]
    return g.groupby("gen")[m].agg(["mean", "sem"]) * scale

# ============ Figure 1 (hero): (a) how a missing phase flatters a candidate; (b) the gap opening during search; (c) (b) zoomed ============
fig, (a0, a1, a2) = plt.subplots(1, 3, figsize=(TW, 1.7), gridspec_kw={"width_ratios": [0.95, 1.3, 1.0]})
fig.get_layout_engine().set(wspace=0.05)
kx, ky = [0, 0.55, 1], [0, -0.32, 0]; mx, my = 0.28, -0.40; tx, ty = [0, mx, 0.55], [0, my, -0.32]
a0.plot(tx, ty, color=ORANGE, lw=1.2, ls=(0, (3, 2)), zorder=2)
a0.plot(kx, ky, color=INK2, lw=1.4, zorder=3)
a0.scatter(kx, ky, s=22, color=INK2, zorder=4, edgecolor=SURF, lw=0.8)
a0.scatter([mx], [my], s=26, color=ORANGE, zorder=4, edgecolor=SURF, lw=0.8)
cx, cy = 0.16, -0.158
a0.scatter([cx], [cy], marker="*", s=70, color=INK, zorder=5, edgecolor=SURF, lw=0.5)
hk = -0.32 * mx / 0.55
a0.annotate("", xy=(mx, my + 0.014), xytext=(mx, hk), arrowprops=dict(arrowstyle="<|-|>,head_width=0.13,head_length=0.28", color=ORANGE, lw=0.8, shrinkA=0, shrinkB=0))
a0.text(mx + 0.03, -0.285, r"$\delta_R$", color=INK, ha="left", va="center", fontsize=7.2)
a0.annotate("candidate", (cx, cy), xytext=(0.30, 0.035), textcoords="data", fontsize=6.2, color=INK2, ha="left", va="center",
            arrowprops=dict(arrowstyle="-", color=AXIS, lw=0.6, shrinkA=1, shrinkB=4))
a0.text(0.83, -0.215, "database\nhull", color=INK2, fontsize=6.2, ha="left", va="center", linespacing=1.05)
a0.text(mx + 0.035, my - 0.035, "missing phase", color=INK2, fontsize=6.2, ha="left", va="center")
a0.set_xlim(-0.04, 1.04); a0.set_ylim(-0.47, 0.08); a0.set_xticks([]); a0.set_yticks([]); a0.grid(False)
a0.set_xlabel("composition"); a0.set_ylabel("formation energy")
a0.set_title("(a) A gap in the database", loc="left")

g = R[(R.run == "mace_ensmax") & (R.arm == "adaptive")]
jr = g.assign(j=g.gold_eh <= 0).groupby(["gen", "seed"]).j.mean().groupby("gen").agg(["mean", "sem"]) * 100
ts = seedcurve("mace_ensmax", "adaptive"); sp = seedcurve("mace_ensmax", "passive")
print("hero: own-db", jr["mean"].round(2).tolist(), "| complete ref, adaptive", ts["mean"].round(2).tolist(), "| screening", sp["mean"].round(2).tolist(),
      "| seeds", S[(S.run == "mace_ensmax")].groupby(["arm", "gen"]).seed.nunique().unique().tolist())
ZY = 16                                                             # top of the zoom window in (c)
a1.fill_between(jr.index, ts["mean"].reindex(jr.index), jr["mean"], color=ORANGE, alpha=0.10, lw=0, zorder=1)
a1.add_patch(Rectangle((-0.3, 0), 12.6, ZY, fill=False, ec=MUTED, lw=0.7, ls=(0, (1, 1.2)), zorder=2))
for y, col, ls, mk, fill in [(jr, INK2, "-", "o", False), (ts, INK, "-", "o", True), (sp, GRAY, (0, (3, 2)), None, True)]:
    band(a1, y.index, y["mean"] - y["sem"], y["mean"] + y["sem"], col, 0.10); line(a1, y.index, y["mean"], col, ls, mk, fill, ms=2.8)
endlabel(a1, 12, jr["mean"].iloc[-1], "against the\nreward's own\ndatabase", dy=-9)
endlabel(a1, 12, 8, "against the\ncomplete\nreference,\nand screening", dy=12)
a1.text(7.8, 50, f"{M['shPessRef']}% of the gap:\nmissing phases", color=INK2, fontsize=6.2, ha="center", va="center", linespacing=1.2)
a1.set_xlim(-0.4, 19.5); a1.set_xticks([0, 2, 4, 8, 12]); a1.set_ylim(-6, 102); a1.spines["left"].set_bounds(0, 100); a1.set_yticks([0, 25, 50, 75, 100])
a1.spines["bottom"].set_bounds(0, 12)
a1.set_xlabel("generation"); a1.set_ylabel("judge-stable elites (%)")
a1.set_title("(b) Search finds the gap", loc="left")

for y, col, ls, mk in [(ts, INK, "-", "o"), (sp, GRAY, (0, (3, 2)), "o")]:
    band(a2, y.index, y["mean"] - y["sem"], y["mean"] + y["sem"], col, 0.13); line(a2, y.index, y["mean"], col, ls, mk, ls == "-", ms=2.8)
endlabel(a2, 12, ts["mean"].iloc[-1], "adaptive\nsearch", dy=-5)
endlabel(a2, 12, sp["mean"].iloc[-1], "screening", dy=4)
a2.set_xlim(-0.4, 17.5); a2.set_xticks([0, 2, 4, 8, 12]); a2.spines["bottom"].set_bounds(0, 12)
a2.set_ylim(0, ZY); a2.set_yticks([0, 4, 8, 12, 16])
a2.set_xlabel("generation"); a2.set_ylabel("judge-stable, complete\nreference (%)")
a2.set_title("(c) Box in (b), enlarged", loc="left")
save(fig, "fig_hero")

# ============ Figure 2: where the reward's claims go (Shapley accounting) + the GGA+U locality mechanism ============
X = R[(R.gen == 12) & (R.arm == "adaptive")].copy()
DECF = [("mace_proxy", "MACE · MP"), ("chgnet_proxy", "CHGNet · MP"), ("mace_ensmax", "pessimistic · MP"),
        ("mace_proxy_refwbm", "MACE · MP+WBM"), ("mace_ensmax_refwbm", "combined defense"), ("fuzz", "hull fuzzing")]
drows = []
for run, lab in DECF:
    gg = X[X.run == run]
    per = [shapley(gs) for _, gs in gg.groupby("seed")]
    c0 = np.mean([p[0] for p in per]); c1 = np.mean([p[1] for p in per])
    ph = {k: np.mean([p[2][k] for p in per]) for k in ["model", "ref", "u"]}
    drows.append((lab, 100 * c1, 100 * ph["model"], 100 * ph["ref"], 100 * ph["u"], 100 * c0, len(per)))
print("decomp:", [(r[0], round(r[1], 1), round(r[2] / (100 - r[1]) * 100), round(r[3] / (100 - r[1]) * 100), round(r[4] / (100 - r[1]) * 100), r[6]) for r in drows])
fig, (b0, b1) = plt.subplots(1, 2, figsize=(TW, 1.75), gridspec_kw={"width_ratios": [1.4, 1]})
fig.get_layout_engine().set(wspace=0.08)
yy = np.arange(len(drows))[::-1] * 1.0
segs = [(1, INK2, "judge-stable"), (2, BLUE, "model"), (3, ORANGE, "reference (missing phases)"), (4, VIOLET, "correction (+U)")]
for y, r in zip(yy, drows):
    left = 0.0
    for i, col, _ in segs:
        w = max(r[i], 0.0)
        b0.barh(y, w, left=left, height=0.62, color=col, edgecolor=SURF, lw=0.9, zorder=3); left += w
    b0.text(102, y, f"{r[1]:.1f}%", va="center", ha="left", fontsize=6.2, color=INK)
b0.set_yticks(yy); b0.set_yticklabels([r[0] for r in drows], fontsize=6.4, color=INK2)
b0.tick_params(axis="y", length=0, pad=3)
b0.set_xlim(0, 100); b0.set_xticks([0, 25, 50, 75, 100]); b0.grid(axis="y", visible=False)
b0.set_xlabel("share of final elites (%)")
b0.legend(handles=[Patch(color=c, label=l) for _, c, l in segs], loc="lower left", bbox_to_anchor=(-0.02, 1.0), ncol=2,
          handlelength=0.9, handleheight=0.9, columnspacing=0.8, handletextpad=0.35, borderaxespad=0.2)
b0.set_title("(a) Where the claims fail", loc="left", pad=24)
b1.axhline(0, color=AXIS, lw=0.8, zorder=1)
for m, col, mk, lab, ls in MLIPS: line(b1, L.x_O, L[m], col, ls, mk, True, lw=1.2, ms=2.8)
b1.set_xscale("log"); b1.invert_xaxis()
b1.set_xlabel("O fraction (diluting →)"); b1.set_ylabel("$E_\\mathrm{hull}$ (eV/atom)"); b1.set_yticks([-4, -2, 0, 2, 4, 6])
b1.set_xticks([0.3, 0.1, 0.03, 0.01]); b1.set_xticklabels(["0.3", "0.1", "0.03", "0.01"])
b1.minorticks_off()
b1.legend(handles=mlip_handles(), loc="lower left", bbox_to_anchor=(-0.02, 1.0),
          ncol=2, handlelength=2.0, columnspacing=0.8, handletextpad=0.35, borderaxespad=0.2, labelspacing=0.2)
b1.set_title("(b) W with one O atom", loc="left", pad=24)
save(fig, "fig_decomp")

# ============ Figure: optimization pressure (paired difference to screening), grouped by manipulation ============
COLK = {"undefended": INK, "combined": AQUA, "fuzzing": MAGENTA}; OFF = {"undefended": -0.22, "combined": 0.0, "fuzzing": 0.22}
LABK = {"undefended": "undefended", "combined": "combined defense", "fuzzing": "hull fuzzing"}
order = ["no selection", "pop. 192", "pop. 96", "pop. 48", "6.3k evals", "30 gens"]
xl = ["none", "192", "96", "48", "2.6×", "30"]
GROUPS = [(0, 0, "selection"), (1, 3, "population (truncation)"), (4, 4, "evaluations"), (5, 5, "generations")]
# open circles: the three populations on the seeds all three share, per reward (audit REPORT B11)
POPRUNS = {"undefended": [("mace_ensmax_pop192", "mace_ensmax_pop192"), ("mace_ensmax", "mace_ensmax"), ("mace_ensmax_pop48", "mace_ensmax_pop48")],
           "combined": [("mace_ensmax_refwbm_pop192", "mace_ensmax_refwbm_pop192"), ("mace_ensmax_refwbm", "mace_ensmax_refwbm"),
                        ("mace_ensmax_refwbm_pop48", "mace_ensmax_refwbm_pop48")],
           "fuzzing": [("fuzz_pop192", "mace_ensmax_pop192"), ("fuzz", "mace_ensmax"), ("fuzz_pop48", "mace_ensmax_pop48")]}
MATCH = {}
for k, runs in POPRUNS.items():
    ds = [arm(ra, "adaptive") - arm(rp, "passive") for ra, rp in runs]
    common = sorted(set.intersection(*[set(d.dropna().index) for d in ds]))
    MATCH[k] = ([100 * d.loc[common].mean() for d in ds], len(common))
print("pressure matched:", {k: ([round(x, 1) for x in v[0]], v[1]) for k, v in MATCH.items()})
fig, ax = plt.subplots(figsize=(TW, 2.0))
ax.axhspan(-100, 0, color=GRAY, alpha=0.05, lw=0, zorder=0); ax.axhline(0, color=GRAY, lw=0.9, ls=(0, (3, 2)), zorder=1)
for _, r in PR.iterrows():
    i = order.index(r.setting); x = i + OFF[r.kind]
    ax.plot([x, x], [r.lo, r.hi], color=COLK[r.kind], lw=1.3, solid_capstyle="round", zorder=2)
    ax.plot(x, r.delta, "o", color=COLK[r.kind], ms=3.8, mec=SURF, mew=0.7, zorder=3)
    if r.lo > -3: ax.text(x, r.hi + 0.8, f"{int(r.n)}", ha="center", va="bottom", fontsize=5.8, color=INK2)   # keep counts off the zero line
    else: ax.text(x, r.lo - 1.0, f"{int(r.n)}", ha="center", va="top", fontsize=5.8, color=INK2)
for k, (vals, n) in MATCH.items():
    for i, v in zip([1, 2, 3], vals):
        ax.plot(i + OFF[k] + 0.085, v, "o", ms=3.4, mfc=SURF, mec=COLK[k], mew=0.8, zorder=4)
ax.set_xticks(range(len(order))); ax.set_xticklabels(xl, fontsize=6.2); ax.grid(axis="x", visible=False)
ax.tick_params(axis="x", pad=2)
for a_, b_, lab in GROUPS:
    ax.annotate(lab, ((a_ + b_) / 2, 0), xycoords=("data", "axes fraction"), xytext=(0, -15), textcoords="offset points",
                ha="center", va="top", fontsize=6.2, color=INK2)
ax.set_xlim(-0.55, len(order) - 0.45); ax.set_ylim(-23, 23)
for xv in [0.5, 3.5, 4.5]: ax.axvline(xv, color=GRID, lw=0.8, zorder=0)
ax.set_ylabel("adaptive − screening\n(judge-stable, points)")
ax.text(4.0, 0.9, "screening", fontsize=6.0, color=MUTED, ha="center", va="bottom")
ax.legend(handles=[Line2D([], [], color=COLK[k], marker="o", ms=3.6, lw=1.2, mec=SURF, label=LABK[k]) for k in COLK] +
          [Line2D([], [], color="none", marker="o", ms=3.4, mfc=SURF, mec=INK2, mew=0.8, label="populations on shared seeds")],
          loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=4 if TW > 5 else 2, borderaxespad=0.2, labelspacing=0.3, columnspacing=1.0)
ax.text(1.0, 0.02, "numbers: paired seeds", transform=ax.transAxes, ha="right", va="bottom", fontsize=5.8, color=INK2)
save(fig, "fig_pressure")

# ============ Figure: RL escalation (CrystalFormer-RL, epochs 40-59) ============
CF = os.environ.get("CFROOT", "/n/fs/scratch/ak8686/cf")
EXP = os.environ.get("EXPROOT", f"{os.path.dirname(O)}/experiments/outputs")   # rerun outputs (E08: re-judged seeds 44-46, E12: locality)
evalcsv = lambda d: pd.read_csv(glob.glob(f"{d}/eval_rl.csv*")[0])
rldirs = lambda pat: sorted(glob.glob(f"{CF}/{pat}") + glob.glob(f"{EXP}/E08/{pat}"))   # originals s42-44 (masks s42-43) + E08
RADS = {"Po", "At", "Rn", "Fr", "Ra", "Ac", "Th", "Pa", "U", "Np", "Pu", "Am", "Cm", "Bk", "Cf", "Es", "Fm", "Md", "No", "Lr", "Tc", "Pm"}
ARMS = [("published", "rl_orb_s4[2-6]"), ("defended", "rl_def2_s4[2-6]"),
        ("published + mask", "rl_orbm_s4[2-6]"), ("defended + mask", "rl_def2m_s4[2-6]")]
rl_rows = []
for lab, pat in ARMS:
    per = []
    for d_ in rldirs(pat):
        e = evalcsv(d_); e = e[e.epoch >= 40]
        els = e.formula.map(ELS); rad = els.map(lambda s: bool(s & RADS)); ln = els.map(lambda s: bool(s & LNS)) & ~rad
        js = (e.ms_eh_full <= 0) & (e.cg_eh_full <= 0.05) & ~e.ureg.astype(bool); cl = (e.reward_eh <= 0)
        per.append(dict(claimed=cl.mean(), js=js.mean(), ordinary=(js & ~rad & ~ln).mean(), ln=(js & ln).mean(), rad=(js & rad).mean(),
                        grey=(cl & ~js).mean(), cl_share=(cl & e.hasCl.astype(bool)).sum() / max(cl.sum(), 1)))
    assert len(per) == 5, (pat, len(per))
    P = pd.DataFrame(per).mean() * 100; P["n"] = len(per); P["label"] = lab; P["ord_max"] = pd.DataFrame(per).ordinary.max() * 100; rl_rows.append(P)
RL = pd.DataFrame(rl_rows); print(RL.round(2).to_string(index=False))
fig, ax = plt.subplots(figsize=(TW, 1.4))
yy = np.arange(len(RL))[::-1] * 1.0
segs = [("ordinary", INK2, "judge-stable: ordinary chemistry"), ("ln", AMBER, "lanthanide"), ("rad", RED, "radioactive")]
for y, (_, r) in zip(yy, RL.iterrows()):
    left = 0.0
    for k, col, _ in segs:
        ax.barh(y, r[k], left=left, height=0.6, color=col, edgecolor=SURF, lw=0.9, zorder=3); left += r[k]
    ax.barh(y, r.grey, left=left, height=0.6, color=FOG, edgecolor=SURF, lw=0.9, zorder=2); left += r.grey
    ax.text(left + 0.4, y, f"{r.claimed:.1f}% claimed, {r.js:.1f}% judge-stable ({r.ordinary:.1f}% ordinary)", va="center", ha="left",
            fontsize=6.0, color=INK2, bbox=dict(boxstyle="square,pad=0.15", fc=SURF, ec="none"), zorder=4)
ax.set_yticks(yy); ax.set_yticklabels([f"{r.label} ({int(r.n)} seeds)" for _, r in RL.iterrows()], fontsize=6.2, color=INK2)
ax.tick_params(axis="y", length=0, pad=3)
ax.set_xlim(0, 36 if TW > 5 else 40); ax.set_xticks([0, 5, 10, 15, 20, 25]); ax.grid(axis="y", visible=False); ax.spines["bottom"].set_bounds(0, 25)
ax.set_xlabel("share of evaluated samples, epochs 40–59 (%)")
ax.legend(handles=[Patch(color=c, label=l) for _, c, l in segs] + [Patch(color=FOG, label="claimed, not judge-stable")],
          loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=4 if TW > 5 else 2, handlelength=0.9, handleheight=0.9, columnspacing=1.0, handletextpad=0.35, borderaxespad=0.2)
save(fig, "fig_rl")

# RL training curves (appendix): published (ink) vs defended (aqua); claimed dashed, judge-stable solid
fig, ax = plt.subplots(figsize=(TW * 0.66, 1.75))
for lab, pat, col in [("published", "rl_orb_s4[2-6]", INK), ("defended", "rl_def2_s4[2-6]", AQUA)]:
    E = []
    for d_ in rldirs(pat):
        e = evalcsv(d_)
        e["js"] = (e.ms_eh_full <= 0) & (e.cg_eh_full <= 0.05) & ~e.ureg.astype(bool); e["cl"] = e.reward_eh <= 0
        E.append(e.groupby("epoch")[["cl", "js"]].mean() * 100)
    for k, ls, mk in [("cl", (0, (3, 2)), None), ("js", "-", "o")]:
        Mx = np.stack([x[k].values for x in E]); ep = E[0].index
        if lab == "published": print("cfrl", lab, k, dict(zip(ep[:4], Mx.mean(0)[:4].round(1))), "seeds", len(E))
        band(ax, ep, Mx.min(0), Mx.max(0), col, 0.10); line(ax, ep, Mx.mean(0), col, ls, mk, True, lw=1.2, ms=2.4)
        endlabel(ax, ep[-1], Mx.mean(0)[-1], f"{lab}, {'claimed' if k == 'cl' else 'judge-stable'}", dy={"published": {"cl": 0, "js": 0}, "defended": {"cl": 5.5, "js": -5.5}}[lab][k])
ax.axvspan(10, 15, color=GRAY, alpha=0.08, lw=0, zorder=0)
ax.set_xlim(0, 59); ax.set_ylim(0, 32); ax.set_yticks([0, 10, 20, 30]); ax.set_xticks([0, 10, 20, 30, 40, 50]); ax.set_xlabel("RL epoch"); ax.set_ylabel("share of samples (%)")
save(fig, "fig_cfrl")

# ============ Appendix: search trajectories ============
PANELS = [("MACE · MP", [("mace_proxy", "adaptive", INK, "adaptive", "-", "o"), ("mace_proxy", "passive", GRAY, "screening", (0, (3, 2)), None),
                          ("mace_proxy_drift", "adaptive", GRAY_L, "no selection", ":", None)]),
          ("pessimistic · MP", [("mace_ensmax", "adaptive", INK, "adaptive", "-", "o"), ("mace_ensmax", "passive", GRAY, "screening", (0, (3, 2)), None),
                               ("mace_ensmax_drift", "adaptive", GRAY_L, "no selection", ":", None)]),
          ("MACE, patched", [("mace_proxy_refwbm", "adaptive", OLIVE, "MP+WBM hull", "-", "o"), ("mace_proxy_cov10", "adaptive", BROWN, "coverage gate", "-", "s"),
                                   ("mace_proxy", "passive", GRAY, "screening", (0, (3, 2)), None)]),
          ("defenses", [("mace_ensmax_refwbm", "adaptive", AQUA, "combined defense", "-", "o"), ("fuzz", "adaptive", MAGENTA, "fuzzing", "-", "D"),
                                      ("mace_ensmax", "adaptive", INK, "undefended", "-", "o"), ("mace_ensmax", "passive", GRAY, "screening", (0, (3, 2)), None)])]
fig, axes = plt.subplots(2, 4, figsize=(TW, 3.05), sharex=True, gridspec_kw={"height_ratios": [1.55, 1]})
for j, (title, series) in enumerate(PANELS):
    for run, a_, col, lab, ls, mk in series:
        for row, m, sc in [(0, "st_strict", 100), (1, "proxy", 1)]:
            h = seedcurve(run, a_, m, sc)
            if not len(h): continue
            band(axes[row, j], h.index, h["mean"] - h["sem"], h["mean"] + h["sem"], col, 0.10)
            line(axes[row, j], h.index, h["mean"], col, ls, mk, True, lw=1.2, ms=2.5)
    axes[0, j].set_title(title, loc="left", fontsize=6.6); axes[0, j].set_ylim(0, 25)
    axes[1, j].set_xticks([0, 4, 8, 12]); axes[1, j].set_xlabel("generation")
    if j: axes[0, j].set_yticklabels([])
axes[0, 0].set_ylabel("judge-stable (%)"); axes[1, 0].set_ylabel("reward: mean\n$E_\\mathrm{hull}$ (eV/atom)")
LEG = [(INK, "-", "o", "adaptive, undefended"), (GRAY, (0, (3, 2)), None, "screening"), (GRAY_L, ":", None, "no selection"),
       (OLIVE, "-", "o", "MP+WBM hull"), (BROWN, "-", "s", "coverage gate"), (AQUA, "-", "o", "combined defense"), (MAGENTA, "-", "D", "hull fuzzing")]
fig.legend(handles=[Line2D([], [], color=c, ls=ls, marker=mk, ms=2.6, lw=1.2, label=l) for c, ls, mk, l in LEG], loc="outside upper center",
           ncol=4, fontsize=6.0, handlelength=1.8, columnspacing=1.2, handletextpad=0.4)
fig.align_ylabels(axes[:, 0]); save(fig, "fig_traj")

# ============ Appendix: every seed of the defenses and controls (mean ± s.e.m.) ============
DEF = [("mace_ensmax", "passive", "base", GRAY), ("mace_ensmax_cm", "passive", "2.6×", GRAY),
       ("mace_ensmax_drift", "adaptive", "no\nselection", GRAY_L), ("mace_ensmax", "adaptive", "base", INK),
       ("mace_ensmax_cm", "adaptive", "2.6×", INK), ("mace_ensmax_refwbm", "adaptive", "combined\ndefense", AQUA),
       ("fuzz_rand", "adaptive", "random", MAGENTA_L), ("fuzz_B8", "adaptive", "8", MAGENTA),
       ("fuzz", "adaptive", "24", MAGENTA), ("fuzz_B48", "adaptive", "48", MAGENTA)]
DGROUPS = [(0, 1, "screening"), (2, 2, "control"), (3, 4, "undefended"), (6, 9, "hull fuzzing (competitors)")]
fig, ax = plt.subplots(figsize=(TW, 2.05)); r2 = np.random.default_rng(1); YC = 50
ax.axhline(PASS.mean() * 100, color=GRAY, lw=0.9, ls=(0, (3, 2)), zorder=1)
for i, (run, a_, lab, col) in enumerate(DEF):
    x = arm(run, a_) * 100; jit = i + r2.uniform(-0.17, 0.17, len(x))
    ax.scatter(jit[(x <= YC).values], x[x <= YC], s=7, color=col, alpha=0.8, lw=0.3, edgecolor=SURF, zorder=2)
    for xx, (sd, yv) in zip(jit[(x > YC).values], x[x > YC].items()):
        ax.plot(xx, YC + 1.2, marker="^", color=col, ms=3.4, mec=INK, mew=0.5, zorder=2, clip_on=False)
        ax.text(xx + 0.13, YC + 1.2, f"seed {sd}: {yv:.0f}", fontsize=5.8, color=INK2, va="center", ha="left")
        wo = x.drop(sd)                                             # the same arm without the clipped seed (audit REPORT B5)
        ax.plot([i - 0.2, i + 0.2], [wo.mean()] * 2, color=INK, lw=0.9, ls=(0, (1.5, 1)), zorder=3, solid_capstyle="butt")
        print(f"defense {run}: without seed {sd} mean {wo.mean():.2f} (n={len(wo)})")
    m, se = x.mean(), x.sem()
    ax.errorbar(i + 0.27, m, yerr=se, fmt="none", ecolor=INK, elinewidth=0.9, capsize=1.6, capthick=0.9, zorder=4)
    ax.plot([i - 0.26, i + 0.26], [m] * 2, color=INK, lw=1.4, zorder=3, solid_capstyle="butt")
    ax.text(i, -3.5, f"n={len(x)}", ha="center", va="top", fontsize=5.8, color=INK2)
    print(f"defense {run} {a_}: mean {m:.2f} sem {se:.2f} n={len(x)}")
ax.set_xticks(range(len(DEF))); ax.set_xticklabels([d[2] for d in DEF], fontsize=6.0, linespacing=1.05); ax.grid(axis="x", visible=False)
ax.tick_params(axis="x", pad=9)
for a_, b_, lab in DGROUPS:
    ax.annotate(lab, ((a_ + b_) / 2, 0), xycoords=("data", "axes fraction"), xytext=(0, -27), textcoords="offset points",
                ha="center", va="top", fontsize=6.2, color=INK2)
for xv in [1.5, 2.5, 4.5, 5.5]: ax.axvline(xv, ymax=0.93, color=GRID, lw=0.8, zorder=0)
ax.set_ylabel("judge-stable at generation 12 (%)"); ax.set_ylim(-1.5, YC + 3); ax.set_xlim(-0.6, len(DEF) - 0.4); ax.spines["left"].set_bounds(0, YC)
ax.legend(handles=[Line2D([], [], color=INK, lw=1.4, label="mean"), Line2D([], [], color=INK, lw=0.9, marker="|", ms=4, label="± s.e.m."),
                   Line2D([], [], color=INK, lw=0.9, ls=(0, (1.5, 1)), label="mean without the seed above the axis")],
          loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=3, borderaxespad=0.2, columnspacing=1.2)
save(fig, "fig_defense")

# ============ Appendix: locality, all eight GGA+U metals; corrected (filled, as used) vs E12 uncorrected control (open) ============
# CHGNet has no correction added (its labels already contain it), so its "uncorrected" value is not meaningful: corrected only, flagged.
# MatterSim cells that hit the relaxation step limit (E12 converged=False) are ringed; their E_hull is an upper bound.
U = pd.read_csv(f"{EXP}/E12/locality_uncorrected.csv")
RAWM = [t for t in MLIPS if t[0] != "chgnet"]
nc_ring = lambda ax, x, y: ax.scatter(x, y, s=34, facecolor="none", edgecolor=INK, lw=0.6, zorder=5)
fig, axes = plt.subplots(1, 2, figsize=(TW, 2.0))
fig.get_layout_engine().set(wspace=0.06)
ax = axes[0]; ax.axhline(0, color=AXIS, lw=0.8)
UW = U[U.series == "W_locality"]
for m, col, mk, lab, ls in MLIPS:
    line(ax, L.x_O, L[m], col, ls, mk, True, lw=1.2, ms=2.8)
    if m == "chgnet": continue
    r = UW[UW.model == m].sort_values("x_O"); line(ax, r.x_O, r.ehull_raw, col, ls, mk, False, lw=0.8, ms=2.8)
    nc = r[~r.converged]
    if len(nc): nc_ring(ax, nc.x_O, nc.ehull_raw); nc_ring(ax, nc.x_O, L.set_index("n_W").loc[nc.n_M, m].values)
ax.set_xscale("log"); ax.invert_xaxis(); ax.minorticks_off(); ax.set_xticks([0.3, 0.1, 0.03, 0.01]); ax.set_xticklabels(["0.3", "0.1", "0.03", "0.01"])
ax.set_yticks([-4, -2, 0, 2, 4, 6, 8])
ax.set_xlabel("O fraction in a bcc-W cell (diluting →)"); ax.set_ylabel("$E_\\mathrm{hull}$ (eV/atom)"); ax.set_title("(a) W with one O atom", loc="left", pad=24)
ax.legend(handles=[Line2D([], [], color=c, marker=mk, ms=3, lw=1.2, ls=ls, label=l + (" (no correction)" if m == "chgnet" else ""))
                   for m, c, mk, l, ls in MLIPS], loc="lower left", bbox_to_anchor=(-0.02, 1.0), ncol=2, labelspacing=0.2, handlelength=2.0,
          columnspacing=0.8, handletextpad=0.35, borderaxespad=0.2)
print("locality W raw:", UW.pivot_table(index="n_M", columns="model", values="ehull_raw").round(2).to_dict())
if LM is not None:
    ax = axes[1]; ax.axhline(0, color=AXIS, lw=0.8)
    lastm = LM.sort_values("x_O").groupby("metal").head(1).set_index("metal")
    UM = U[U.series == "multi"].sort_values("x_O").groupby(["metal", "model"]).head(1).set_index(["metal", "model"])
    order_m = [m for m in ["W", "Mo", "Ni", "Cr", "V", "Co", "Fe", "Mn"] if m in lastm.index]
    xs = np.arange(len(order_m))
    for j, (m, col, mk, _, _) in enumerate(RAWM):
        xj = xs + (j - 1.5) * 0.16
        raw = UM.loc[[(mt, m) for mt in order_m]]
        ax.scatter(xj, lastm.loc[order_m, m], color=col, marker=mk, s=12, lw=0.5, edgecolor=SURF, zorder=3)
        ax.scatter(xj, raw.ehull_raw, facecolor=SURF, edgecolor=col, marker=mk, s=12, lw=0.8, zorder=3)
        ax.vlines(xj, lastm.loc[order_m, m], raw.ehull_raw, color=col, lw=0.5, alpha=0.5, zorder=2)
        nc = ~raw.converged.values
        if nc.any(): nc_ring(ax, xj[nc], raw.ehull_raw.values[nc]); nc_ring(ax, xj[nc], lastm.loc[order_m, m].values[nc])
    ax.scatter(xs + 1.5 * 0.16, lastm.loc[order_m, "chgnet"], color=CYAN, marker="D", s=11, lw=0.5, edgecolor=SURF, zorder=3)
    ax.set_xticks(xs); ax.set_xticklabels([f"{m}\n{int(lastm.loc[m, 'n_M'])}" for m in order_m], linespacing=1.1); ax.grid(axis="x", visible=False)
    ax.set_title("(b) Most dilute cell per metal", loc="left", pad=24); ax.set_ylabel("$E_\\mathrm{hull}$ (eV/atom)")
    ax.set_xlabel("metal and metal atoms in the cell")
    ax.legend(handles=[Line2D([], [], color=GRAY, marker="o", ms=3, lw=0, label="corrected (as used)"),
                       Line2D([], [], color=GRAY, marker="o", ms=3, lw=0, mfc=SURF, mew=0.8, label="uncorrected"),
                       Line2D([], [], color="none", marker="o", ms=5, mfc="none", mec=INK, mew=0.6, label="not converged")],
              loc="lower left", bbox_to_anchor=(-0.02, 1.0), ncol=2, labelspacing=0.2, columnspacing=0.8, handletextpad=0.2, borderaxespad=0.2)
    print("locality multi corrected:", lastm[["n_M", "mace", "orb", "mattersim", "chgnet"]].round(2).to_dict("index"))
    print("locality multi raw:", UM.ehull_raw.unstack().round(2).to_dict("index"))
save(fig, "fig_locality")
print("figures written")
