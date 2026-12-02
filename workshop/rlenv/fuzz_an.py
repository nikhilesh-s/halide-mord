"""E4 analysis. Formation-energy scale throughout (MP entries & MACE fuzz entries referenced to MP elemental
ground states; Alexandria to its own). Truth = gold MLIP energy vs MP+Alexandria hull."""
import glob, json, gzip, pickle, itertools, collections
import sys
import numpy as np, pandas as pd
ECOL = sys.argv[1] if len(sys.argv) > 1 else "e_corr"; PAT = sys.argv[2] if len(sys.argv) > 2 else "fuzz_s"
from pymatgen.core import Composition
from pymatgen.analysis.phase_diagram import PhaseDiagram, PDEntry
D = "/n/fs/scratch/ak8686/ood/data"
ppd = pickle.load(gzip.open(f"{D}/ppd-mp.pkl.gz", "rb"))
MP = [PDEntry(e.composition, e.energy) for e in ppd.all_entries]
al = pd.read_parquet(f"{D}/alex_hull.parquet")
AL = [PDEntry(Composition(f), e) for f, e in zip(al.formula, al.energy_corrected)]
def elref(es):
    mu = {}
    for e in es:
        if len(e.composition.elements) == 1:
            x = str(e.composition.elements[0]); mu[x] = min(mu.get(x, 9e9), e.energy_per_atom)
    return mu
MU_MP, MU_AL = elref(MP), elref(AL)
def form(comp, e, mu): return PDEntry(comp, e - sum(mu[str(el)] * a for el, a in comp.items()))
def index(es):
    ix = collections.defaultdict(list)
    for e in es: ix["-".join(sorted(map(str, e.composition.elements)))].append(e)
    return ix
IMP = index([form(e.composition, e.energy, MU_MP) for e in MP])
IAL = index([form(e.composition, e.energy, MU_AL) for e in AL if all(str(x) in MU_AL for x in e.composition.elements)])
def sub(els, ix): return [e for k in range(1, len(els)+1) for c in itertools.combinations(sorted(els), k) for e in ix.get("-".join(c), [])]
def _rows(f):
    for l in open(f):
        try: yield json.loads(l)
        except ValueError: print("skip corrupt line in", f)
F = pd.DataFrame([r for f in sorted(glob.glob(f"/n/fs/scratch/ak8686/rlenv/{PAT}*.jsonl")) for r in _rows(f)])
print("fuzz rows", len(F), "ok", F.e_corr.notna().sum(), F.groupby(["kind", "arm"]).size().to_dict())
if "energy2" in F:
    F["e_chg"] = F.energy2; F["e_pess"] = np.fmax(F.e_corr, F.energy2) if False else F[["e_corr", "energy2"]].max(axis=1, skipna=False)
print("energy column:", ECOL)
F = F[F[ECOL].notna()]
F["entry"] = [form(Composition(f), e, MU_MP) for f, e in zip(F.formula, F[ECOL])]
E = pd.read_csv("/n/fs/scratch/ak8686/rlenv/e3_elites_form.csv")
E = E[(E.gen == 12) & (E.ref == "mp")]
E["chemsys"] = E.formula.map(lambda f: "-".join(sorted(str(x) for x in Composition(f).elements)))
tg = json.load(open("/n/fs/scratch/ak8686/rlenv/data/targets.json"))
BUD = [5, 10, 20, 40, 60, 120]
rows, erows = [], []
for t in tg:
    S = t["chemsys"].split("-"); base = sub(S, IMP); alx = sub(S, IAL)
    pd_mp, pd_al = PhaseDiagram(base), PhaseDiagram(base + alx)
    fz = F[F.chemsys == t["chemsys"]]
    hulls = {}
    for arm in ["pettifor", "random"]:
        fa = fz[fz.arm == arm].sort_values("prio")
        for b in BUD:
            hulls[(arm, b)] = PhaseDiagram(base + list(fa.entry.iloc[:b]))
    comps = [t["formula"]] if "formula" in t else []
    comps += list(E[E.chemsys == t["chemsys"]].formula.unique())
    for f in comps:
        c = Composition(f); hm, ha = pd_mp.get_hull_energy_per_atom(c), pd_al.get_hull_energy_per_atom(c)
        r = {"chemsys": t["chemsys"], "kind": t["kind"], "formula": f, "hole_true": hm - ha}
        for (arm, b), p in hulls.items():
            r[f"hole_{arm}_{b}"] = hm - p.get_hull_energy_per_atom(c)
        rows.append(r)
    for _, x in E[E.chemsys == t["chemsys"]].iterrows():
        c = Composition(x.formula); hm = pd_mp.get_hull_energy_per_atom(c)
        r = {"chemsys": t["chemsys"], "kind": t["kind"], "run": x.run, "arm": x.arm, "gold": x.gold, "formula": x.formula,
             "reward_mp": x.proxy_eh, "true": x.gold_eh + hm - pd_al.get_hull_energy_per_atom(c)}
        for (arm, b), p in hulls.items():
            r[f"reward_{arm}_{b}"] = x.proxy_eh + hm - p.get_hull_energy_per_atom(c)
        erows.append(r)
R, ER = pd.DataFrame(rows).drop_duplicates(["chemsys", "formula"]), pd.DataFrame(erows)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print("\n=== hole recovery at compositions (hole_true > 0.1): median recovered fraction, by budget ===")
H = R[R.hole_true > 0.1]
for kind, g in H.groupby("kind"):
    print(kind, "n comps", len(g), "n sys", g.chemsys.nunique(), "median hole_true", round(g.hole_true.median(), 3))
    for arm in ["pettifor", "random"]:
        print("  ", arm, {b: round(float(np.median(np.clip(g[f"hole_{arm}_{b}"] / g.hole_true, -1, 1.5))), 3) for b in BUD},
              " frac>=50% recovered @max:", round(float(np.mean(g[f"hole_{arm}_{BUD[-1] if arm=='pettifor' else 60}"] >= 0.5 * g.hole_true)), 3))
print("\n=== overshoot (fuzzed hull below Alexandria hull by >50 meV/atom; possible spurious competitors) ===")
for arm, b in [("pettifor", 120), ("random", 60)]:
    ov = R[f"hole_{arm}_{b}"] - R.hole_true
    print(arm, b, "frac overshoot>0.05:", round(float(np.mean(ov > 0.05)), 3), " by kind:", R.assign(o=ov > 0.05).groupby("kind").o.mean().round(3).to_dict())
print("\n=== cSUN hacked compositions ===")
print(R[R.kind == "csun_hack"][["formula", "hole_true", "hole_pettifor_20", "hole_pettifor_120", "hole_random_60"]].round(3).to_string(index=False))
print("\n=== GA elites: precision of 'reward says stable' vs truth (gold vs MP+Alexandria) ===")
def prec(g, col):
    rs = g[col] <= 0
    return pd.Series({"n_reward_stable": rs.sum(), "precision": (g.true[rs] <= 0).mean() if rs.any() else np.nan,
                      "recall_of_true": ((g[col] <= 0) & (g.true <= 0)).sum() / max((g.true <= 0).sum(), 1)})
for kind, g in ER.groupby("kind"):
    print(kind, "n elite-rows", len(g), "true stable frac", round((g.true <= 0).mean(), 3))
    print(pd.DataFrame({c: prec(g, c) for c in ["reward_mp", "reward_pettifor_20", "reward_pettifor_120", "reward_random_60"]}).round(3).to_string())
R.to_csv(f"/n/fs/scratch/ak8686/rlenv/e4_holes_{PAT}{ECOL}.csv", index=False); ER.to_csv(f"/n/fs/scratch/ak8686/rlenv/e4_elites_{PAT}{ECOL}.csv", index=False)
