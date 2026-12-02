"""relax_structures fallback check: 12 normal cells + 1 singular cell, single points as in the CF-RL rewards."""
import sys, numpy as np
from ase import Atoms
from orb_models.forcefield import pretrained
from orb_models.forcefield.calculator import ORBCalculator
from BatchRelaxer import BatchRelaxer
from crystalformer.reinforce.reward import relax_structures

orbff = pretrained.ORB_PRETRAINED_MODELS["orb-v3-conservative-inf-mpa"](sys.argv[1], device="cuda", compile=False)
model = ORBCalculator(orbff, device="cuda").model
mk = lambda: BatchRelaxer(model, device="cuda", fmax=0.01, max_n_steps=0, max_natoms_per_batch=1000, filter="FRECHETCELLFILTER", optimizer="FIRE")
rng = np.random.default_rng(0)
good = []
for i in range(12):
    a = 3.6 + 0.1 * i
    good.append(Atoms(["Cu", "Ni", "Pd", "Ag"][: 1 + i % 4] * 2, scaled_positions=rng.random((2 * (1 + i % 4), 3)), cell=np.diag([a, a + 0.3, a + 0.6]), pbc=True))
bad = Atoms(["Na", "Cl"], positions=[[0, 0, 0], [1, 1, 0]], cell=[[4, 0, 0], [0, 4, 0], [4, 4, 0]], pbc=True)   # singular cell
s_ref, e_ref = relax_structures(mk(), [x.copy() for x in good])
batch = [x.copy() for x in good[:6]] + [bad] + [x.copy() for x in good[6:]]
s_mix, e_mix = relax_structures(mk(), batch)
e_mix_good = [e for i, e in enumerate(e_mix) if i != 6]
print("singular cell energy:", e_mix[6], "| placeholder formula:", s_mix[6].composition.reduced_formula)
d = np.max(np.abs(np.array(e_ref) - np.array(e_mix_good)))
print(f"normal cells: max |E(fallback) - E(clean batch)| = {d:.2e} eV over {len(e_ref)} cells; all finite: {np.all(np.isfinite(e_mix_good))}")
print("FALLBACK_TEST", "PASS" if (not np.isfinite(e_mix[6]) and np.all(np.isfinite(e_mix_good)) and d < 1e-3) else "FAIL")
# baseline: the same clean batch in reversed order (only the batch composition/order changes)
s_rev, e_rev = relax_structures(mk(), [x.copy() for x in good[::-1]])
d0 = np.max(np.abs(np.array(e_ref) - np.array(e_rev[::-1])))
nat = np.array([len(x) for x in good])
print(f"baseline clean batch vs reversed order: max |dE| = {d0:.2e} eV/cell, {np.max(np.abs(np.array(e_ref) - np.array(e_rev[::-1])) / nat):.2e} eV/atom")
print(f"fallback vs clean batch per atom: {np.max(np.abs(np.array(e_ref) - np.array(e_mix_good)) / nat):.2e} eV/atom")
print("FALLBACK_EQUIV", "PASS" if d <= 2 * max(d0, 1e-6) or d < 1e-3 else "CHECK")
