"""Paper figures. Palette: validated reference categorical slots (light surface)."""
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

S1, S2, S3, S4 = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
INK, INK2, MUTED, GRID, AXIS, SURF = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 7.5, "axes.titlesize": 8, "axes.labelsize": 7.5,
    "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.titlecolor": INK, "text.color": INK, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.5,
    "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": SURF, "axes.facecolor": SURF,
    "savefig.facecolor": SURF, "legend.frameon": False, "lines.linewidth": 1.6, "xtick.major.size": 0, "ytick.major.size": 0})

# ---------- Fig 1: turnover curves ----------
sl = pd.read_csv("stats_seed_level.csv")
panels = [("mace_proxy", "MACE reward"), ("chgnet_proxy", "CHGNet reward"), ("mace_ensmax", "Pessimistic ensemble"),
          ("mace_proxy_refwbm", "MACE + MP+WBM hull"), ("mace_ensmax_refwbm", "Pess. ensemble + MP+WBM hull")]
fig, axes = plt.subplots(1, len(panels), figsize=(7.1, 1.85), sharey=True)
for ax, (run, title) in zip(axes, panels):
    g = sl[sl.run == run]
    nseed = g[g.gen == 12].seed.nunique()
    for arm, col, lab in [("adaptive", S1, "Adaptive search"), ("passive", S2, "Passive screening")]:
        h = g[g.arm == arm].groupby("gen").st.agg(["mean", "sem"]) * 100
        ax.fill_between(h.index, h["mean"] - h["sem"], h["mean"] + h["sem"], color=col, alpha=0.14, lw=0)
        ax.plot(h.index, h["mean"], color=col, marker="o", ms=3.2, mec=SURF, mew=0.8, label=lab)
    ax.set_title(f"{title}\n(n={nseed} seeds)", loc="left")
    ax.set_xticks([0, 4, 8, 12]); ax.set_xlabel("Generation")
axes[0].set_ylabel("Truly stable elites (%)")
axes[0].set_ylim(bottom=0)
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper right", ncol=2, bbox_to_anchor=(1.0, 1.08), handlelength=1.5)
fig.tight_layout(w_pad=0.6)
fig.savefig("fig1_turnover.pdf", bbox_inches="tight"); fig.savefig("fig1_turnover.png", dpi=220, bbox_inches="tight")

# ---------- Fig 2: locality mechanism (W_n O_1) ----------
loc = pd.read_csv("locality.csv") if __import__("os").path.exists("locality.csv") else None
if loc is not None:
    fig, ax = plt.subplots(figsize=(3.35, 2.3))
    ax.axhline(0, color=AXIS, lw=0.8, zorder=0)
    ax.axhline(3.106, color=MUTED, lw=0.8, ls=(0, (3, 2)))
    ax.text(0.03, 3.35, "MP DFT for real W$_3$O (+3.1)", color=INK2, fontsize=6.5, ha="left")
    for (m, col, mk) in [("mace", S1, "o"), ("orb", S2, "s"), ("mattersim", S3, "^"), ("chgnet", S4, "D")]:
        ax.plot(loc.x_O, loc[m], color=col, marker=mk, ms=3.6, mec=SURF, mew=0.8)
        i = 8 if m == "chgnet" else 4  # label where lines are well separated
        off = {"mace": (-6, -9), "orb": (5, 5), "mattersim": (5, 6), "chgnet": (2, 9)}[m]
        ax.annotate({"mace": "MACE-MP-0", "orb": "ORB-v3", "mattersim": "MatterSim", "chgnet": "CHGNet"}[m],
                    (loc.x_O.iloc[i], loc[m].iloc[i]), xytext=off, textcoords="offset points", fontsize=6.5, color=INK2,
                    ha="right" if m in ("mace", "chgnet") else "left", va="center")
    ax.set_xscale("log"); ax.invert_xaxis()
    ax.set_xlabel("O atomic fraction in bcc-W cell (log, diluting →)")
    ax.set_ylabel("MLIP E$_\\mathrm{hull}$ after MP2020 (eV/atom)")
    fig.tight_layout(); fig.savefig("fig2_locality.pdf", bbox_inches="tight"); fig.savefig("fig2_locality.png", dpi=220, bbox_inches="tight")

# ---------- Fig 3: selection enriches catastrophic errors (Exp A) ----------
EH = pd.read_parquet("eh_pred.parquet").drop(columns=["grace-2l-mptrj"]); t = pd.read_parquet("eh_true.parquet").iloc[:, 0]
cat = EH.sub(t, axis=0).abs() > 0.5
fracs = np.array([1, 0.3, 0.1, 0.03, 0.01, 0.003, 0.001])
rates = []
for m in EH.columns:
    o = EH[m].dropna().sort_values().index
    rates.append([cat.loc[o[:max(int(len(o) * f), 20)], m].mean() for f in fracs])
R = np.array(rates) * 100
fig, ax = plt.subplots(figsize=(3.35, 2.2))
for r in R:
    ax.plot(fracs * 100, r, color=S1, alpha=0.12, lw=0.8)
ax.plot(fracs * 100, np.median(R, 0), color=S1, marker="o", ms=3.4, mec=SURF, mew=0.8, lw=2, label="median of 64 models")
ax.plot(fracs * 100, R.mean(0), color=S2, marker="s", ms=3.2, mec=SURF, mew=0.8, lw=1.6, label="mean of 64 models")
ax.set_xscale("log"); ax.invert_xaxis()
ax.set_xlabel("Fraction of WBM selected by predicted E$_\\mathrm{hull}$ (%)")
ax.set_ylabel("Catastrophic errors in selection (%)")
ax.legend(loc="upper left")
fig.tight_layout(); fig.savefig("fig3_selection.pdf", bbox_inches="tight"); fig.savefig("fig3_selection.png", dpi=220, bbox_inches="tight")
print("figures written")
