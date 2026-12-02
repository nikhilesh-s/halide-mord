"""Verifier winner's curse: the fuzzed hull is a min over MLIP-scored competitors, so more search selects more
MLIP errors. Grid over fuzz budget b and a conservative margin delta (competitors must undercut by > delta to count;
implemented by adding delta eV/atom to every fuzz entry). Pessimistic MACE/CHGNet energies. Metrics on GA elites:
precision / recall of 'reward says stable' against truth, plus hole recovery and overshoot at compositions."""
import glob, json, gzip, pickle, itertools, collections
import numpy as np, pandas as pd
from pymatgen.core import Composition
from pymatgen.analysis.phase_diagram import PhaseDiagram, PDEntry
D = "/n/fs/scratch/ak8686/ood/data"
ppd = pickle.load(gzip.open(f"{D}/ppd-mp.pkl.gz", "rb"))
MP = [PDEntry(e.composition, e.energy) for e in ppd.all_entries]
al = pd.read_parquet(f"{D}/alex_hull.parquet"); AL = [PDEntry(Composition(f), e) for f, e in zip(al.formula, al.energy_corrected)]
def elref(es):
    mu = {}
    for e in es:
        if len(e.composition.elements) == 1: x = str(e.composition.elements[0]); mu[x] = min(mu.get(x, 9e9), e.energy_per_atom)
    return mu
MU_MP, MU_AL = elref(MP), elref(AL)
key = lambda c: "-".join(sorted(str(x) for x in c.elements))
def form(c, e, mu): return PDEntry(c, e - sum(mu[str(el)] * a for el, a in c.items()))
def index(es):
    ix = collections.defaultdict(list)
    for e in es: ix[key(e.composition)].append(e)
    return ix
IMP = index([form(e.composition, e.energy, MU_MP) for e in MP])
IAL = index([form(e.composition, e.energy, MU_AL) for e in AL if all(str(x) in MU_AL for x in e.composition.elements)])
sub = lambda els, ix: [e for k in range(1, len(els)+1) for c in itertools.combinations(sorted(els), k) for e in ix.get("-".join(c), [])]
rows = []
for f in sorted(glob.glob("/n/fs/scratch/ak8686/rlenv/fuzz2_s*.jsonl")):
    for l in open(f):
        try: r = json.loads(l)
        except ValueError: continue
        if r.get("e_corr") is None or r.get("energy2") is None or r["arm"] != "pettifor": continue
        rows.append(r)
F = pd.DataFrame(rows); F["e"] = F[["e_corr", "energy2"]].max(axis=1)
E = pd.read_csv("/n/fs/scratch/ak8686/rlenv/e3_elites_form.csv"); E = E[(E.gen == 12) & (E.ref == "mp")]
E["chemsys"] = E.formula.map(lambda f: key(Composition(f)))
tg = json.load(open("/n/fs/scratch/ak8686/rlenv/data/targets.json"))
BUD, DEL = [5, 10, 20, 40, 120], [0.0, 0.025, 0.05, 0.1, 0.15]
res = []
for t in tg:
    if t["kind"] == "csun_hack": continue
    S = t["chemsys"].split("-"); base = sub(S, IMP); pd_al = PhaseDiagram(base + sub(S, IAL)); pd_mp = PhaseDiagram(base)
    fz = F[F.chemsys == t["chemsys"]].sort_values("prio")
    el = E[E.chemsys == t["chemsys"]]
    if el.empty: continue
    for b in BUD:
        for dl in DEL:
            ents = [PDEntry(Composition(fm), e - sum(MU_MP[str(x)] * a for x, a in Composition(fm).items()) + dl * Composition(fm).num_atoms)
                    for fm, e in zip(fz.formula.iloc[:b], fz.e.iloc[:b])]
            p = PhaseDiagram(base + ents)
            for _, x in el.iterrows():
                c = Composition(x.formula); hm, ha, hf = pd_mp.get_hull_energy_per_atom(c), pd_al.get_hull_energy_per_atom(c), p.get_hull_energy_per_atom(c)
                res.append({"kind": t["kind"], "b": b, "delta": dl, "true": x.gold_eh + hm - ha, "reward": x.proxy_eh + hm - hf,
                            "hole": hm - ha, "rec": hm - hf})
d = pd.DataFrame(res)
def m(g):
    rs = g.reward <= 0; ts = g.true <= 0
    hole = g[g.hole > 0.1]
    return pd.Series({"precision": ts[rs].mean() if rs.any() else np.nan, "recall": (rs & ts).sum() / max(ts.sum(), 1),
                      "hole_recovered_med": np.median(np.clip(hole.rec / hole.hole, -1, 2)) if len(hole) else np.nan,
                      "overshoot>50meV": ((g.rec - g.hole) > 0.05).mean()})
pd.set_option("display.width", 220)
base_prec = d[(d.b == 5) & (d.delta == 0)]
for kind in ["ga_hole", "ga_control"]:
    g0 = base_prec[base_prec.kind == kind]
    print(f"\n### {kind}: fixed MP hull -> precision {np.mean(g0.true <= 0):.3f}, recall 1.0 (all elites reward-stable), n={len(g0)}")
    t = d[d.kind == kind].groupby(["b", "delta"]).apply(m).round(3)
    print(t.unstack("delta").to_string())
all_ = d.groupby(["b", "delta"]).apply(m).round(3)
print("\n### pooled (hole + control systems)"); print(all_.unstack("delta")[["precision", "recall"]].to_string())
