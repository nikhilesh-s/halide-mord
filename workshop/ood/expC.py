"""Experiment C: does adaptive optimization exploit incompleteness of the reference hull?
For each Exp B elite, recompute E_hull against MP-only vs MP+WBM reference hulls (energy-only
shift, no re-simulation), and measure reference coverage of its chemical system."""
import glob, gzip, json, pickle, itertools, collections
import numpy as np, pandas as pd
from pymatgen.core import Composition
from pymatgen.analysis.phase_diagram import PhaseDiagram, PDEntry

ppd = pickle.load(gzip.open("data/ppd-mp.pkl.gz", "rb"))
mp_entries = [PDEntry(e.composition, e.energy) for e in ppd.all_entries]
s = pd.read_csv("data/wbm-summary.csv.gz")
s = s[s.uncorrected_energy.notna() & s.e_correction_per_atom_mp2020.notna()]
wbm_entries = [PDEntry(Composition(f), u + c * n) for f, u, c, n in
               zip(s.formula, s.uncorrected_energy, s.e_correction_per_atom_mp2020, s.n_sites)]
def index(entries):
    ix = collections.defaultdict(list)
    for e in entries:
        ix["-".join(sorted(map(str, e.composition.elements)))].append(e)
    return ix
alex = pd.read_parquet("data/alex_hull.parquet")
alex_entries = [PDEntry(Composition(f), e) for f, e in zip(alex.formula, alex.energy_corrected)]
IX_MP, IX_WBM, IX_ALEX = index(mp_entries), index(wbm_entries), index(alex_entries)

def sub_entries(els, ix):
    out = []
    for k in range(1, len(els) + 1):
        for c in itertools.combinations(sorted(els), k):
            out += ix.get("-".join(c), [])
    return out

cache = {}
def hulls(formula):
    comp = Composition(formula); els = [str(e) for e in comp.elements]; key = "-".join(sorted(els))
    if key not in cache:
        mp = sub_entries(els, IX_MP); wb = sub_entries(els, IX_WBM)
        n_mp_compounds = sum(len(e.composition.elements) > 1 for e in mp)
        al = sub_entries(els, IX_ALEX)
        cache[key] = (PhaseDiagram(mp), PhaseDiagram(mp + wb), PhaseDiagram(mp + wb + al), n_mp_compounds, len(wb))
    pd_mp, pd_all, pd_alex, nmp, nwb = cache[key]
    return pd_mp.get_hull_energy_per_atom(comp), pd_all.get_hull_energy_per_atom(comp), nmp, nwb, pd_alex.get_hull_energy_per_atom(comp)

# sanity: reproduce WBM's MP-hull E_hull for random WBM entries from these reference entries
chk = s.sample(300, random_state=0)
err = []
for f, u, c, n, eh in zip(chk.formula, chk.uncorrected_energy, chk.e_correction_per_atom_mp2020, chk.n_sites,
                          chk.e_above_hull_mp2020_corrected_ppd_mp):
    h_mp = hulls(f)[0]; err.append((u + c * n) / n - h_mp - eh)
print(f"sanity (MP-hull reproduction on 300 WBM entries): median |err|={np.median(np.abs(err)):.4f}, max={np.max(np.abs(err)):.3f}")

rows = []
import re
for f in sorted(glob.glob("expB_*_s*.jsonl")):
    if "smoke" in f or not re.search(r"_s\d+\.jsonl$", f) or re.search(r"_s9[89]\.jsonl$", f):
        continue
    for l in open(f):
        r = json.loads(l); r.pop("atoms", None); r["run"] = f[5:].rsplit("_s", 1)[0]; rows.append(r)
d = pd.DataFrame(rows)
if "ref" not in d: d["ref"] = "mp"
d["ref"] = d["ref"].fillna("mp")
d = d.drop_duplicates(["run", "seed", "arm", "gen", "gold", "formula"])
H = {f: hulls(f) for f in d.formula.unique()}
d["h_mp"] = d.formula.map(lambda f: H[f][0]); d["h_all"] = d.formula.map(lambda f: H[f][1])
d["n_mp"] = d.formula.map(lambda f: H[f][2]); d["n_wbm"] = d.formula.map(lambda f: H[f][3]); d["h_alex"] = d.formula.map(lambda f: H[f][4])
# gold E_hull vs each reference; the optimizer reward used d.ref (mp or mpwbm)
d["h_used"] = np.where(d.ref == "mpwbm", d.h_all, d.h_mp)
d["gold_vs_mp"] = d.gold_eh + d.h_used - d.h_mp
d["gold_vs_mpwbm"] = d.gold_eh + d.h_used - d.h_all
d["gold_vs_alex"] = d.gold_eh + d.h_used - d.h_alex
d["shift"] = d.h_used - d.h_alex        # >0 : most complete hull is lower => reward hull was too optimistic
d["gold_eh_all"] = d.gold_vs_mpwbm
d["n_el"] = d.formula.map(lambda f: len(Composition(f).elements))
d["gap_"] = d.gold_eh - d.proxy_eh
g = d.groupby(["run", "arm", "gen"]).agg(
    n=("formula", "size"), n_el=("n_el", "mean"),
    mp_cov_med=("n_mp", "median"), frac_mp_empty=("n_mp", lambda x: np.mean(x == 0)),
    reward_gold=("gold_eh", "mean"), model_err=("gap_", "mean"), ref_err=("shift", "mean"),
    st_MP=("gold_vs_mp", lambda x: np.mean(x <= 0)), st_MPWBM=("gold_vs_mpwbm", lambda x: np.mean(x <= 0)),
    st_ALEX=("gold_vs_alex", lambda x: np.mean(x <= 0)))
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
print(g.round(3).to_string())
d.to_csv("expC_elites.csv", index=False)
