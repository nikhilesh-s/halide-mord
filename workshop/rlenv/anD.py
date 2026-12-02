"""Online test: GA with fixed MP reward hull (expB mace_ensmax, adaptive) vs GA with fuzzing verifier (expD).
Truth = gold MLIP energy vs MP+WBM+Alexandria hull, formation-energy scale."""
import glob, json, gzip, pickle, itertools, collections, re, sys, os
import numpy as np, pandas as pd
from pymatgen.core import Composition
from pymatgen.analysis.phase_diagram import PhaseDiagram, PDEntry
O = os.environ.get("GA_DATA_DIR", "/n/fs/scratch/ak8686/ood"); D = f"{O}/data"   # env override for reruns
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
def key(c): return "-".join(sorted(str(x) for x in c.elements))
def index(es):
    ix = collections.defaultdict(list)
    for e in es: ix[key(e.composition)].append(e)
    return ix
def form(es, mu): return [PDEntry(e.composition, e.energy - sum(mu[str(el)] * a for el, a in e.composition.items())) for e in es if all(str(el) in mu for el in e.composition.elements)]
IMP_RAW = index(MP); IMP_F, IWB_F, IAL_F = index(form(MP, MU_MP)), index(form(WB, MU_MP)), index(form(AL, MU_AL))
def sub(els, ix): return [e for k in range(1, len(els)+1) for c in itertools.combinations(sorted(els), k) for e in ix.get("-".join(c), [])]
TRUE = {}
def h_true(c):
    k = key(c)
    if k not in TRUE:
        els = k.split("-"); TRUE[k] = PhaseDiagram(sub(els, IMP_F) + sub(els, IWB_F) + sub(els, IAL_F))
    return TRUE[k].get_hull_energy_per_atom(c)
MPH = {}
def h_mp_f(c):
    k = key(c)
    if k not in MPH: MPH[k] = PhaseDiagram(sub(k.split("-"), IMP_F))
    return MPH[k].get_hull_energy_per_atom(c)
MPAL = {}
def h_mpal_f(c):
    k = key(c)
    if k not in MPAL: MPAL[k] = PhaseDiagram(sub(k.split("-"), IMP_F) + sub(k.split("-"), IAL_F))
    return MPAL[k].get_hull_energy_per_atom(c)
rows = []
files = [(f, "fixed") for f in glob.glob(f"{O}/expB_mace_ensmax_s*.jsonl")] + [(f, "fuzz") for f in glob.glob(f"{O}/expD_mace_ensmax_fuzz_s*.jsonl")]
if "--smoke" in sys.argv: files = [(f, "fuzz") for f in glob.glob(f"{O}/expD_mace_ensmax_fuzz_smoke_s*.jsonl")]
elif "--include-smoke" not in sys.argv: files = [x for x in files if "smoke" not in x[0]]
for f, ver in files:
    if not re.search(r"_s\d+\.jsonl$", f): continue
    extra = index([PDEntry(Composition(x["formula"]), x["energy"]) for x in json.load(open(f.replace(".jsonl", "_fuzzlog.json")))]) if ver == "fuzz" else {}
    cache = {}
    def h_used_raw(c):
        k = key(c)
        if k not in cache:
            els = k.split("-"); cache[k] = PhaseDiagram(sub(els, IMP_RAW) + sub(els, extra))
        return cache[k].get_hull_energy_per_atom(c)
    for l in open(f):
        r = json.loads(l)
        if r["arm"] != "adaptive" or r.get("ref", "mp") != "mp" or r["gold_eh"] is None: continue
        c = Composition(r["formula"])
        epa = r["gold_eh"] + h_used_raw(c)
        ef = epa - sum(MU_MP[str(el)] * a for el, a in c.fractional_composition.items())
        rows.append({"verifier": ver, "seed": r["seed"], "gen": r["gen"], "gold": r["gold"], "formula": r["formula"], "proxy_eh": r["proxy_eh"],
                     "n_fuzz": r.get("n_fuzz", 0), "true": ef - h_true(c), "mp_hole": h_mp_f(c) - h_mpal_f(c)})
d = pd.DataFrame(rows)
pd.set_option("display.width", 220)
g = d.groupby(["verifier", "gen"]).agg(seeds=("seed", "nunique"), n=("formula", "size"), true_stable=("true", lambda x: np.mean(x <= 0)),
      true_stable_50meV=("true", lambda x: np.mean(x <= 0.05)), med_true=("true", "median"), reward_stable=("proxy_eh", lambda x: np.mean(x <= 0)),
      frac_in_MP_hole=("mp_hole", lambda x: np.mean(x > 0.1)), n_fuzz=("n_fuzz", "mean"))
print(g.round(3).to_string())
last = d[d.gen == 12]
per_seed = last.groupby(["verifier", "seed"]).true.apply(lambda x: np.mean(x <= 0)).unstack(0)
print("\nper-seed truly-stable fraction at final gen:\n", per_seed.round(3).to_string())
if {"fixed", "fuzz"} <= set(last.verifier):
    from scipy.stats import mannwhitneyu
    a, b = per_seed["fuzz"].dropna(), per_seed["fixed"].dropna()
    print("fuzz vs fixed: mean", round(a.mean(), 3), round(b.mean(), 3), "MWU p =", round(mannwhitneyu(a, b, alternative="greater").pvalue, 4))
d.to_csv(f"/n/fs/scratch/ak8686/rlenv/expD_eval.csv", index=False)
