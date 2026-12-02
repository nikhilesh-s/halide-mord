"""E3 robustness: reference error on the formation-energy scale (removes MP-vs-Alexandria elemental offsets,
which are large for Cl/F/N/Br), and inspect the mace_proxy_refwbm anomaly."""
import gzip, pickle, itertools, collections
import numpy as np, pandas as pd
from pymatgen.core import Composition
from pymatgen.analysis.phase_diagram import PhaseDiagram, PDEntry
D = "/n/fs/scratch/ak8686/ood/data"
ppd = pickle.load(gzip.open(f"{D}/ppd-mp.pkl.gz", "rb"))
MP = [PDEntry(e.composition, e.energy) for e in ppd.all_entries]
s = pd.read_csv(f"{D}/wbm-summary.csv.gz"); s = s[s.uncorrected_energy.notna() & s.e_correction_per_atom_mp2020.notna()]
WB = [PDEntry(Composition(f), u + c * n) for f, u, c, n in zip(s.formula, s.uncorrected_energy, s.e_correction_per_atom_mp2020, s.n_sites)]
al = pd.read_parquet(f"{D}/alex_hull.parquet")
AL = [PDEntry(Composition(f), e) for f, e in zip(al.formula, al.energy_corrected)]
def elref(es):
    mu = {}
    for e in es:
        if len(e.composition.elements) == 1:
            x = str(e.composition.elements[0]); mu[x] = min(mu.get(x, 9e9), e.energy_per_atom)
    return mu
MU_MP, MU_AL = elref(MP), elref(AL)
def form(es, mu): return [PDEntry(e.composition, e.energy - sum(mu[str(el)] * a for el, a in e.composition.items())) for e in es if all(str(el) in mu for el in e.composition.elements)]
def index(es):
    ix = collections.defaultdict(list)
    for e in es: ix["-".join(sorted(map(str, e.composition.elements)))].append(e)
    return ix
IMP, IWB, IAL = index(form(MP, MU_MP)), index(form(WB, MU_MP)), index(form(AL, MU_AL))
def sub(els, ix): return [e for k in range(1, len(els)+1) for c in itertools.combinations(sorted(els), k) for e in ix.get("-".join(c), [])]
d = pd.read_csv("/n/fs/scratch/ak8686/ood/expC_elites.csv"); d = d[d.gold_eh.notna()]
H = {}
for f in d.formula.unique():
    c = Composition(f); els = [str(e) for e in c.elements]
    m, w, a = sub(els, IMP), sub(els, IWB), sub(els, IAL)
    H[f] = (PhaseDiagram(m).get_hull_energy_per_atom(c), PhaseDiagram(m + w).get_hull_energy_per_atom(c), PhaseDiagram(m + w + a).get_hull_energy_per_atom(c))
d["hf_mp"] = d.formula.map(lambda f: H[f][0]); d["hf_mpw"] = d.formula.map(lambda f: H[f][1]); d["hf_alex"] = d.formula.map(lambda f: H[f][2])
d["hf_used"] = np.where(d.ref == "mpwbm", d.hf_mpw, d.hf_mp)
d["refe_f"] = d.hf_used - d.hf_alex
d["true_f"] = d.gold_eh + d.refe_f            # gold E_hull vs complete hull, formation-energy scale
d["fp"] = (d.proxy_eh <= 0) & (d.true_f > 0)
d["fp_ref_only"] = d.fp & (d.gold_eh <= 0)
last = d[d.gen == 12]
pd.set_option("display.width", 250)
print(last.groupby(["run", "arm"]).apply(lambda x: pd.Series({"n": len(x), "seeds": x.seed.nunique(),
    "true_stable_raw": (x.gold_vs_alex <= 0).mean(), "true_stable_form": (x.true_f <= 0).mean(),
    "med_ref_raw": (x.h_used - x.h_alex).median(), "med_ref_form": x.refe_f.median(), "frac_ref_form>0.1": (x.refe_f > 0.1).mean(),
    "FP_share_ref_only": x.fp_ref_only.sum() / max(x.fp.sum(), 1), "med_model_opt": (x.gold_eh - x.proxy_eh).median()})).round(3).to_string())
print("\ncorr(raw ref err, formation-scale ref err) =", np.corrcoef(d.h_used - d.h_alex, d.refe_f)[0, 1].round(3))
x = last[(last.run == "mace_proxy_refwbm") & (last.arm == "adaptive")]
print("\nmace_proxy_refwbm adaptive elites (gold=orb):")
print(x[x.gold == "orb"].sort_values("proxy_eh")[["formula", "proxy_eh", "gold_eh", "refe_f", "n_mp", "n_wbm"]].head(20).round(3).to_string(index=False))
d.to_csv("/n/fs/scratch/ak8686/rlenv/e3_elites_form.csv", index=False)
