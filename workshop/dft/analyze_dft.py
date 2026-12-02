"""Consistent plain-PBE reaction energy of each candidate vs its Alexandria-hull decomposition products.
dft_dE: plain PBE (no +U, no empirical corrections). dE_anion: dft_dE + net MP2020 anion correction (GGA run type,
no U terms), which matters only when a product is an elemental anion (corrections cancel when all anions sit in
compounds on both sides). Verdict uses dft_dE; dE_anion is reported to show robustness near the hull."""
import json, glob, warnings
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
from pymatgen.core import Composition
from pymatgen.entries.computed_entries import ComputedEntry
from pymatgen.entries.compatibility import MaterialsProject2020Compatibility
DFT = "/n/fs/scratch/ak8686/dft"
plan = json.load(open(f"{DFT}/dft_plan.json"))
res = {r["id"]: r for r in (json.load(open(f)) for f in glob.glob(f"{DFT}/results_k2/*.json"))}
# fully relaxed (converged-k vc-relax) energies override where available
full = {r["id"]: r for r in (json.load(open(f)) for f in glob.glob(f"{DFT}/results_k2_full/*.json")) if "energy_per_atom" in r}
C = MaterialsProject2020Compatibility(check_potcar=False)
def anion_corr_pa(formula):
    comp = Composition(Composition(formula).alphabetical_formula)   # canonical order (MP2020 H check is order-sensitive)
    e = C.process_entry(ComputedEntry(comp, 0.0, parameters={"run_type": "GGA", "hubbards": {}}), clean=True)
    if e is None:  # GGA entry rejected for U-element oxides/fluorides: use anion part only by dropping U elements' terms
        e = C.process_entry(ComputedEntry(comp, 0.0, parameters={"run_type": "GGA+U", "hubbards": {}}), clean=True)
        if e is None: return 0.0
        return sum(a.value for a in e.energy_adjustments if "U" not in a.name and "Hubbard" not in a.name) / comp.num_atoms
    return e.correction / comp.num_atoms
jobs = {j["id"]: j for j in plan["jobs"]}
rows = []
for c in plan["candidates"]:
    need = [c["id"]] + [p for p, _ in c["products"]]
    ok = all(i in res and "energy_per_atom" in res[i] for i in need)
    row = dict(cat=c["cat"], formula=c["formula"], proxy_eh=c["proxy_eh"], gold_eh=c["gold_vs_alex"], complete=ok)
    if ok:
        dE = res[c["id"]]["energy_per_atom"] - sum(a * res[p]["energy_per_atom"] for p, a in c["products"])
        dcorr = anion_corr_pa(c["formula"]) - sum(a * anion_corr_pa(jobs[p]["formula"]) for p, a in c["products"])
        best = lambda i: full[i]["energy_per_atom"] if i in full else res[i]["energy_per_atom"]
        dE_full = best(c["id"]) - sum(a * best(p) for p, a in c["products"])
        n_full = sum(i in full for i in need)
        row.update(dft_dE=dE, dE_relaxed=dE_full, n_relaxed=f"{n_full}/{len(need)}", dE_anion=dE + dcorr, converged=all(res[i]["bfgs_converged"] for i in need),
                   products=" + ".join(f"{a:.2f} {jobs[p]['formula']}" for p, a in c["products"]))
    rows.append(row)
R = pd.DataFrame(rows)
pd.set_option("display.width", 240); pd.set_option("display.max_colwidth", 55)
done = R[R.complete]
print(f"complete: {len(done)}/{len(R)}\n")
if done.empty: raise SystemExit(0)
print(done[["cat", "formula", "proxy_eh", "gold_eh", "dft_dE", "dE_relaxed", "n_relaxed", "dE_anion", "converged", "products"]].round(3).to_string(index=False))
done = done.assign(verdict=np.select([done.dft_dE > 0.05, done.dft_dE < -0.05], ["refuted", "survives"], "on-hull(|dE|<=0.05)"))
print("\n", done.groupby(["cat", "verdict"]).size().unstack(fill_value=0))
R.to_csv(f"{DFT}/dft_verdicts.csv", index=False)
