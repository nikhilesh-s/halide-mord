"""Robustness for E2: (1) elemental reference offsets MP vs Alexandria; (2) hole depth recomputed on
formation-energy scale (each database referenced to its own elemental ground states), which removes any
per-element pseudopotential/correction offset between the two databases."""
import gzip, pickle, itertools, collections
import numpy as np, pandas as pd
from pymatgen.core import Composition
from pymatgen.analysis.phase_diagram import PhaseDiagram, PDEntry
D = "/n/fs/scratch/ak8686/ood/data"
ppd = pickle.load(gzip.open(f"{D}/ppd-mp.pkl.gz", "rb"))
MP = [PDEntry(e.composition, e.energy) for e in ppd.all_entries]
al = pd.read_parquet(f"{D}/alex_hull.parquet")
AL = [PDEntry(Composition(f), e) for f, e in zip(al.formula, al.energy_corrected)]
def elref(es):
    mu = {}
    for e in es:
        if len(e.composition.elements) == 1:
            x = str(e.composition.elements[0]); mu[x] = min(mu.get(x, 9e9), e.energy_per_atom)
    return mu
MU_MP, MU_AL = elref(MP), elref(AL)
print("element  mu_MP   mu_Alex   Alex-MP (eV/atom)")
off = {x: MU_AL[x] - MU_MP[x] for x in MU_MP if x in MU_AL}
for x in ["Ac", "Gd", "Ir", "Pt", "Ni", "Pb", "Bi", "Sc", "Pd", "Hg", "Cs", "Rb", "Li", "Co", "O", "Tb", "Zn", "Ga", "Nd", "Ce", "Pr", "Tm", "Er", "Ho", "Fe"]:
    if x in off: print(f"{x:3s} {MU_MP[x]:8.3f} {MU_AL[x]:8.3f} {off[x]:+7.3f}")
big = sorted(off.items(), key=lambda kv: -abs(kv[1]))[:12]
print("largest |offsets|:", [(k, round(v, 3)) for k, v in big])
print("median |offset| over", len(off), "elements:", round(np.median(np.abs(list(off.values()))), 4))
# formation-energy-referenced entries
def shift(es, mu):
    return [PDEntry(e.composition, e.energy - sum(mu[str(el)] * amt for el, amt in e.composition.items())) for e in es
            if all(str(el) in mu for el in e.composition.elements)]
MPf, ALf = shift(MP, MU_MP), shift(AL, MU_AL)
def index(es):
    ix = collections.defaultdict(list)
    for e in es: ix["-".join(sorted(map(str, e.composition.elements)))].append(e)
    return ix
IMP, IAL = index(MPf), index(ALf)
def sub(els, ix): return [e for k in range(1, len(els)+1) for c in itertools.combinations(sorted(els), k) for e in ix.get("-".join(c), [])]
d = pd.read_csv("/n/fs/scratch/ak8686/rlenv/e2_holes.csv")
def hole_f(f):
    c = Composition(f); els = [str(e) for e in c.elements]
    m, a = sub(els, IMP), sub(els, IAL)
    try:
        return PhaseDiagram(m).get_hull_energy_per_atom(c) - PhaseDiagram(m + a).get_hull_energy_per_atom(c)
    except Exception:
        return np.nan
d["hole_form"] = d.formula.map(hole_f)
pd.set_option("display.width", 200)
print(d[~d.group.str.contains("WBM")][["group", "formula", "n_mp", "n_alex", "hole", "hole_form"]].round(3).to_string(index=False))
g = d.groupby("group").agg(n=("formula", "size"), med_hole=("hole", "median"), med_hole_form=("hole_form", "median"),
    f50=("hole_form", lambda x: np.mean(x > 0.05)), f100=("hole_form", lambda x: np.mean(x > 0.1)), f200=("hole_form", lambda x: np.mean(x > 0.2)))
print(g.round(3).to_string())
d.to_csv("/n/fs/scratch/ak8686/rlenv/e2_holes.csv", index=False)
