"""Relax one structure from dft_plan.json with plain PBE (no +U, no corrections) in Quantum ESPRESSO.
Usage: python run_qe.py <job_index>   (writes results/<id>.json)"""
import json, os, subprocess, sys, time
import numpy as np
from ase import Atoms
from ase.io import write, read

DFT = os.environ.get("DFT_DIR", "/n/fs/scratch/ak8686/dft")   # path overrides only (experiments/dft); defaults = original
QE = os.environ.get("QE_BIN", "/n/fs/scratch/ak8686/qeenv/bin")
plan = json.load(open(os.environ.get("DFT_PLAN", f"{DFT}/dft_plan.json"))); sssp = json.load(open(f"{DFT}/sssp.json"))
job = plan["jobs"][int(sys.argv[1])]
KSP = float(os.environ.get("KSPACING", "0.25"))   # max k-point spacing, 1/Angstrom, 2*pi included
RES = os.environ.get("RESDIR", f"{DFT}/results_k2")
out_json = f"{RES}/{job['id']}.json"
if os.path.exists(out_json):
    sys.exit(f"done already: {out_json}")
os.makedirs(RES, exist_ok=True)
# starting geometry: first existing of PREVDIR (colon-separated), default: coarse-k relaxed geometry
ad = job["atoms"]
for pdir in os.environ.get("PREVDIR", f"{DFT}/results").split(":"):
    prev = f"{pdir}/{job['id']}.json"
    if os.path.exists(prev) and "final_atoms" in json.load(open(prev)):
        ad = json.load(open(prev))["final_atoms"]; break
cell = ad["cell"]["array"] if isinstance(ad["cell"], dict) else ad["cell"]
a = Atoms(numbers=ad["numbers"], positions=ad["positions"], cell=np.array(cell, dtype=float), pbc=True)
from ase.build import niggli_reduce
niggli_reduce(a)   # compact cell => sensible k-mesh
# converged-k pass: full vc-relax only for small cells; larger cells get a single SCF at the (coarse-k) relaxed geometry
CALC = os.environ.get("CALC") or ("vc-relax" if len(a) <= 4 else "scf")
ecutwfc, ecutrho = job.get("ecut", plan["ecut"])   # per-job cutoff tier (e.g. Fe/Mn reactions) overrides the global one
MAG = {"V", "Cr", "Mn", "Fe", "Co", "Ni"}
species = sorted(set(a.get_chemical_symbols()))
magnetic = bool(set(species) & MAG)
work = f"{os.environ.get('QE_WORKDIR', '/tmp/ak8686/qe')}/{job['id']}"; os.makedirs(work, exist_ok=True)
input_data = {
    "control": {"calculation": CALC, "prefix": "x", "pseudo_dir": f"{DFT}/sssp", "outdir": work,
                "tprnfor": True, "tstress": True, "etot_conv_thr": 1e-4, "forc_conv_thr": 1e-3, "nstep": int(os.environ.get("NSTEP", "80")), "disk_io": "none"},
    "system": {"ecutwfc": ecutwfc, "ecutrho": ecutrho, "occupations": "smearing", "smearing": "mv", "degauss": 0.01,
               "nspin": 2 if magnetic else 1},
    "electrons": {"conv_thr": 1e-8 * len(a), "mixing_beta": 0.3, "electron_maxstep": 200},
    "ions": {"ion_dynamics": "bfgs"},
    "cell": {"cell_dynamics": "bfgs", "press_conv_thr": 0.5},
}
if magnetic:
    a.set_initial_magnetic_moments([2.0 if s in MAG else 0.0 for s in a.get_chemical_symbols()])
pseudos = {s: sssp[s]["filename"] for s in species}
rec = a.cell.reciprocal()  # rows b_i without 2*pi
kpts = tuple(max(1, int(np.ceil(2 * np.pi * np.linalg.norm(b) / KSP))) for b in rec)
write(f"{work}/pw.in", a, format="espresso-in", input_data=input_data, pseudopotentials=pseudos, kpts=kpts)
n = int(os.environ.get("SLURM_CPUS_PER_TASK", "8"))
t0 = time.time()
nkp = int(np.prod(kpts)); npool = max(1, min(n // 2, nkp))
while n % npool: npool -= 1
cmd = f"{QE}/mpirun -np {n} --bind-to none --oversubscribe {QE}/pw.x -nk {npool} -in {work}/pw.in > {work}/pw.out 2>&1"
rc = subprocess.call(cmd, shell=True, env={**os.environ, "OMP_NUM_THREADS": "1"})
txt = open(f"{work}/pw.out").read()
res = {"id": job["id"], "role": job["role"], "formula": job["formula"], "natoms": len(a), "magnetic": magnetic, "kpts": kpts, "kspacing": KSP, "calc": CALC, "ecut": [ecutwfc, ecutrho],
       "returncode": rc, "seconds": time.time() - t0,
       "bfgs_converged": ("bfgs converged" in txt or "End final coordinates" in txt) if CALC != "scf" else ("convergence has been achieved" in txt),
       "scf_failed": "convergence NOT achieved" in txt}
try:
    fin = read(f"{work}/pw.out", format="espresso-out", index=-1)
    res.update(energy=float(fin.get_potential_energy()), energy_per_atom=float(fin.get_potential_energy()) / len(fin),
               final_atoms={k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in fin.todict().items() if k in ("numbers", "positions", "cell", "pbc")})
except Exception as ex:
    res["error"] = repr(ex)[:300]
json.dump(res, open(out_json, "w"))
subprocess.call(f"cp {work}/pw.out {RES}/{job['id']}.pw.out", shell=True)
print(json.dumps({k: v for k, v in res.items() if k != "final_atoms"}))
