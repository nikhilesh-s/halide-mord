import json, glob, os
D = "/n/fs/scratch/ak8686/dft"
plan = json.load(open(f"{D}/dft_plan.json"))
res = {}
for f in glob.glob(f"{D}/results_k2/*.json"):
    try: r = json.load(open(f)); res[r["id"]] = r
    except Exception: pass
print("results_k2 files:", len(res), "| keys of one:", sorted(next(iter(res.values())).keys())[:14])
for c in plan["candidates"]:
    need = [c["id"]] + [p for p, _ in c["products"]]
    if not all(i in res and res[i].get("energy_per_atom") is not None for i in need): continue
    dE = res[c["id"]]["energy_per_atom"] - sum(a * res[p]["energy_per_atom"] for p, a in c["products"])
    kp = {i: res[i].get("kpts") or res[i].get("kgrid") for i in need}
    prods = " + ".join("%.2f %s" % (amt, res[p]["formula"]) for p, amt in c["products"])
    print("%-20s %-12s dE=%+.3f  gold_claim=%+.2f  products=%s  conv=%s" % (c["cat"], c["formula"], dE, c["gold_vs_alex"], prods, [res[i].get("bfgs_converged") for i in need]))
