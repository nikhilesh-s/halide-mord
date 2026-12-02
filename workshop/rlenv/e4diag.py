"""E4 diagnostic: are fuzzed competitors that undercut the DFT hull real, or MACE overbinding?
d = MACE formation energy of fuzz entry - DFT truth hull (MP+WBM+Alexandria) at that composition."""
import glob, json, gzip, pickle, itertools, collections
import numpy as np, pandas as pd
from pymatgen.core import Composition
from pymatgen.analysis.phase_diagram import PhaseDiagram, PDEntry
D = "/n/fs/scratch/ak8686/ood/data"
ppd = pickle.load(gzip.open(f"{D}/ppd-mp.pkl.gz", "rb"))
MP = [PDEntry(e.composition, e.energy) for e in ppd.all_entries]
s = pd.read_csv(f"{D}/wbm-summary.csv.gz"); s = s[s.uncorrected_energy.notna() & s.e_correction_per_atom_mp2020.notna()]
WB = [PDEntry(Composition(f), u + c * n) for f, u, c, n in zip(s.formula, s.uncorrected_energy, s.e_correction_per_atom_mp2020, s.n_sites)]
al = pd.read_parquet(f"{D}/alex_hull.parquet"); AL = [PDEntry(Composition(f), e) for f, e in zip(al.formula, al.energy_corrected)]
def elref(es):
    mu = {}
    for e in es:
        if len(e.composition.elements) == 1:
            x = str(e.composition.elements[0]); mu[x] = min(mu.get(x, 9e9), e.energy_per_atom)
    return mu
MU_MP, MU_AL = elref(MP), elref(AL)
key = lambda c: "-".join(sorted(str(x) for x in c.elements))
def index(es):
    ix = collections.defaultdict(list)
    for e in es: ix[key(e.composition)].append(e)
    return ix
form = lambda es, mu: [PDEntry(e.composition, e.energy - sum(mu[str(el)] * a for el, a in e.composition.items())) for e in es if all(str(el) in mu for el in e.composition.elements)]
IMP, IWB, IAL = index(form(MP, MU_MP)), index(form(WB, MU_MP)), index(form(AL, MU_AL))
sub = lambda els, ix: [e for k in range(1, len(els)+1) for c in itertools.combinations(sorted(els), k) for e in ix.get("-".join(c), [])]
rows = []
for f in sorted(glob.glob("/n/fs/scratch/ak8686/rlenv/fuzz_s*.jsonl")):
    for l in open(f):
        try: r = json.loads(l)
        except ValueError: continue
        if r.get("e_corr") is None: continue
        rows.append(r)
F = pd.DataFrame(rows)
TR = {}
def dtrue(fm, e):
    c = Composition(fm); k = key(c)
    if k not in TR: TR[k] = PhaseDiagram(sub(k.split("-"), IMP) + sub(k.split("-"), IWB) + sub(k.split("-"), IAL))
    ef = (e - sum(MU_MP[str(el)] * a for el, a in c.items())) / c.num_atoms
    return ef - TR[k].get_hull_energy_per_atom(c)
F["d"] = [dtrue(fm, e) for fm, e in zip(F.formula, F.e_corr)]
F["n_el"] = F.formula.map(lambda x: len(Composition(x).elements))
F["anion"] = F.formula.map(lambda x: next((a for a in ["O", "F", "Cl", "Br", "I", "S", "Se", "Te", "N", "P", "As", "H", "C", "Si", "Sb"] if a in {str(e) for e in Composition(x).elements}), "none"))
pd.set_option("display.width", 200)
print("fuzz entries:", len(F))
print("E_hull of fuzz entries vs DFT truth hull (eV/atom) quantiles:", F.d.quantile([0.01, 0.05, 0.1, 0.25, 0.5]).round(3).to_dict())
print("frac undercutting truth hull by >50 meV:", round((F.d < -0.05).mean(), 3), " >200 meV:", round((F.d < -0.2).mean(), 3))
print(F.assign(u=F.d < -0.05).groupby(["kind", "arm"]).u.mean().round(3).to_string())
print("\nby anion (frac undercut >50meV, n):")
print(F.assign(u=F.d < -0.05).groupby("anion").agg(frac=("u", "mean"), n=("u", "size"), med_d=("d", "median")).sort_values("n", ascending=False).round(3).to_string())
print("\nworst undercutters:")
print(F.sort_values("d")[["chemsys", "formula", "mid", "map", "d", "nsteps"]].head(15).to_string(index=False))
# is undercutting explained by a constant MACE offset? compare fuzz entries whose composition already exists in DFT refs
F.to_csv("/n/fs/scratch/ak8686/rlenv/e4_fuzz_entries.csv", index=False)
