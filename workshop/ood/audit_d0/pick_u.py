import re, pandas as pd
R = pd.read_csv("/n/fs/scratch/ak8686/ood/audit_d0/rows2.csv")
FB = {"La","Ce","Pr","Nd","Pm","Sm","Eu","Gd","Tb","Dy","Ho","Er","Tm","Yb","Lu","Ac","Th","Pa","U","Np","Pu","Am","Cm"}
UM = ["Co", "Ni", "V", "Cr", "Mo", "Mn", "Fe"]
def natoms(f): return sum(int(n) if n else 1 for _, n in re.findall(r"([A-Z][a-z]?)(\d*)", f))
x = R[(R.gen == 12) & (R.arm == "adaptive") & R.ureg & (R.true <= 0)].copy()
x["els"] = x.formula.map(lambda f: set(re.findall(r"[A-Z][a-z]?", f)))
x = x[x.els.map(lambda e: "W" not in e and not (e & FB))]
x["nat"] = x.formula.map(natoms); x = x[x.nat <= 16]
g = x.groupby(["run", "seed", "arm", "formula"]).agg(true=("true", "mean"), proxy=("proxy_eh", "mean"), n_gold=("gold", "nunique")).reset_index()
g = g[g.n_gold == 2]
g["metal"] = g.formula.map(lambda f: next((m for m in UM if m in re.findall(r"[A-Z][a-z]?", f)), None))
print("non-W +U judge-stable adaptive elites (<=16 atoms, no f-block):", len(g), g.metal.value_counts().to_dict())
pick = g.sort_values("true").groupby("metal").head(2)
print(pick[["metal", "run", "seed", "arm", "formula", "true", "proxy"]].round(3).to_string(index=False))
