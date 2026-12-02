"""Combined reference (Alexandria hull + MP + WBM), MP2020-corrected energies, in CrystalFormer ref_data format."""
import bz2, gzip, json, pickle
import pandas as pd
from pymatgen.core import Composition
D = "/n/fs/scratch/ak8686/ood"
out = []
def add(comp, e_corr):
    c = Composition(comp)
    out.append({"@module": "pymatgen.entries.computed_entries", "@class": "ComputedEntry", "energy": float(e_corr),
                "composition": {str(k): float(v) for k, v in c.items()}, "correction": 0.0,
                "data": {"elements": sorted(str(x) for x in c.elements)}})
alex = pd.read_parquet(f"{D}/data/alex_hull.parquet")
for f, e in zip(alex.formula, alex.energy_corrected): add(f, e)
ppd = pickle.load(gzip.open(f"{D}/data/ppd-mp.pkl.gz", "rb"))
for e in ppd.all_entries: add(e.composition, e.energy)
s = pd.read_csv(f"{D}/data/wbm-summary.csv.gz"); s = s[s.uncorrected_energy.notna() & s.e_correction_per_atom_mp2020.notna()]
for f, u, c, n in zip(s.formula, s.uncorrected_energy, s.e_correction_per_atom_mp2020, s.n_sites): add(f, u + c * n)
json.dump({"entries": out}, bz2.open("combined_ref.json.bz2", "wt"))
print("entries:", len(out))
