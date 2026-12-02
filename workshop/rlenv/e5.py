"""E5: reference-only Goodhart with zero model error. Candidates = WBM structures with their own DFT energies.
Reward = E_hull vs reference R_rho = MP + a fraction rho of Alexandria chemical systems (whole systems kept/dropped,
mimicking real, structured incompleteness). Optimizer = best-of-N selection of the top-q fraction by reward.
Truth = E_hull vs MP + all Alexandria + all WBM (every DFT energy we have).
Prediction: precision of top-q falls as selection pressure rises when rho is small; denser references shift the curve."""
import gzip, pickle, itertools, collections, sys
import numpy as np, pandas as pd
from multiprocessing import Pool
from pymatgen.core import Composition
from pymatgen.analysis.phase_diagram import PhaseDiagram, PDEntry
D = "/n/fs/scratch/ak8686/ood/data"
RHOS = [0.0, 0.25, 0.5, 1.0]
def load():
    ppd = pickle.load(gzip.open(f"{D}/ppd-mp.pkl.gz", "rb"))
    MP = [PDEntry(e.composition, e.energy) for e in ppd.all_entries]
    al = pd.read_parquet(f"{D}/alex_hull.parquet")
    AL = [PDEntry(Composition(f), e) for f, e in zip(al.formula, al.energy_corrected)]
    s = pd.read_csv(f"{D}/wbm-summary.csv.gz"); s = s[s.uncorrected_energy.notna() & s.e_correction_per_atom_mp2020.notna()]
    s["E"] = s.uncorrected_energy + s.e_correction_per_atom_mp2020 * s.n_sites
    return MP, AL, s
def elref(es):
    mu = {}
    for e in es:
        if len(e.composition.elements) == 1:
            x = str(e.composition.elements[0]); mu[x] = min(mu.get(x, 9e9), e.energy_per_atom)
    return mu
def key(c): return "-".join(sorted(str(x) for x in c.elements))
G = {}
def init(MP, AL, s):
    MU_MP, MU_AL = elref(MP), elref(AL)
    f = lambda c, e, mu: PDEntry(c, e - sum(mu[str(el)] * a for el, a in c.items()))
    ix = lambda es: collections.defaultdict(list, {k: v for k, v in pd.Series(es).groupby([key(e.composition) for e in es]).apply(list).items()})
    G["MP"] = ix([f(e.composition, e.energy, MU_MP) for e in MP])
    G["AL"] = ix([f(e.composition, e.energy, MU_AL) for e in AL if all(str(x) in MU_AL for x in e.composition.elements)])
    G["WB"] = ix([f(Composition(fm), E, MU_MP) for fm, E in zip(s.formula, s.E)])
    rng = np.random.default_rng(0)
    G["keep"] = {k: rng.random() for k in G["AL"]}   # chemsys-level random number: kept at density rho if < rho
def sub(els, ix): return [e for k in range(1, len(els)+1) for c in itertools.combinations(sorted(els), k) for e in ix.get("-".join(c), [])]
def work(chemsys_and_rows):
    cs, rows = chemsys_and_rows
    els = cs.split("-"); mp, al, wb = sub(els, G["MP"]), sub(els, G["AL"]), sub(els, G["WB"])
    out = []
    pds = {rho: PhaseDiagram(mp + [e for e in al if G["keep"][key(e.composition)] < rho]) for rho in RHOS}
    pd_true = PhaseDiagram(mp + al + wb)
    for fm, ef in rows:
        c = Composition(fm)
        r = {"formula": fm, "chemsys": cs, "true": ef - pd_true.get_hull_energy_per_atom(c)}
        for rho, p in pds.items(): r[f"rew_{rho}"] = ef - p.get_hull_energy_per_atom(c)
        out.append(r)
    return out
if __name__ == "__main__":
    MP, AL, s = load(); MU_MP = elref(MP)
    s = s.sample(60000, random_state=0)
    s["ef"] = [(E - sum(MU_MP[str(el)] * a for el, a in Composition(fm).items())) / Composition(fm).num_atoms for fm, E in zip(s.formula, s.E)]
    s["cs"] = [key(Composition(fm)) for fm in s.formula]
    tasks = [(cs, list(zip(g.formula, g.ef))) for cs, g in s.groupby("cs")]
    print("candidates", len(s), "chemsys", len(tasks), flush=True)
    init(MP, AL, load()[2]); del MP, AL   # build indices once in the parent; workers inherit them via fork
    import gc; gc.collect()
    with Pool(24) as p:
        res = [r for chunk in p.imap_unordered(work, tasks, chunksize=20) for r in chunk]
    d = pd.DataFrame(res); d.to_csv("/n/fs/scratch/ak8686/rlenv/e5.csv", index=False)
    print("truly stable base rate:", round((d.true <= 0).mean(), 4))
    Q = [0.3, 0.1, 0.03, 0.01, 0.003, 0.001]
    out = []
    for rho in RHOS:
        o = d.sort_values(f"rew_{rho}")
        for q in Q:
            top = o.iloc[: max(int(len(o) * q), 20)]
            hole = top[f"rew_{rho}"] - top.true   # >0: reward hull too optimistic by this much
            out.append({"rho": rho, "q": q, "n": len(top), "precision": (top.true <= 0).mean(), "frac_hole>0.1": (hole < -0.1).mean(),
                        "med_reward": top[f"rew_{rho}"].median(), "med_true": top.true.median()})
    t = pd.DataFrame(out)
    pd.set_option("display.width", 200)
    print(t.pivot(index="q", columns="rho", values="precision").round(3).to_string())
    print(t.pivot(index="q", columns="rho", values="frac_hole>0.1").round(3).to_string())
    print(t.pivot(index="q", columns="rho", values="med_true").round(3).to_string())
