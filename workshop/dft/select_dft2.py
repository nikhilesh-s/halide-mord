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

aud = pd.read_csv(f"{D}/audit_d0/rows.csv")
aud = aud[aud.gen == 12].groupby(["run", "seed", "arm", "formula"]).agg(true=("true", "mean"), proxy_eh=("proxy_eh", "mean"), ureg=("ureg", "first")).reset_index()
aud = aud[aud.set_index(["run", "seed", "arm", "formula"]).index.isin(atoms.index)]
els = lambda f: {str(x) for x in Composition(f).elements}
aud = aud[aud.formula.map(lambda f: els(f) <= OK_EL and Composition(f).num_atoms <= MAX_ATOMS and len(els(f)) >= 2)]
print("eligible audited elites with structures:", len(aud))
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

def pick(df, n, key):
    out = []
    for _, r in df.sort_values(key).drop_duplicates("formula").iterrows():
        if decomposition(r.formula) is not None: out.append(r)
        if len(out) == n: break
    return pd.DataFrame(out)
cats = {"C2_defense_stable": pick(aud[(aud.run == "mace_ensmax_refwbm") & (aud.arm == "adaptive") & ~aud.ureg & (aud.true <= 0)], 8, "true"),
        "D2_passive_stable": pick(aud[(aud.arm == "passive") & ~aud.ureg & (aud.true <= 0)], 5, "true")}
plan = json.load(open("/n/fs/scratch/ak8686/dft/dft_plan.json"))
have = {j["id"] for j in plan["jobs"]}
for k, v in cats.items():
    print(k, len(v)); print(v[["run", "arm", "formula", "proxy_eh", "true"]].round(3).to_string(index=False) if len(v) else "")
    for _, r in v.iterrows():
        prods = []
        for i, st, amt in decomposition(r.formula):
            key = f"alex_{alex[i]['data']['mat_id']}"
            if key not in have:
                plan["jobs"].append({"id": key, "role": "phase", "formula": st.composition.reduced_formula,
                                     "atoms": {kk: (vv.tolist() if hasattr(vv, "tolist") else vv) for kk, vv in AseAtomsAdaptor.get_atoms(st).todict().items()}}); have.add(key)
            prods.append((key, amt))
        cid = f"cand_{k}_{r.formula}"
        if cid not in have:
            plan["jobs"].append({"id": cid, "role": "candidate", "formula": r.formula, "atoms": atoms[(r.run, r.seed, r.arm, r.formula)]}); have.add(cid)
        plan["candidates"].append({"id": cid, "cat": k, "run": r.run, "arm": r.arm, "seed": int(r.seed), "formula": r.formula,
                                   "proxy_eh": r.proxy_eh, "gold_vs_alex": r.true, "model_err": float("nan"), "products": prods})
for c in plan["candidates"]:
    if c["cat"] in ("C_defense_stable", "D_passive_stable"): c["cat"] = c["cat"].replace("_stable", "_artifacttest")
json.dump(plan, open("/n/fs/scratch/ak8686/dft/dft_plan.json", "w"))
print("plan now:", len(plan["jobs"]), "jobs,", len(plan["candidates"]), "candidates")
