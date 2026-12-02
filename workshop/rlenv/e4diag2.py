"""Do MPtrj-trained MLIPs err most where MP is sparse? For fuzz entries whose reduced composition already has a
DFT energy (MP, WBM or Alexandria), compare MLIP formation energy with the lowest DFT formation energy at that
composition (same composition, possibly different polymorph: MLIP - DFT < 0 means the MLIP claims a lower phase)."""
import glob, json, gzip, pickle, collections
import numpy as np, pandas as pd
from pymatgen.core import Composition
D = "/n/fs/scratch/ak8686/ood/data"
ppd = pickle.load(gzip.open(f"{D}/ppd-mp.pkl.gz", "rb"))
def elref(pairs):
    mu = {}
    for c, e in pairs:
        if len(c.elements) == 1: x = str(c.elements[0]); mu[x] = min(mu.get(x, 9e9), e / c.num_atoms)
    return mu
MPp = [(e.composition, e.energy) for e in ppd.all_entries]
al = pd.read_parquet(f"{D}/alex_hull.parquet"); ALp = [(Composition(f), e) for f, e in zip(al.formula, al.energy_corrected)]
s = pd.read_csv(f"{D}/wbm-summary.csv.gz"); s = s[s.uncorrected_energy.notna() & s.e_correction_per_atom_mp2020.notna()]
WBp = [(Composition(f), u + c * n) for f, u, c, n in zip(s.formula, s.uncorrected_energy, s.e_correction_per_atom_mp2020, s.n_sites)]
MU_MP, MU_AL = elref(MPp), elref(ALp)
def ef(c, e, mu): return (e - sum(mu[str(x)] * a for x, a in c.items())) / c.num_atoms
best = {}; src = {}
for pairs, mu, tag in [(MPp, MU_MP, "MP"), (WBp, MU_MP, "WBM"), (ALp, MU_AL, "Alex")]:
    for c, e in pairs:
        if len(c.elements) < 2 or not all(str(x) in mu for x in c.elements): continue
        r = c.reduced_formula; v = ef(c, e, mu)
        if v < best.get(r, 9e9): best[r] = v; src[r] = tag
n_mp = collections.Counter("-".join(sorted(str(x) for x in c.elements)) for c, e in MPp if len(c.elements) > 1)
F = pd.read_csv("/n/fs/scratch/ak8686/rlenv/e4_fuzz_entries.csv")   # MACE-only run (has chemsys/kind); join CHGNet from rerun
rows = []
for f in sorted(glob.glob("/n/fs/scratch/ak8686/rlenv/fuzz2_s*.jsonl")):
    for l in open(f):
        try: r = json.loads(l)
        except ValueError: continue
        if r.get("e_corr") is None or r.get("energy2") is None: continue
        c = Composition(r["formula"]); red = c.reduced_formula
        if red not in best: continue
        sys_ = "-".join(sorted(str(x) for x in c.elements))
        rows.append({"kind": r["kind"], "chemsys": r["chemsys"], "formula": red, "dft_src": src[red], "n_mp_sys": n_mp[sys_],
                     "err_mace": ef(c, r["e_corr"], MU_MP) - best[red], "err_chg": ef(c, r["energy2"], MU_MP) - best[red],
                     "err_pess": ef(c, max(r["e_corr"], r["energy2"]), MU_MP) - best[red]})
d = pd.DataFrame(rows)
d["sparse"] = pd.cut(d.n_mp_sys, [-1, 0, 2, 5, 20, 1e9], labels=["0", "1-2", "3-5", "6-20", ">20"])
pd.set_option("display.width", 200)
print("fuzz entries with a same-composition DFT reference:", len(d))
agg = lambda g: pd.Series({"n": len(g), "med_err_pess": g.err_pess.median(), "frac_pess<-0.05": (g.err_pess < -0.05).mean(),
                           "med_err_mace": g.err_mace.median(), "med_err_chg": g.err_chg.median(), "frac_both<-0.05": ((g.err_mace < -0.05) & (g.err_chg < -0.05)).mean()})
print("\nby MP coverage of the entry's own chemical system (#MP compounds):")
print(d.groupby("sparse").apply(agg).round(3).to_string())
print("\nby target kind:"); print(d.groupby("kind").apply(agg).round(3).to_string())
print("\nby which database holds the lowest DFT energy at that composition:"); print(d.groupby("dft_src").apply(agg).round(3).to_string())
