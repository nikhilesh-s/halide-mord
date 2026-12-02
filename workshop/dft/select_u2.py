"""Item 1: +U-regime candidates with non-W metals (from the sibling's list). Per-reaction cutoff tier = max SSSP
recommendation over the reaction's elements; tiers above the global 60/480 Ry get their own job ids (every
structure in that reaction recomputed at the tier), so reaction energies stay internally consistent."""
import bz2, json, itertools, collections
import numpy as np
from pymatgen.core import Composition, Structure
from pymatgen.analysis.phase_diagram import PhaseDiagram, PDEntry
from pymatgen.io.ase import AseAtomsAdaptor
D, DFT = "/n/fs/scratch/ak8686/ood", "/n/fs/scratch/ak8686/dft"
sssp = json.load(open(f"{DFT}/sssp.json"))
CANDS = [("U2_tier1", "Ni6Sr4O", "expB_mace_proxy_cov10_s4.jsonl"), ("U2_tier1", "Ni4V6O", "expB_mace_proxy_cov10_s4.jsonl"),
         ("U2_tier1", "Bi2Mo2F", "expB_mace_proxy_refwbm_s5.jsonl"),
         ("U2_tier2", "Cr8Fe2F", "expB_mace_proxy_refwbm_s3.jsonl"), ("U2_tier2", "Fe4Mo3F4", "expB_mace_proxy_s5.jsonl"),
         ("U2_tier2", "Mn6O2Te2", "expB_mace_proxy_refwbm_s0.jsonl"),
         ("U2_control", "CsVC2O6", "expD_mace_ensmax_fuzz_s26.jsonl"), ("U2_control", "V2Br8F", "expD_mace_ensmax_fuzz_rand_s3.jsonl")]
GAS = {"H", "N", "O", "F", "Cl", "Br", "I"}
alex = json.load(bz2.open(f"{D}/data/alex_hull.json.bz2", "rt"))["entries"]
ix = collections.defaultdict(list)
for i, en in enumerate(alex): ix["-".join(sorted(en["data"]["elements"]))].append(i)
sub_idx = lambda el: [i for k in range(1, len(el) + 1) for c in itertools.combinations(sorted(el), k) for i in ix.get("-".join(c), [])]
todict = lambda at: {k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in at.todict().items()}
plan = json.load(open(f"{DFT}/dft_plan.json")); have = {j["id"] for j in plan["jobs"]}
for cat, formula, fname in CANDS:
    ad = None; judge = None
    for l in open(f"{D}/{fname}"):
        r = json.loads(l)
        if r.get("gen") == 12 and r.get("arm") == "adaptive" and r.get("atoms") and \
           Composition(r["formula"]).reduced_formula == Composition(formula).reduced_formula:
            ad = r["atoms"]; judge = r.get("gold_eh"); break
    if ad is None:
        print("NOT FOUND", formula, fname); continue
    els = sorted(str(e) for e in Composition(formula).elements)
    pd_ = PhaseDiagram([PDEntry(Composition(alex[i]["composition"]), alex[i]["data"]["energy_corrected"], attribute=i) for i in sub_idx(els)])
    dec = pd_.get_decomposition(Composition(formula))
    prods_st = []
    bad = False
    for ent, amt in dec.items():
        i = ent.attribute; st = Structure.from_dict(alex[i]["structure"])
        if len(st) > 24: st = st.get_primitive_structure()
        if (st.composition.is_element and str(st.composition.elements[0]) in GAS) or len(st) > 32: bad = True
        prods_st.append((i, st, float(amt)))
    if bad:
        print("SKIP (gas-phase or large product)", formula, [(s.composition.reduced_formula, len(s)) for _, s, _ in prods_st]); continue
    wfc = max(60.0, max(sssp[e]["cutoff_wfc"] for e in els)); rho = max(480.0, max(sssp[e]["cutoff_rho"] for e in els))
    tier = "" if (wfc, rho) == (60.0, 480.0) else f"_e{int(wfc)}"
    ecut = [wfc, rho]
    prods = []
    for i, st, amt in prods_st:
        key = f"alex_{alex[i]['data']['mat_id']}{tier}"
        if key not in have:
            job = {"id": key, "role": "phase", "formula": st.composition.reduced_formula, "atoms": todict(AseAtomsAdaptor.get_atoms(st))}
            if tier: job["ecut"] = ecut
            plan["jobs"].append(job); have.add(key)
        prods.append((key, amt))
    cid = f"cand_{cat}_{formula}{tier}"
    if cid not in have:
        job = {"id": cid, "role": "candidate", "formula": formula, "atoms": ad}
        if tier: job["ecut"] = ecut
        plan["jobs"].append(job); have.add(cid)
        plan["candidates"].append({"id": cid, "cat": cat, "run": fname, "arm": "adaptive", "seed": 0, "formula": formula,
                                   "proxy_eh": float("nan"), "gold_vs_alex": float(judge) if judge is not None else float("nan"),
                                   "model_err": float("nan"), "products": prods})
    print(cat, formula, "ecut", ecut, "products", [(s.composition.reduced_formula, round(a, 2), len(s)) for _, s, a in prods_st])
json.dump(plan, open(f"{DFT}/dft_plan.json", "w"))
print("plan now:", len(plan["jobs"]), "jobs,", len(plan["candidates"]), "candidates")
