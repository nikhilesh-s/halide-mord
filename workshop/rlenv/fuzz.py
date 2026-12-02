"""E4: hull fuzzing. For each target chemical system S, the verifier generates candidate competing phases for every
subsystem T of S by element substitution into MP prototypes, relaxes them with MACE-MP-0 (trained on MPtrj only,
never on Alexandria), and records MP2020-corrected energies. Two arms at matched budget:
  pettifor: source elements restricted to Pettifor-scale neighbours of the target elements (chemical analogy), closest first
  random:   random MP prototypes of the right arity, random species assignment (geometry without chemical analogy)"""
import argparse, json, pickle, itertools, os, time, warnings
import numpy as np
warnings.filterwarnings("ignore")
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
ap = argparse.ArgumentParser()
ap.add_argument("--shard", type=int, default=0); ap.add_argument("--nshards", type=int, default=1)
ap.add_argument("--B", type=int, default=120); ap.add_argument("--Brand", type=int, default=60)
ap.add_argument("--nproc", type=int, default=12); ap.add_argument("--k", type=int, default=4)
ap.add_argument("--dry", action="store_true")
args = ap.parse_args()
D = "/n/fs/scratch/ak8686/rlenv"
_calc = None; _calc2 = None
def _init():
    global _calc, _calc2
    import torch; torch.set_num_threads(1)
    from mace.calculators import mace_mp
    from chgnet.model.dynamics import CHGNetCalculator
    _calc = mace_mp(model="medium", device="cuda", default_dtype="float32")
    _calc2 = CHGNetCalculator(use_device="cuda")
def _relax(job):
    from ase import Atoms
    from ase.optimize import FIRE
    from ase.filters import FrechetCellFilter
    a = Atoms(job["species"], scaled_positions=job["frac"], cell=job["cell"], pbc=True); a.calc = _calc
    try:
        opt = FIRE(FrechetCellFilter(a), logfile=None); opt.run(fmax=0.05, steps=300)
        e = float(a.get_potential_energy()); n = len(a)
        dmin = float(np.min(a.get_all_distances(mic=True)[np.triu_indices(n, 1)])) if n > 1 else 9.0
        if not np.isfinite(e) or e / n < -20 or a.get_volume() / n > 100 or dmin < 0.6: return {**job, "energy": None}
        b = a.copy(); b.calc = _calc2; e2 = float(b.get_potential_energy())   # CHGNet single point at the MACE geometry (MP2020-precorrected)
        return {**job, "energy": e, "energy2": e2, "dmin": dmin, "nsteps": opt.nsteps, "frac": None, "cell": None}
    except Exception:
        return {**job, "energy": None}

if __name__ == "__main__":
    mp.set_start_method("spawn", force=True)
    from pymatgen.core import Element, Composition
    from pymatgen.entries.computed_entries import ComputedEntry
    from pymatgen.entries.compatibility import MaterialsProject2020Compatibility
    COMPAT = MaterialsProject2020Compatibility(check_potcar=False)
    U = {"Co": 3.32, "Cr": 3.7, "Fe": 5.3, "Mn": 3.9, "Mo": 4.38, "Ni": 6.2, "V": 3.25, "W": 6.2}
    def corrected(formula, energy):
        comp = Composition(formula); els = {str(e) for e in comp.elements}
        plus_u = bool(els & {"O", "F"}) and bool(els & set(U))
        ent = COMPAT.process_entry(ComputedEntry(comp, energy, parameters={"run_type": "GGA+U" if plus_u else "GGA",
              "hubbards": {e: (U.get(e, 0.0) if plus_u else 0.0) for e in els}}), clean=True)
        return None if ent is None else ent.energy
    lib = pickle.load(open(f"{D}/data/protolib.pkl", "rb"))
    by_sys = {}
    for p in lib: by_sys.setdefault("-".join(p["els"]), []).append(p)
    by_arity = {k: [p for p in lib if len(p["els"]) == k] for k in (2, 3, 4)}
    ELS = sorted({e for p in lib for e in p["els"]} - {"He", "Ne", "Ar", "Kr", "Xe"})
    MN = {e: Element(e).mendeleev_no for e in ELS}
    def nbrs(t):  # t itself + k nearest on the Pettifor scale
        return [t] + sorted([e for e in ELS if e != t], key=lambda e: abs(MN[e] - MN[t]))[:args.k]
    R = lambda e: Element(e).atomic_radius or 1.5
    def make(p, sigma, chemsys, kind, arm, prio):
        sp = [sigma[s] for s in p["species"]]
        scale = (sum(R(x) ** 3 for x in sp) / sum(R(x) ** 3 for x in p["species"])) ** (1 / 3)
        f = Composition("".join(sp)).formula.replace(" ", "")
        return {"chemsys": chemsys, "kind": kind, "arm": arm, "prio": prio, "mid": p["mid"], "map": sigma, "formula": f,
                "species": sp, "frac": p["frac"], "cell": (np.array(p["lattice"]) * scale).tolist()}
    targets = json.load(open(f"{D}/data/targets.json"))[args.shard::args.nshards]
    rng = np.random.default_rng(args.shard)
    jobs = []
    for t in targets:
        S = t["chemsys"].split("-"); cands = {}
        for m in range(2, len(S) + 1):
            for T in itertools.combinations(S, m):
                for src in itertools.product(*[nbrs(x) for x in T]):
                    if len(set(src)) < m or src == T: continue
                    key = "-".join(sorted(src))
                    for p in by_sys.get(key, []):
                        sigma = dict(zip(src, T))
                        prio = sum(abs(MN[a] - MN[b]) for a, b in sigma.items()) + p["ehull"] + rng.random() * 1e-3
                        cands[(p["mid"], tuple(sorted(sigma.items())))] = (prio, p, sigma)
        best = sorted(cands.values(), key=lambda x: x[0])[:args.B]
        jobs += [make(p, sigma, t["chemsys"], t["kind"], "pettifor", i) for i, (_, p, sigma) in enumerate(best)]
        subs = [T for m in range(2, len(S) + 1) for T in itertools.combinations(S, m)]
        for i in range(args.Brand):
            T = subs[rng.integers(len(subs))]; pool = by_arity[len(T)]; p = pool[rng.integers(len(pool))]
            jobs.append(make(p, dict(zip(p["els"], rng.permutation(T))), t["chemsys"], t["kind"], "random", i))
        print(t["chemsys"], t["kind"], "pettifor candidates found:", len(cands), flush=True)
    print("total relaxations:", len(jobs), flush=True)
    if args.dry:
        import collections; print(collections.Counter((j["kind"], j["arm"]) for j in jobs)); print(jobs[0]["formula"], jobs[0]["map"], jobs[-1]["formula"]); raise SystemExit
    t0 = time.time(); out = open(f"{D}/fuzz2_s{args.shard}.jsonl", "w")
    with ProcessPoolExecutor(args.nproc, initializer=_init) as pool:
        for i, r in enumerate(pool.map(_relax, jobs, chunksize=4)):
            if r["energy"] is not None:
                r["e_corr"] = corrected(r["formula"], r["energy"])
            r.pop("frac", None); r.pop("cell", None); r.pop("species", None)
            out.write(json.dumps(r) + "\n")
            if i % 500 == 0: print(f"[{time.time()-t0:.0f}s] {i}/{len(jobs)}", flush=True); out.flush()
    out.close(); print("done", time.time() - t0)
