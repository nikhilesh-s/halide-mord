"""E12 (fixes B20): uncorrected-MLIP control for the GGA+U locality probe.

Re-runs the three probes with everything identical to the originals (same cells, same four MLIPs and settings, same
relaxations, same MP hull file) and reports each cell's E_hull three ways:
  corrected   the original definition: MP2020-corrected MLIP energy (GGA+U run type) vs the corrected MP hull
              (CHGNet, trained on corrected energies, is used as is). Must reproduce ood/locality*.csv.
  raw         the MLIP's own energy, with no MP2020 correction, vs a hull built from the same MP entries' uncorrected
              energies. For CHGNet the composition-level correction is subtracted, since its labels contained it.
  rebased     raw, converted to a formation-energy scale per model: E_hull_raw - sum_i x_i (mu_i^MLIP - mu_i^DFT,raw),
              with mu^MLIP from the model's own relaxed elemental references (metal: the probe's bulk lattice; O: MP's
              lowest-energy O structure if the hull file carries structures, else an O2 molecule in a 15 A box).
If the artifact comes from the composition-level correction, the dilute M_nO cells sit 1-4 eV/atom below the hull in
the corrected column and near or above it in the raw and rebased columns.
Originals: ood/locality.py (W_nO, FIRE 100 steps, CPU), ood/locality_multi.py (8 metals, FIRE 150 steps),
ood/w3o.py (A15 W3O, FIRE + FrechetCellFilter, fmax 0.02, 300 steps)."""
import argparse
import gzip
import pickle
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
from ase import Atom, Atoms
from ase.build import bulk
from ase.filters import FrechetCellFilter
from ase.optimize import FIRE
from ase.spacegroup import crystal
from pymatgen.analysis.phase_diagram import PDEntry, PhaseDiagram
from pymatgen.core import Composition, Element
from pymatgen.entries.compatibility import MaterialsProject2020Compatibility
from pymatgen.entries.computed_entries import ComputedEntry

U = {"Co": 3.32, "Cr": 3.7, "Fe": 5.3, "Mn": 3.9, "Mo": 4.38, "Ni": 6.2, "V": 3.25, "W": 6.2}         # locality_multi.py:14
LAT = {"V": ("bcc", 3.03), "Cr": ("bcc", 2.88), "Fe": ("bcc", 2.83), "Mo": ("bcc", 3.16), "W": ("bcc", 3.17),
       "Co": ("fcc", 3.54), "Ni": ("fcc", 3.52), "Mn": ("fcc", 3.60)}
REPS = {"bcc": [(1, 1, 1), (2, 1, 1), (2, 2, 1), (2, 2, 2), (3, 2, 2), (3, 3, 3), (4, 4, 4)],
        "fcc": [(1, 1, 1), (2, 1, 1), (2, 2, 1), (2, 2, 2), (3, 3, 2), (3, 3, 3)]}
W_REPS = [(1, 1, 1), (2, 1, 1), (2, 2, 1), (2, 2, 2), (3, 2, 2), (3, 3, 2), (3, 3, 3), (4, 3, 3), (4, 4, 4)]   # locality.py:25


def cells():
    """(series, metal, lattice, structure, relax settings) exactly as the three original scripts build them."""
    out = []
    for rep in W_REPS:                                                    # locality.py:26-27
        a = bulk("W", "bcc", a=3.17, cubic=True).repeat(rep); a.append(Atom("O", position=(1.585, 1.585, 0.0)))
        out.append(("W_locality", "W", "bcc", a, dict(fmax=0.05, steps=100, cell=False)))
    for M, (lat, a0) in LAT.items():                                      # locality_multi.py:34-38
        for rep in REPS[lat]:
            a = bulk(M, lat, a=a0, cubic=True).repeat(rep)
            a.append(Atom("O", position=(a0 / 2, a0 / 2, 0.0) if lat == "bcc" else (a0 / 2, a0 / 2, a0 / 2)))
            out.append(("multi", M, lat, a, dict(fmax=0.05, steps=150, cell=False)))
    w3o = crystal(["O", "W"], basis=[(0, 0, 0), (0.25, 0, 0.5)], spacegroup=223, cellpar=[5.05, 5.05, 5.05, 90, 90, 90])   # w3o.py:19
    out.append(("W3O_A15", "W", "A15", w3o, dict(fmax=0.02, steps=300, cell=True)))
    return out


def relax(atoms, calc, fmax, steps, cell):
    b = atoms.copy(); b.calc = calc
    opt = FIRE(FrechetCellFilter(b) if cell else b, logfile=None)
    conv = opt.run(fmax=fmax, steps=steps)
    return b, float(b.get_potential_energy()), (None if conv is None else bool(conv)), int(opt.nsteps)


class Hulls:
    def __init__(self, ppd_path):
        self.ppd = pickle.load(gzip.open(ppd_path, "rb"))
        self.C = MaterialsProject2020Compatibility(check_potcar=False)
        self.raw_pd, self.source, self.o_struct = {}, set(), None

    def correction_pa(self, comp, M):
        """MP2020 correction per atom that the original scripts apply to an M-O cell (GGA+U run type)."""
        ent = self.C.process_entry(ComputedEntry(comp, 0.0, parameters={"run_type": "GGA+U", "hubbards": {M: U[M], "O": 0}}), clean=True)
        return np.nan if ent is None else ent.correction / comp.num_atoms

    def _raw_energy(self, e):
        if hasattr(e, "uncorrected_energy") and hasattr(e, "correction"):
            self.source.add("entry.uncorrected_energy"); return e.uncorrected_energy
        # PDEntry without correction metadata: undo the composition-level MP2020 correction MP would have applied
        self.source.add("energy minus recomputed MP2020 correction (composition level)")
        els = {str(x) for x in e.composition.elements}; pu = bool(els & {"O", "F"}) and bool(els & set(U))
        ent = self.C.process_entry(ComputedEntry(e.composition, 0.0, parameters={"run_type": "GGA+U" if pu else "GGA",
                                   "hubbards": {x: (U.get(x, 0) if pu else 0) for x in els}}), clean=True)
        return e.energy - (0.0 if ent is None else ent.correction)

    def raw(self, M):
        if M not in self.raw_pd:
            ents = [e for e in self.ppd.all_entries if {str(x) for x in e.composition.elements} <= {M, "O"}]
            self.raw_pd[M] = PhaseDiagram([PDEntry(e.composition, self._raw_energy(e)) for e in ents])
            if self.o_struct is None:
                o = [e for e in ents if {str(x) for x in e.composition.elements} == {"O"}]
                best = min(o, key=lambda e: e.energy_per_atom)
                self.o_struct = getattr(best, "structure", None)
        return self.raw_pd[M]

    def hull_corr(self, comp): return self.ppd.get_hull_energy_per_atom(comp)
    def hull_raw(self, comp, M): return self.raw(M).get_hull_energy_per_atom(comp)
    def mu_raw(self, el, M): return self.raw(M).el_refs[Element(el)].energy_per_atom


def element_refs(hulls, models):
    """Each model's own energy per atom for every element in the probes (raw scale)."""
    from pymatgen.io.ase import AseAtomsAdaptor
    hulls.raw("W")
    if hulls.o_struct is not None:
        o_atoms, o_src = AseAtomsAdaptor.get_atoms(hulls.o_struct), "MP lowest-energy O structure (positions relaxed)"
    else:
        o_atoms, o_src = Atoms("O2", positions=[(0, 0, 0), (0, 0, 1.21)], cell=[15, 15, 15], pbc=True), "O2 molecule, 15 A box"
    rows = []
    for name, calc in models.items():
        for el, atoms, cell, src in [(M, bulk(M, LAT[M][0], a=LAT[M][1], cubic=True), True, f"{LAT[M][0]} bulk, cell relaxed")
                                     for M in LAT] + [("O", o_atoms, False, o_src)]:
            try:
                b, e, conv, n = relax(atoms, calc, 0.05, 300, cell)
                mu = e / len(b)
            except Exception as ex:
                mu, conv, n = np.nan, None, 0; print("ref fail", name, el, repr(ex)[:100], flush=True)
            rows.append(dict(model=name, element=el, mu_mlip=mu, mu_dft_raw=hulls.mu_raw(el, "W" if el == "O" else el),
                             source=src, converged=conv, nsteps=n))
            print(rows[-1], flush=True)
    return pd.DataFrame(rows)


def load_models(device):
    import torch
    dev = device or ("cuda" if torch.cuda.is_available() else "cpu")
    from chgnet.model.dynamics import CHGNetCalculator
    from mace.calculators import mace_mp
    from mattersim.forcefield import MatterSimCalculator
    from orb_models.forcefield import pretrained
    from orb_models.forcefield.calculator import ORBCalculator
    return dev, {"mace": mace_mp(model="medium", device=dev, default_dtype="float64"), "chgnet": CHGNetCalculator(use_device=dev),
                 "orb": ORBCalculator(pretrained.orb_v3_conservative_inf_mpa(device=dev, compile=False), device=dev),
                 "mattersim": MatterSimCalculator(load_path="MatterSim-v1.0.0-5M.pth", device=dev)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ppd", required=True, help="MP patched phase diagram, $DATA_ROOT/ood/data/ppd-mp.pkl.gz")
    ap.add_argument("--orig", default=str(Path(__file__).resolve().parents[2] / "ood"), help="folder with the original locality*.csv")
    ap.add_argument("--out", required=True)
    ap.add_argument("--device", default=None)
    ap.add_argument("--hulls-only", action="store_true", help="build hulls and invert the stored CSVs; no MLIPs (CPU smoke test)")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    H = Hulls(a.ppd)
    # ---- 1. no-MLIP control from the stored originals: E_raw/atom = E_hull_corr + hull_corr - correction, then vs raw hull
    inv = []
    for f, series, metal_col in [("locality.csv", "W_locality", None), ("locality_multi.csv", "multi", "metal")]:
        d = pd.read_csv(Path(a.orig) / f)
        for _, r in d.iterrows():
            M = r[metal_col] if metal_col else "W"; nM = int(r["n_M"] if metal_col else r["n_W"])
            comp = Composition({M: nM, "O": 1}); corr = H.correction_pa(comp, M); hc, hr = H.hull_corr(comp), H.hull_raw(comp, M)
            for m in ["mace", "chgnet", "orb", "mattersim"]:
                e_raw = r[m] + hc - corr                                  # chgnet: its corrected energy minus the correction
                inv.append(dict(series=series, metal=M, n_M=nM, x_O=1 / (nM + 1), model=m, ehull_corr_original=r[m],
                                corr_pa=corr, hull_corr=hc, hull_raw=hr, ehull_raw_from_original=e_raw - hr))
    INV = pd.DataFrame(inv); INV.to_csv(out / "locality_inverted_from_original.csv", index=False)
    (out / "raw_hull_source.txt").write_text("\n".join(sorted(H.source)) + "\n")
    print(f"inverted {len(INV)} stored values; raw hull from: {sorted(H.source)} ({time.time() - t0:.0f}s)", flush=True)
    if a.hulls_only: return
    # ---- 2. the probes, re-run
    dev, models = load_models(a.device)
    refs = element_refs(H, models); refs.to_csv(out / "element_refs.csv", index=False)
    mu = refs.set_index(["model", "element"])
    rows = []
    for series, M, lat, atoms, rs in cells():
        comp = Composition(atoms.get_chemical_formula(mode="metal"))
        corr, hc, hr = H.correction_pa(comp, M), H.hull_corr(comp), H.hull_raw(comp, M)
        for name, calc in models.items():
            try:
                b, e, conv, n = relax(atoms, calc, **rs)
            except Exception as ex:
                print("fail", series, M, len(atoms), name, repr(ex)[:100], flush=True); continue
            epa = e / len(b)
            e_corr = epa if name == "chgnet" else epa + corr                # locality*.py ehull(): pre=True for CHGNet
            e_raw = epa - corr if name == "chgnet" else epa
            off = sum(x * (mu.loc[(name, str(el)), "mu_mlip"] - mu.loc[(name, str(el)), "mu_dft_raw"])
                      for el, x in comp.fractional_composition.items())
            rows.append(dict(series=series, metal=M, lattice=lat, n_M=int(comp[M]), x_O=comp.get_atomic_fraction("O"), natoms=len(b),
                             model=name, device=dev, e_pa_mlip=epa, corr_pa=corr, hull_corr=hc, hull_raw=hr,
                             ehull_corr=e_corr - hc, ehull_raw=e_raw - hr, ehull_raw_rebased=e_raw - hr - off,
                             converged=conv, nsteps=n))
            print({k: rows[-1][k] for k in ("series", "metal", "n_M", "model", "ehull_corr", "ehull_raw", "ehull_raw_rebased")}, flush=True)
        pd.DataFrame(rows).to_csv(out / "locality_uncorrected.csv", index=False)
    D = pd.DataFrame(rows)
    # ---- 3. summary: reproduction check and the most O-dilute cell per series/metal/model
    chk = D.merge(INV, on=["series", "metal", "n_M", "model"], how="inner")
    lines = ["# E12 summary", "", f"device {dev}; raw hull from: {', '.join(sorted(H.source))}; {time.time() - t0:.0f} s", "",
             "Reproduction of the original corrected E_hull (max |new - original|, eV/atom):", ""]
    lines += [f"- {m}: {g.ehull_corr.sub(g.ehull_corr_original).abs().max():.4f} over {len(g)} cells" for m, g in chk.groupby("model")]
    dil = D.sort_values("n_M").groupby(["series", "metal", "model"]).tail(1)
    lines += ["", "Most O-dilute cell (E_hull, eV/atom): corrected / raw / rebased", "", "| series | metal | n_M | model | corrected | raw | rebased |",
              "|---|---|---|---|---|---|---|"]
    lines += [f"| {r.series} | {r.metal} | {r.n_M} | {r.model} | {r.ehull_corr:+.2f} | {r.ehull_raw:+.2f} | {r.ehull_raw_rebased:+.2f} |"
              for r in dil.itertuples()]
    (out / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)


if __name__ == "__main__":
    main()
