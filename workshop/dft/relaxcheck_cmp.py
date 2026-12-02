import json, glob
D = "/n/fs/scratch/ak8686/dft"
p = json.load(open(f"{D}/dft_plan.json")); R = {json.load(open(f))["id"]: json.load(open(f)) for f in glob.glob(f"{D}/results_k2/*.json")}
for f in glob.glob(f"{D}/results_k2_relax/*.json"):
    rr = json.load(open(f)); cid = rr["id"]; c = [c for c in p["candidates"] if c["id"] == cid][0]
    prod = sum(a * R[q]["energy_per_atom"] for q, a in c["products"])
    e_scf, e_rel = R[cid]["energy_per_atom"], rr["energy_per_atom"]
    print(f"{c['formula']}: dE SCF@coarse-geom = {e_scf - prod:+.4f}; dE full vc-relax = {e_rel - prod:+.4f}; "
          f"relaxation lowered E by {1000 * (e_scf - e_rel):.1f} meV/atom; converged={rr['bfgs_converged']}; {rr['seconds']/3600:.1f} h")
