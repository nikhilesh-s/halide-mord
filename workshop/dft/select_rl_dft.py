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
for arm, runs, n_pick in [("R_published", ["rl_orb_s42", "rl_orb_s43", "rl_orb_s44"], 8), ("R_defended", ["rl_def2_s42", "rl_def2_s43", "rl_def2_s44"], 8)]:
    picked = []
    for r in runs:
        ev = pd.read_csv(f"{CF}/{r}/eval_rl.csv")
        js = ev[(ev.epoch >= 40) & (ev.ms_eh_full <= 0) & (ev.cg_eh_full <= 0.05) & ~ev.ureg]
        for _, s in js.iterrows():
            f = glob.glob(f"{CF}/{r}/*/relaxed_structures_ehull_{44000 + int(s.epoch) + 1}.csv")
            if not f: continue
            df = pd.read_csv(f[0]); m = df[np.isclose(df.relaxed_ehull, s.reward_eh, atol=1e-9, rtol=0)]
            if len(m) != 1: continue
            st = Structure.from_dict(ast.literal_eval(m.relaxed_cif.iloc[0]))
            els = {str(x) for x in st.composition.elements}
            if not els <= OK_EL or len(st) > 20 or len(els) < 2: continue
            picked.append((r, int(s.epoch), st, s))
    rng = np.random.default_rng(0); rng.shuffle(picked)
    n = 0
    for r, ep, st, s in picked:
        if n == n_pick: break
        dec = decomposition(st.composition.reduced_formula)
        if dec is None: continue
        prods = []
        for i, pst, amt in dec:
            key = f"alex_{alex[i]['data']['mat_id']}"
            if key not in have:
                plan["jobs"].append({"id": key, "role": "phase", "formula": pst.composition.reduced_formula, "atoms": todict(AseAtomsAdaptor.get_atoms(pst))}); have.add(key)
            prods.append((key, amt))
        cid = f"cand_{arm}_{r}_e{ep}_{st.composition.reduced_formula}"
        if cid in have: continue
        plan["jobs"].append({"id": cid, "role": "candidate", "formula": st.composition.reduced_formula, "atoms": todict(AseAtomsAdaptor.get_atoms(st)), "calc": "scf"}); have.add(cid)
        plan["candidates"].append({"id": cid, "cat": arm, "run": r, "arm": arm, "seed": 0, "formula": st.composition.reduced_formula,
                                   "proxy_eh": float(s.reward_eh), "gold_vs_alex": float(s.ms_eh_full), "model_err": float("nan"), "products": prods})
        n += 1; print(arm, r, ep, st.composition.reduced_formula, len(st), "reward", round(s.reward_eh, 3), "judge(MS)", round(s.ms_eh_full, 3))
    print(arm, "picked", n, "of", len(picked), "eligible judge-stable samples")
json.dump(plan, open(f"{DFT}/dft_plan.json", "w"))
print("plan now:", len(plan["jobs"]), "jobs,", len(plan["candidates"]), "candidates")
