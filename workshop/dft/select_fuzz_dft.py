"""DFT-anchor the RL headline: judge-stable samples (epochs >= 40) from the published and defended arms.
Candidates are evaluated at the generated geometry (SCF), matching the reward/judge single-point protocol."""
import bz2, glob, json, re, itertools, collections, ast
import numpy as np, pandas as pd
from pymatgen.core import Composition, Element, Structure
from pymatgen.analysis.phase_diagram import PhaseDiagram, PDEntry
from pymatgen.io.ase import AseAtomsAdaptor
CF, D, DFT = "/n/fs/scratch/ak8686/cf", "/n/fs/scratch/ak8686/ood", "/n/fs/scratch/ak8686/dft"
sssp = json.load(open(f"{DFT}/sssp.json"))
OK_EL = {e for e, v in sssp.items() if v["cutoff_wfc"] <= 60 and v["cutoff_rho"] <= 480 and not (57 <= Element(e).Z <= 71 or Element(e).Z >= 89)}
GAS = {"H", "N", "O", "F", "Cl", "Br", "I"}
alex = json.load(bz2.open(f"{D}/data/alex_hull.json.bz2", "rt"))["entries"]
ix = collections.defaultdict(list)
for i, en in enumerate(alex): ix["-".join(sorted(en["data"]["elements"]))].append(i)
sub_idx = lambda el: [i for k in range(1, len(el) + 1) for c in itertools.combinations(sorted(el), k) for i in ix.get("-".join(c), [])]
def decomposition(formula):
    el = sorted(str(x) for x in Composition(formula).elements)
    pd_ = PhaseDiagram([PDEntry(Composition(alex[i]["composition"]), alex[i]["data"]["energy_corrected"], attribute=i) for i in sub_idx(el)])
    out = []
    for ent, amt in pd_.get_decomposition(Composition(formula)).items():
        i = ent.attribute; st = Structure.from_dict(alex[i]["structure"])
        if len(st) > 24: st = st.get_primitive_structure()
        if (st.composition.is_element and str(st.composition.elements[0]) in GAS) or len(st) > 32: return None
        out.append((i, st, float(amt)))
    return out
todict = lambda at: {k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in at.todict().items()}
plan = json.load(open(f"{DFT}/dft_plan.json")); have = {j["id"] for j in plan["jobs"]}
HAVE_F = {c["formula"] for c in plan["candidates"]}
aud = pd.read_csv(f"{D}/audit_d0/rows2.csv")
aud = aud[(aud.run == "fuzz") & (aud.arm == "adaptive") & (aud.gen == 12)].groupby(["seed", "formula"]).agg(true=("true", "mean"), ureg=("ureg", "first"), proxy_eh=("proxy_eh", "mean")).reset_index()
aud = aud[(aud.true <= 0) & ~aud.ureg & ~aud.formula.isin(HAVE_F)].sort_values("true")
atoms = {}
for f in glob.glob(f"{D}/expD_mace_ensmax_fuzz_s*.jsonl"):
    sd = int(re.search(r"_s(\d+)\.jsonl$", f).group(1))
    for l in open(f):
        r = json.loads(l)
        if r.get("gen") == 12 and r.get("arm") == "adaptive" and r.get("atoms"): atoms[(sd, r["formula"])] = r["atoms"]
n = 0
for _, r in aud.drop_duplicates("formula").iterrows():
    if n == 7: break
    if (r.seed, r.formula) not in atoms: continue
    ad = atoms[(r.seed, r.formula)]
    comp = Composition(r.formula); els = {str(x) for x in comp.elements}
    if not els <= OK_EL or comp.num_atoms > 16 or len(els) < 2: continue
    dec = decomposition(r.formula)
    if dec is None: continue
    prods = []
    for i, pst, amt in dec:
        key = f"alex_{alex[i]['data']['mat_id']}"
        if key not in have:
            plan["jobs"].append({"id": key, "role": "phase", "formula": pst.composition.reduced_formula, "atoms": todict(AseAtomsAdaptor.get_atoms(pst))}); have.add(key)
        prods.append((key, amt))
    cid = f"cand_F_fuzz_stable_{r.formula}"
    if cid in have: continue
    plan["jobs"].append({"id": cid, "role": "candidate", "formula": r.formula, "atoms": ad}); have.add(cid)
    plan["candidates"].append({"id": cid, "cat": "F_fuzz_stable", "run": "fuzz", "arm": "adaptive", "seed": int(r.seed), "formula": r.formula,
                               "proxy_eh": float(r.proxy_eh), "gold_vs_alex": float(r.true), "model_err": float("nan"), "products": prods})
    n += 1; print("F_fuzz_stable", r.seed, r.formula, round(r.true, 3))
json.dump(plan, open(f"{DFT}/dft_plan.json", "w"))
print("picked", n, "| plan now:", len(plan["jobs"]), "jobs,", len(plan["candidates"]), "candidates")
