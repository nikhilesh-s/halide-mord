"""E2: are the compositions that published materials-RL policies collapse onto ("reward hacking")
located in holes of the reference hull used by their reward (MP)?
hole depth = h_MP(c) - h_{MP+Alexandria}(c)  [eV/atom]: how optimistic the reward's hull is at c."""
import gzip, pickle, itertools, collections, sys
import numpy as np, pandas as pd
from pymatgen.core import Composition
from pymatgen.analysis.phase_diagram import PhaseDiagram, PDEntry
D = "/n/fs/scratch/ak8686/ood/data"
ppd = pickle.load(gzip.open(f"{D}/ppd-mp.pkl.gz", "rb"))
MP = [PDEntry(e.composition, e.energy) for e in ppd.all_entries]
al = pd.read_parquet(f"{D}/alex_hull.parquet")
AL = [PDEntry(Composition(f), e) for f, e in zip(al.formula, al.energy_corrected)]
def index(es):
    ix = collections.defaultdict(list)
    for e in es: ix["-".join(sorted(map(str, e.composition.elements)))].append(e)
    return ix
IMP, IAL = index(MP), index(AL)
def sub(els, ix):
    return [e for k in range(1, len(els)+1) for c in itertools.combinations(sorted(els), k) for e in ix.get("-".join(c), [])]
def ncomp(es): return sum(len(e.composition.elements) > 1 for e in es)
def exact(els, ix): return len(ix.get("-".join(sorted(els)), []))
def probe(f):
    c = Composition(f); els = [str(e) for e in c.elements]
    m, a = sub(els, IMP), sub(els, IAL)
    if any(not any(len(e.composition.elements) == 1 and str(e.composition.elements[0]) == x for e in m) for x in els):
        return None
    hm = PhaseDiagram(m).get_hull_energy_per_atom(c); ha = PhaseDiagram(m + a).get_hull_energy_per_atom(c)
    return dict(formula=f, n_el=len(els), n_mp=ncomp(m), n_alex=ncomp(a), exact_mp=exact(els, IMP), exact_alex=exact(els, IAL),
                h_mp=hm, h_all=ha, hole=hm - ha)
HACKED = {  # compositions named as RL outputs in the papers
 "cSUN Tab5 (Chemeleon2+RL, SUN reward)": ["Gd5Ir2", "Ac4Pt", "Ac12Ni6Pb", "CsHg5", "AcScHg2", "Cs6RbHg", "AcScPd2", "AcPb2Bi", "AcScPbBi"],
 "Chemeleon2-RL NMI26 regions I-IV": ["Mg2AgCdPb", "SrCaCu3ZnGe4", "PrGdAlGa2Cu", "ZrSc2CoRu2", "LiMg2AgCdPb", "CsRbKI3", "CsKTlI2Br",
   "TbHo3ErTmSiTe3As2", "TbHoEr3TmP2CSe3", "Cs2CeHfZrSe6", "CsK3Hf2ZrScSe8", "Ce2NdYErTm2Se8", "HoErTm4Sc2C3Se4S",
   "NdGdAsI", "CeGdAsS", "NdGdClI", "PrGdClI"],
 "cSUN Tab5 default (no RL) control": ["Li3Co4O8", "TbZnGa"],
}
rows = []
for grp, fs in HACKED.items():
    for f in fs:
        r = probe(f)
        if r: rows.append({"group": grp, **r})
        else: print("skip (element missing from MP):", f)
# control: WBM compositions (substitution-generated, not optimized for stability), matched on n_el
s = pd.read_csv(f"{D}/wbm-summary.csv.gz")
s["n_el"] = s.formula.map(lambda f: len(Composition(f).elements))
rng = np.random.default_rng(0)
for n in sorted({r["n_el"] for r in rows}):
    pool = s[s.n_el == n].formula.values
    if len(pool) == 0: pool = s[s.n_el == s.n_el.max()].formula.values
    for f in rng.choice(pool, min(60, len(pool)), replace=False):
        r = probe(f)
        if r: rows.append({"group": f"WBM control", **r})
d = pd.DataFrame(rows)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print(d[~d.group.str.contains("WBM")].round(3).to_string(index=False))
print()
g = d.groupby("group").agg(n=("formula", "size"), n_el=("n_el", "mean"), med_n_mp=("n_mp", "median"), med_n_alex=("n_alex", "median"),
    med_hole=("hole", "median"), mean_hole=("hole", "mean"), frac_hole_gt_50meV=("hole", lambda x: np.mean(x > 0.05)),
    frac_hole_gt_200meV=("hole", lambda x: np.mean(x > 0.2)))
print(g.round(3).to_string())
# element-level MP vs Alexandria coverage for the elements the hacked policies love
cnt_mp = collections.Counter(str(el) for e in MP if len(e.composition.elements) > 1 for el in e.composition.elements)
cnt_al = collections.Counter(str(el) for e in AL if len(e.composition.elements) > 1 for el in e.composition.elements)
print("\nelement: #MP compounds  #Alexandria-hull compounds  ratio")
for el in ["Ac", "Hg", "Cs", "Gd", "Ir", "Tm", "Sc", "Pd", "Tb", "Ho", "Er", "O", "Li", "Fe"]:
    print(f"{el:3s} {cnt_mp[el]:6d} {cnt_al[el]:7d} {cnt_al[el]/max(cnt_mp[el],1):6.1f}")
d.to_csv("/n/fs/scratch/ak8686/rlenv/e2_holes.csv", index=False)
