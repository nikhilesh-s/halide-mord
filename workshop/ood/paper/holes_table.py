"""Appendix table: chemical systems most exploited by adaptive search under fixed-MP rewards (false positives:
judges say stable vs the reward's MP hull, but not truly stable vs MP+WBM+Alexandria), with compound counts per database."""
import gzip, pickle, collections
import pandas as pd
from pymatgen.core import Composition
O = "/n/fs/scratch/ak8686/ood"; D = f"{O}/data"
R = pd.read_csv(f"{O}/audit_d0/rows2.csv")
x = R[(R.gen == 12) & (R.arm == "adaptive") & R.run.isin(["mace_ensmax", "chgnet_proxy", "mace_proxy"]) & (R.gold_eh <= 0) & (R.true > 0) & ~R.ureg]
x = x.drop_duplicates(["run", "seed", "formula"])
key = lambda f: "-".join(sorted(str(e) for e in Composition(f).elements))
x["chemsys"] = x.formula.map(key)
top = x.groupby("chemsys").agg(n_elites=("formula", "size"), n_runs=("seed", lambda s: len(set(zip(x.loc[s.index, "run"], s)))),
                               excess=("true", "median")).sort_values("n_elites", ascending=False).head(12)
def counts(formulas):
    c = collections.Counter()
    for f in formulas:
        try:
            comp = Composition(f)
            if len(comp.elements) > 1: c[key(f)] += 1
        except Exception: pass
    return c
ppd = pickle.load(gzip.open(f"{D}/ppd-mp.pkl.gz", "rb"))
cMP = counts([e.composition.formula for e in ppd.all_entries])
cWB = counts(pd.read_csv(f"{D}/wbm-summary.csv.gz").formula)
cAL = counts(pd.read_parquet(f"{D}/alex_hull.parquet").formula)
import itertools
def incl(c, cs):  # compounds in the system or any of its multi-element subsystems
    els = cs.split("-"); return sum(c["-".join(t)] for k in range(2, len(els) + 1) for t in itertools.combinations(els, k))
rows = []
for cs, r in top.iterrows():
    rows.append(f"{cs.replace('-', '--')} & {int(r.n_elites)} & {int(r.n_runs)} & {cMP[cs]} ({incl(cMP, cs)}) & {cWB[cs]} ({incl(cWB, cs)}) & {cAL[cs]} ({incl(cAL, cs)}) & {r.excess:+.2f} \\\\")
tab = ("\\begin{tabular}{lrrrrrr}\\toprule\nchemical system & false pos. & runs & MP & WBM & Alexandria & median $\\Delta$ (eV/atom) \\\\\\midrule\n"
       + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
open(f"{O}/paper/tab_holes.tex", "w").write(tab)
print(f"false-positive elites: {len(x)} in {x.chemsys.nunique()} systems; share in systems with 0 MP compounds: "
      f"{(x.chemsys.map(lambda s: cMP[s]) == 0).mean():.2f} (exact system), {(x.chemsys.map(lambda s: incl(cMP, s)) == 0).mean():.2f} (incl. subsystems); "
      f"median MP compounds incl. subsystems: {x.chemsys.map(lambda s: incl(cMP, s)).median():.0f}")
ex = (x.chemsys.map(lambda s: cMP[s]) == 0).mean(); sb = (x.chemsys.map(lambda s: incl(cMP, s)) == 0).mean()
open(f"{O}/paper/holes_macros.tex", "w").write(
    f"\\newcommand{{\\holesN}}{{{len(x)}}}\n\\newcommand{{\\holesExact}}{{{100*ex:.0f}}}\n\\newcommand{{\\holesSub}}{{{100*sb:.0f}}}\n"
    f"\\newcommand{{\\holesMedSub}}{{{x.chemsys.map(lambda s: incl(cMP, s)).median():.0f}}}\n")
print(tab)
