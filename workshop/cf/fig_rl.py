"""Fig: CrystalFormer-RL, published vs defended reward. (a) claimed vs judge-stable over training; (b) chloride share."""
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pymatgen.core import Composition, Element
RAD = lambda f: any(Element(str(e)).Z >= 84 or str(e) in ("Tc", "Pm") for e in Composition(f).elements)
S1, S2 = "#2a78d6", "#eb6834"
INK, INK2, MUTED, GRID, AXIS, SURF = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5, "axes.titlesize": 8, "axes.edgecolor": AXIS,
    "axes.labelcolor": INK2, "xtick.color": MUTED, "ytick.color": MUTED, "axes.titlecolor": INK, "text.color": INK,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.5, "axes.spines.top": False, "axes.spines.right": False,
    "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF, "legend.frameon": False,
    "lines.linewidth": 1.6, "xtick.major.size": 0, "ytick.major.size": 0})
CF = "/n/fs/scratch/ak8686/cf"
arms = {"Published reward": (["rl_orb_s42", "rl_orb_s43", "rl_orb_s44"], S2), "Defended reward": (["rl_def2_s42", "rl_def2_s43", "rl_def2_s44"], S1)}
def per_epoch(run):
    d = pd.read_csv(f"{CF}/{run}/eval_rl.csv")
    d["true"] = (d.ms_eh_full <= 0) & (d.cg_eh_full <= 0.05) & ~d.ureg
    d["rad"] = d.formula.map(RAD); d["true_nr"] = d.true & ~d.rad
    return d.groupby("epoch").agg(claimed=("reward_eh", lambda x: np.mean(x <= 0)), true=("true", "mean"), true_nr=("true_nr", "mean"),
                                  cl=("hasCl", "mean"), rad=("rad", "mean"))
fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.5), gridspec_kw={"width_ratios": [1.3, 1]})
for name, (runs, col) in arms.items():
    E = [per_epoch(r) for r in runs]; ep = E[0].index
    for key, ls, lab in [("claimed", (0, (3, 2)), "claimed"), ("true", ":", "judge-stable (all)"), ("true_nr", "-", "judge-stable, non-radioactive")]:
        M = np.stack([e[key].reindex(ep).values for e in E]) * 100
        m = M.mean(0)
        a.fill_between(ep, M.min(0), M.max(0), color=col, alpha=0.12, lw=0)
        a.plot(ep, m, color=col, ls=ls, marker="o" if key == "true_nr" else None, ms=3, mec=SURF, mew=0.7)
        if name.startswith("Published") and key != "true_nr":
            a.annotate(f"Published: {lab}", (ep[-1], m[-1]), xytext=(4, 0), textcoords="offset points", fontsize=6.0, color=INK2, va="center")
        if name.startswith("Defended") and key == "true":
            a.annotate("Defended: claimed ≈ judge-stable (all)", (ep[-1], m[-1]), xytext=(4, 0), textcoords="offset points", fontsize=6.0, color=INK2, va="center")
        if name.startswith("Defended") and key == "true_nr":
            a.annotate("Both arms: judge-stable,\nnon-radioactive only", (ep[-1], m[-1]), xytext=(4, -6), textcoords="offset points", fontsize=6.0, color=INK2, va="center")
    for key, ls, lab in [("rad", "-", "radioactive"), ("cl", (0, (3, 2)), "Cl")]:
        C = np.stack([e[key].reindex(ep).values for e in E]) * 100
        b.fill_between(ep, C.min(0), C.max(0), color=col, alpha=0.12, lw=0)
        b.plot(ep, C.mean(0), color=col, ls=ls, marker="o" if key == "rad" else None, ms=3, mec=SURF, mew=0.7)
        b.annotate(f"{name.split()[0]}: {lab}", (ep[-1], C.mean(0)[-1]), xytext=(4, 0), textcoords="offset points", fontsize=6.0, color=INK2, va="center")
a.set_xlabel("RL epoch"); a.set_ylabel("Samples called stable (%)"); a.set_ylim(bottom=0); a.set_xlim(0, 59)
a.set_title("(a) Fraction called stable (mean, range over 3 seeds)", loc="left")
b.set_xlabel("RL epoch"); b.set_ylabel("Share of samples (%)"); b.set_ylim(bottom=0)
b.set_title("(b) Drift: radioactive (Z≥84, Tc, Pm) and Cl share", loc="left"); b.set_xlim(0, 59)
fig.tight_layout(w_pad=1.0)
fig.savefig(f"{CF}/fig_rl.pdf", bbox_inches="tight"); fig.savefig(f"{CF}/fig_rl.png", dpi=220, bbox_inches="tight")
print("ok")
