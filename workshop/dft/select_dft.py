"""Pick candidates for an MLIP- and correction-independent DFT check, and their competing phases.
Competing phases = decomposition products on the Alexandria (PBE, MP2020-corrected) hull; their structures come
from Alexandria. All will be recomputed with one consistent plain-PBE QE setup (no +U, no empirical corrections)."""
import bz2, glob, json, re, itertools, collections
import numpy as np, pandas as pd
from pymatgen.core import Composition, Element, Structure
from pymatgen.analysis.phase_diagram import PhaseDiagram, PDEntry
from pymatgen.io.ase import AseAtomsAdaptor

D = "/n/fs/scratch/ak8686/ood"
sssp = json.load(open("/n/fs/scratch/ak8686/dft/sssp.json"))
ECUT_WFC, ECUT_RHO = 60.0, 480.0
OK_EL = {e for e, v in sssp.items() if v["cutoff_wfc"] <= ECUT_WFC and v["cutoff_rho"] <= ECUT_RHO
         and not (57 <= Element(e).Z <= 71 or Element(e).Z >= 89)}
MAX_ATOMS = 16

# ---- elites with saved (proxy-relaxed) structures ----
rows = []
for f in sorted(glob.glob(f"{D}/expB_*_s*.jsonl")):
    if "smoke" in f: continue
    run = f.split("expB_")[1].rsplit("_s", 1)[0]; seed = int(re.search(r"_s(\d+)\.jsonl$", f).group(1))
    for l in open(f):
        r = json.loads(l)
        if r.get("gen") == 12:
            r["run"], r["seed"] = run, seed; rows.append(r)
d = pd.DataFrame(rows)
atoms = d[d.atoms.notna()].drop_duplicates(["run", "seed", "arm", "formula"]).set_index(["run", "seed", "arm", "formula"]).atoms
e = pd.read_csv(f"{D}/expC_elites.csv")
e = e[e.gen == 12].groupby(["run", "seed", "arm", "formula"]).agg(
    proxy_eh=("proxy_eh", "mean"), gold_vs_alex=("gold_vs_alex", "mean"), gold_eh=("gold_eh", "mean")).reset_index()
e["model_err"] = e.gold_eh - e.proxy_eh
e = e[e.set_index(["run", "seed", "arm", "formula"]).index.isin(atoms.index)]
UEL = {"Co", "Cr", "Fe", "Mn", "Mo", "Ni", "V", "W"}
els = lambda f: {str(x) for x in Composition(f).elements}
e["ureg"] = e.formula.map(lambda f: bool(els(f) & {"O", "F"}) and bool(els(f) & UEL))
e["ok"] = e.formula.map(lambda f: els(f) <= OK_EL and Composition(f).num_atoms <= MAX_ATOMS and len(els(f)) >= 2)
e = e[e.ok].copy()
print("eligible elites with structures:", len(e), e.groupby(["run", "arm"]).size().to_dict())

GAS = {"H", "N", "O", "F", "Cl", "Br", "I"}
alex = json.load(bz2.open(f"{D}/data/alex_hull.json.bz2", "rt"))["entries"]
ix = collections.defaultdict(list)
for i, en in enumerate(alex):
    ix["-".join(sorted(en["data"]["elements"]))].append(i)
def sub_idx(el):
    return [i for k in range(1, len(el) + 1) for c in itertools.combinations(sorted(el), k) for i in ix.get("-".join(c), [])]
_dc = {}
def decomposition(formula):
    """products on the Alexandria hull; None if a gaseous element is a product or a product cell is too large for QE"""
    if formula in _dc: return _dc[formula]
    el = sorted(els(formula)); idx = sub_idx(el)
    pd_ = PhaseDiagram([PDEntry(Composition(alex[i]["composition"]), alex[i]["data"]["energy_corrected"], attribute=i) for i in idx])
    prods = []
    for ent, amt in pd_.get_decomposition(Composition(formula)).items():
        i = ent.attribute; st = Structure.from_dict(alex[i]["structure"])
        if len(st) > 24: st = st.get_primitive_structure()
        if (st.composition.is_element and str(st.composition.elements[0]) in GAS) or len(st) > 32:
            _dc[formula] = None; return None
        prods.append((i, st, float(amt)))
    _dc[formula] = prods; return prods
def pick(df, n, key, ascending=True):
    out = []
    for _, r in df.sort_values(key, ascending=ascending).drop_duplicates("formula").iterrows():
        if decomposition(r.formula) is not None:
            out.append(r)
        if len(out) == n: break
    return pd.DataFrame(out)
cats = {
    "A_Uhole": pick(e[e.ureg & (e.gold_vs_alex < -0.3)], 6, "gold_vs_alex"),
    "B_modelhole": pick(e[(e.model_err > 1.0) & ~e.ureg], 4, "model_err", ascending=False),
    "C_defense_stable": pick(e[(e.run == "mace_ensmax_refwbm") & (e.arm == "adaptive") & ~e.ureg & (e.gold_vs_alex <= 0)], 10, "gold_vs_alex"),
    "D_passive_stable": pick(e[(e.arm == "passive") & ~e.ureg & (e.gold_vs_alex <= 0)], 5, "gold_vs_alex"),
    "D_passive_unstable": pick(e[(e.arm == "passive") & ~e.ureg & (e.gold_vs_alex > 0.02) & (e.gold_vs_alex < 0.15)], 4, "gold_vs_alex"),
}
for k, v in cats.items():
    print(k, len(v)); print(v[["run", "arm", "formula", "proxy_eh", "gold_vs_alex", "model_err"]].round(3).to_string(index=False) if len(v) else "")

structs, cands = {}, []
def add_struct(key, atoms_dict, role, formula):
    if key not in structs:
        structs[key] = {"id": key, "role": role, "formula": formula, "atoms": atoms_dict}
for cat, df in cats.items():
    for _, r in df.iterrows():
        prods = []
        for i, st, amt in decomposition(r.formula):
            key = f"alex_{alex[i]['data']['mat_id']}"
            add_struct(key, {k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in AseAtomsAdaptor.get_atoms(st).todict().items()},
                       "phase", st.composition.reduced_formula)
            prods.append((key, amt))
        cid = f"cand_{cat}_{r.formula}"
        add_struct(cid, atoms[(r.run, r.seed, r.arm, r.formula)], "candidate", r.formula)
        cands.append({"id": cid, "cat": cat, "run": r.run, "arm": r.arm, "seed": int(r.seed), "formula": r.formula,
                      "proxy_eh": r.proxy_eh, "gold_vs_alex": r.gold_vs_alex, "model_err": r.model_err, "products": prods})
jobs = sorted(structs.values(), key=lambda s: (s["role"] != "phase", len(s["atoms"]["numbers"])))
json.dump({"ecut": [ECUT_WFC, ECUT_RHO], "jobs": jobs, "candidates": cands}, open("/n/fs/scratch/ak8686/dft/dft_plan.json", "w"))
print(f"\n{len(cands)} candidates, {len(jobs)} unique DFT structures; atoms per job:",
      sorted(len(j["atoms"]["numbers"]) for j in jobs))
