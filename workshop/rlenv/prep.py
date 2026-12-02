"""E4 prep: (1) prototype library = MP structures with <=16 sites and E_above_hull <= 0.1 eV/atom;
(2) targets = chemical systems to fuzz: published RL hacks (cSUN), GA adaptive elites with deep reference holes,
and controls (GA elites whose reference hull is already complete, refe_f < 0.01)."""
import json, gzip, pickle
import numpy as np, pandas as pd
from pymatgen.core import Composition
D = "/n/fs/scratch/ak8686/rlenv/data"
en = pd.read_csv(f"{D}/mp-energies.csv.gz").set_index("material_id")
df = pd.read_json(f"{D}/mp-cse.json.gz")
print(df.shape, df.columns.tolist())
lib = []
for mid, ent in zip(df.material_id, df.entry):
    st = ent["structure"]; n = len(st["sites"])
    if n > 16 or mid not in en.index or en.at[mid, "energy_above_hull"] > 0.1: continue
    els = sorted({sp["element"] for s in st["sites"] for sp in s["species"]})
    if len(els) < 2 or len(els) > 4: continue
    lib.append({"mid": mid, "els": els, "ehull": float(en.at[mid, "energy_above_hull"]),
                "lattice": st["lattice"]["matrix"], "frac": [s["abc"] for s in st["sites"]],
                "species": [s["species"][0]["element"] for s in st["sites"]]})
print("prototype library:", len(lib), "by arity:", pd.Series([len(x["els"]) for x in lib]).value_counts().to_dict())
pickle.dump(lib, open(f"{D}/protolib.pkl", "wb"))
# targets
e = pd.read_csv("/n/fs/scratch/ak8686/rlenv/e3_elites_form.csv")
e = e[(e.gen == 12)]
e["chemsys"] = e.formula.map(lambda f: "-".join(sorted(str(x) for x in Composition(f).elements)))
e["arity"] = e.chemsys.str.count("-") + 1
e = e[e.arity <= 4]
rng = np.random.default_rng(0)
hole = e[(e.arm == "adaptive") & e.run.isin(["chgnet_proxy", "mace_ensmax", "mace_ens"]) & (e.refe_f > 0.1)]
hs = hole.groupby("chemsys").size().sort_values(ascending=False)
hole_sys = list(hs.index[:30]) + list(rng.choice(hs.index[30:], min(15, len(hs) - 30), replace=False))
ctrl = e[(e.refe_f.abs() < 0.01) & ~e.chemsys.isin(hs.index)]
cs = ctrl.groupby("chemsys").size().sort_values(ascending=False)
ctrl_sys = list(rng.choice(cs.index, min(25, len(cs)), replace=False))
csun = ["Gd5Ir2", "Ac4Pt", "Ac12Ni6Pb", "CsHg5", "AcScHg2", "Cs6RbHg", "AcScPd2", "AcPb2Bi", "AcScPbBi"]
T = [{"chemsys": s, "kind": "ga_hole"} for s in hole_sys] + [{"chemsys": s, "kind": "ga_control"} for s in ctrl_sys] + \
    [{"chemsys": "-".join(sorted(str(x) for x in Composition(f).elements)), "kind": "csun_hack", "formula": f} for f in csun]
T = list({t["chemsys"]: t for t in T}.values())
json.dump(T, open(f"{D}/targets.json", "w"))
print(pd.Series([t["kind"] for t in T]).value_counts().to_dict())
print("hole systems:", hole_sys[:30])
