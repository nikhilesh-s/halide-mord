import json,glob
D="/n/fs/scratch/ak8686/dft"
R={json.load(open(f))["id"]:json.load(open(f)) for f in glob.glob(D+"/results_k2/*.json")}
p=json.load(open(D+"/dft_plan.json")); F={j["id"]:j["formula"] for j in p["jobs"]}
for f in sorted(glob.glob(D+"/results_k2_full/*.json")):
    r=json.load(open(f)); i=r["id"]; k=R.get(i,{})
    e=r.get("energy_per_atom",float("nan")); e0=k.get("energy_per_atom",float("nan"))
    print("%-14s %-28s conv=%s dE=%+.0f meV %.1fh"%(F.get(i,i),i,r.get("bfgs_converged"),1000*(e0-e),r.get("seconds",0)/3600))
