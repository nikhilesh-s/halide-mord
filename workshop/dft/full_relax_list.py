import json, glob
D = "/n/fs/scratch/ak8686/dft"
p = json.load(open(f"{D}/dft_plan.json")); J = {j["id"]: (i, j) for i, j in enumerate(p["jobs"])}
need = []
for c in p["candidates"]:
    if c["cat"].startswith(("A_", "B_", "U2_")):
        for q in [c["id"]] + [q for q, _ in c["products"]]:
            i, j = J[q]
            if (q == c["id"] or len(j["atoms"]["numbers"]) > 4) and i not in need: need.append(i)
# big-cutoff-tier and big cells last
need.sort(key=lambda i: (bool(p["jobs"][i].get("ecut")), len(p["jobs"][i]["atoms"]["numbers"])))
print(" ".join(map(str, need)))
print(len(need), "structures:", [(p["jobs"][i]["formula"], len(p["jobs"][i]["atoms"]["numbers"]), p["jobs"][i].get("ecut", "")) for i in need], file=__import__("sys").stderr)
