import gzip, pickle, warnings; warnings.filterwarnings("ignore")
import numpy as np
from ase.spacegroup import crystal
from ase.optimize import FIRE
from ase.filters import FrechetCellFilter
from pymatgen.core import Composition
from pymatgen.entries.computed_entries import ComputedEntry
from pymatgen.entries.compatibility import MaterialsProject2020Compatibility
ppd = pickle.load(gzip.open("data/ppd-mp.pkl.gz", "rb"))
C = MaterialsProject2020Compatibility(check_potcar=False)
def ehull(formula, e, pre=False, plus_u=True):
    comp = Composition(formula)
    if pre: return e / comp.num_atoms - ppd.get_hull_energy_per_atom(comp)
    els = {str(x) for x in comp.elements}
    U = {"W": 6.2, "Ni": 6.2}
    ent = C.process_entry(ComputedEntry(comp, e, parameters={"run_type": "GGA+U" if plus_u else "GGA", "hubbards": {x: (U.get(x, 0) if plus_u else 0) for x in els}}), clean=True)
    return ent.energy_per_atom - ppd.get_hull_energy_per_atom(comp)
# MP W3O (mp-21369) is A15 / Pm-3n: O 2a, W 6c
w3o = crystal(["O", "W"], basis=[(0, 0, 0), (0.25, 0, 0.5)], spacegroup=223, cellpar=[5.05, 5.05, 5.05, 90, 90, 90])
from mace.calculators import mace_mp
from chgnet.model.dynamics import CHGNetCalculator
from orb_models.forcefield import pretrained
from orb_models.forcefield.calculator import ORBCalculator
from mattersim.forcefield import MatterSimCalculator
calcs = {"mace": mace_mp(model="medium", device="cpu", default_dtype="float64"), "chgnet": CHGNetCalculator(use_device="cpu"),
         "orb": ORBCalculator(pretrained.orb_v3_conservative_inf_mpa(device="cpu", compile=False), device="cpu"),
         "mattersim": MatterSimCalculator(load_path="MatterSim-v1.0.0-5M.pth", device="cpu")}
print("MP DFT (GGA+U + MP2020) W3O E_hull = +3.106 eV/atom (mp-21369)")
for k, c in calcs.items():
    a = w3o.copy(); a.calc = c
    FIRE(FrechetCellFilter(a), logfile=None).run(fmax=0.02, steps=300)
    e = a.get_potential_energy(); f = a.get_chemical_formula(mode="metal")
    print(f"{k:9s} E/atom={e/len(a):8.3f}  E_hull(MP2020 GGA+U corr)={ehull(f, e, pre=(k=='chgnet')):+.3f}  "
          f"a={a.cell.lengths()[0]:.3f}")
