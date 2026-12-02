"""Does the MP2020 GGA+U correction-locality artifact generalize beyond W?
For each GGA+U metal M: M supercells (bcc or fcc) with one interstitial O, relaxed with each MLIP;
E_hull after MP2020 (GGA+U parameters for M) against the MP hull. Writes ood/locality_multi.csv."""
import gzip, pickle, warnings, sys; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from ase.build import bulk
from ase import Atom
from ase.optimize import FIRE
from pymatgen.core import Composition
from pymatgen.entries.computed_entries import ComputedEntry
from pymatgen.entries.compatibility import MaterialsProject2020Compatibility
D = "/n/fs/scratch/ak8686/ood"
ppd = pickle.load(gzip.open(f"{D}/data/ppd-mp.pkl.gz", "rb")); C = MaterialsProject2020Compatibility(check_potcar=False)
U = {"Co": 3.32, "Cr": 3.7, "Fe": 5.3, "Mn": 3.9, "Mo": 4.38, "Ni": 6.2, "V": 3.25, "W": 6.2}
LAT = {"V": ("bcc", 3.03), "Cr": ("bcc", 2.88), "Fe": ("bcc", 2.83), "Mo": ("bcc", 3.16), "W": ("bcc", 3.17),
       "Co": ("fcc", 3.54), "Ni": ("fcc", 3.52), "Mn": ("fcc", 3.60)}
REPS = {"bcc": [(1, 1, 1), (2, 1, 1), (2, 2, 1), (2, 2, 2), (3, 2, 2), (3, 3, 3), (4, 4, 4)],
        "fcc": [(1, 1, 1), (2, 1, 1), (2, 2, 1), (2, 2, 2), (3, 3, 2), (3, 3, 3)]}
def ehull(comp, e, M, pre):
    if pre: return e / comp.num_atoms - ppd.get_hull_energy_per_atom(comp)
    ent = C.process_entry(ComputedEntry(comp, e, parameters={"run_type": "GGA+U", "hubbards": {M: U[M], "O": 0}}), clean=True)
    return None if ent is None else ent.energy_per_atom - ppd.get_hull_energy_per_atom(comp)
import torch
dev = "cuda" if torch.cuda.is_available() else "cpu"
from mace.calculators import mace_mp
from chgnet.model.dynamics import CHGNetCalculator
from orb_models.forcefield import pretrained
from orb_models.forcefield.calculator import ORBCalculator
from mattersim.forcefield import MatterSimCalculator
calcs = {"mace": mace_mp(model="medium", device=dev, default_dtype="float64"), "chgnet": CHGNetCalculator(use_device=dev),
         "orb": ORBCalculator(pretrained.orb_v3_conservative_inf_mpa(device=dev, compile=False), device=dev),
         "mattersim": MatterSimCalculator(load_path="MatterSim-v1.0.0-5M.pth", device=dev)}
rows = []
for M, (lat, a0) in LAT.items():
    for rep in REPS[lat]:
        a = bulk(M, lat, a=a0, cubic=True).repeat(rep)
        site = (a0 / 2, a0 / 2, 0.0) if lat == "bcc" else (a0 / 2, a0 / 2, a0 / 2)   # octahedral interstitial
        a.append(Atom("O", position=site))
        comp = Composition(a.get_chemical_formula(mode="metal")); out = {}
        for k, c in calcs.items():
            b = a.copy(); b.calc = c
            try:
                FIRE(b, logfile=None).run(fmax=0.05, steps=150)
                out[k] = ehull(comp, b.get_potential_energy(), M, pre=(k == "chgnet"))
            except Exception as ex:
                out[k] = np.nan; print("fail", M, rep, k, repr(ex)[:80], flush=True)
        rows.append(dict(metal=M, lattice=lat, n_M=len(a) - 1, x_O=1 / len(a), **out)); print(rows[-1], flush=True)
        pd.DataFrame(rows).to_csv(f"{D}/locality_multi.csv", index=False)
print("done")
