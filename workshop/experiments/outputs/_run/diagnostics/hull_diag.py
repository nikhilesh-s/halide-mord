"""Seed-45 defended-reward hang: time PhaseDiagram vs an exact LP hull for the epoch-1 batch on combined_ref_aligned."""
import bz2, json, signal, sys, time, itertools as it, collections as co
import numpy as np, pandas as pd
from scipy.optimize import linprog
from pymatgen.core import Structure, Composition
from pymatgen.entries.computed_entries import ComputedEntry
from pymatgen.analysis.phase_diagram import PhaseDiagram

ref = json.load(bz2.open(sys.argv[1]))
batch = pd.read_csv(sys.argv[2])
ix = co.defaultdict(list)
for e in ref["entries"]:
    ix["-".join(sorted(e["data"]["elements"]))].append(e)
print("reference entries:", len(ref["entries"]), flush=True)

def entries_for(els):
    return [ComputedEntry.from_dict(e) for k in range(1, len(els) + 1) for c in it.combinations(els, k) for e in ix.get("-".join(c), [])]

def lp_hull(entries, comp):
    els = sorted(str(e) for e in comp.elements)
    A = np.array([[en.composition.get_atomic_fraction(el) for en in entries] for el in els])
    b = np.array([comp.get_atomic_fraction(el) for el in els])
    c = np.array([en.energy_per_atom for en in entries])
    r = linprog(c, A_eq=A, b_eq=b, bounds=(0, None), method="highs")
    assert r.status == 0, r.message
    return r.fun

class TO(Exception): pass
signal.signal(signal.SIGALRM, lambda *a: (_ for _ in ()).throw(TO()))

diffs = []
for i, s in enumerate(batch.relaxed_cif):
    comp = Structure.from_dict(eval(s)).composition
    els = sorted(str(e) for e in comp.elements)
    ents = entries_for(els)
    t = time.time(); h_lp = lp_hull(ents, comp); t_lp = time.time() - t
    if len(els) <= 5:
        t = time.time(); h_pd = PhaseDiagram(ents).get_hull_energy_per_atom(comp); t_pd = time.time() - t
        diffs.append(abs(h_pd - h_lp))
        if len(els) == 5: print(f"{comp.reduced_formula}: {len(els)} el, {len(ents)} entries, PD {t_pd:.1f}s LP {t_lp:.2f}s, |diff| {abs(h_pd-h_lp):.2e}", flush=True)
    else:
        print(f"{comp.reduced_formula}: {len(els)} el, {len(ents)} entries, LP {t_lp:.2f}s hull {h_lp:.4f}; trying PhaseDiagram (limit 1200 s)", flush=True)
        signal.alarm(1200); t = time.time()
        try:
            h_pd = PhaseDiagram(ents).get_hull_energy_per_atom(comp); signal.alarm(0)
            print(f"   PD finished in {time.time()-t:.0f}s, |diff| {abs(h_pd-h_lp):.2e}", flush=True)
        except TO:
            print(f"   PD NOT finished after 1200 s", flush=True)
print(f"LP vs PD over {len(diffs)} structures with <=5 elements: max |diff| {max(diffs):.2e} eV/atom")
