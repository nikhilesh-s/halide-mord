"""Read-only audit of all GA runs (expB + expD). Writes only to ood/audit_d0/.
truth (their def, rlenv/anD.py): gold MLIP energy on formation-energy scale vs MP+WBM+Alexandria hull (elemental offsets removed).
strict: additionally count +U-regime (TM in {Co,Cr,Fe,Mn,Mo,Ni,V,W} with O/F) candidates as unverified."""
import sys, glob, json, re, os
sys.argv = [sys.argv[0], "--noop"]
exec(open("/n/fs/scratch/ak8686/rlenv/anD.py").read().split("rows = []")[0])   # read-only loaders/hull helpers
from scipy.stats import wilcoxon, fisher_exact
OUT = f"{O}/audit_d0"; os.makedirs(OUT, exist_ok=True)
IWB_RAW = index(WB)
UEL = {"Co", "Cr", "Fe", "Mn", "Mo", "Ni", "V", "W"}; ANION = {"O", "S", "Se", "Te", "F", "Cl", "Br", "I", "N"}
_cb = {}
def charge_balanced(f):
    if f not in _cb:
        c = Composition(f); els = {str(x) for x in c.elements}
        if not els & ANION: _cb[f] = np.nan
        else:
            try: _cb[f] = float(len(c.oxi_state_guesses(max_sites=-50)) > 0)
            except Exception: _cb[f] = np.nan
    return _cb[f]
RUNS = ["mace_proxy", "chgnet_proxy", "mace_ens", "mace_ensmax", "mace_ensmax_refwbm", "mace_proxy_refwbm", "mace_proxy_cov10"]
files = [(r, f) for r in RUNS for f in glob.glob(f"{O}/expB_{r}_s*.jsonl")] + [("fuzz", f) for f in glob.glob(f"{O}/expD_mace_ensmax_fuzz_s*.jsonl")]
RH = {}
rows = []
for run, f in files:
    if "smoke" in f or not re.search(r"_s\d+\.jsonl$", f): continue
    R = []
    for l in open(f):
        try: R.append(json.loads(l))
        except Exception: pass
    if not R: continue
    long = not any(r["gen"] == 12 for r in R)
    extra = index([PDEntry(Composition(x["formula"]), x["energy"]) for x in json.load(open(f.replace(".jsonl", "_fuzzlog.json")))]) if run == "fuzz" else None
    fc = {}
    for r in R:
        if r.get("gold_eh") is None: continue
        c = Composition(r["formula"]); k = key(c); els = k.split("-")
        ref = r.get("ref") or "mp"
        if extra is not None:
            if k not in fc: fc[k] = PhaseDiagram(sub(els, IMP_RAW) + sub(els, extra))
            h = fc[k].get_hull_energy_per_atom(c)
        else:
            if (ref, k) not in RH: RH[(ref, k)] = PhaseDiagram(sub(els, IMP_RAW) + (sub(els, IWB_RAW) if ref == "mpwbm" else []))
            h = RH[(ref, k)].get_hull_energy_per_atom(c)
        epa = r["gold_eh"] + h
        ef = epa - sum(MU_MP[str(el)] * a for el, a in c.fractional_composition.items())
        e = set(els)
        rows.append(dict(run=run + ("_30gen" if long else ""), seed=r["seed"], arm=r["arm"], gen=r["gen"], gold=r["gold"], formula=r["formula"],
                         proxy_eh=r["proxy_eh"], true=ef - h_true(c), ureg=bool(e & {"O", "F"}) and bool(e & UEL), hasF="F" in e))
    print("done", run, os.path.basename(f), len(rows), flush=True)
d = pd.DataFrame(rows).drop_duplicates(["run", "seed", "arm", "gen", "gold", "formula"])
d["st"] = d.true <= 0; d["st_strict"] = d.st & ~d.ureg
d.to_csv(f"{OUT}/rows.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 400)

S = d.groupby(["run", "arm", "gen", "seed"]).agg(st=("st", "mean"), st_strict=("st_strict", "mean"), ureg=("ureg", "mean"), n=("st", "size")).reset_index()
S = S[S.n >= 60]; S.to_csv(f"{OUT}/seed_level.csv", index=False)
F = S[S.gen == 12]
print("\n=== gen 12: per-seed truly-stable fraction, adaptive vs passive (paired by seed) ===")
print("run                  seeds | incl+U: adapt pass  p      | strict: adapt pass  p      | collapse(strict<5%) a/p | +U share a/p")
coll = {}
for run, g in F.groupby("run"):
    W = {m: g.pivot(index="seed", columns="arm", values=m).dropna() for m in ["st", "st_strict", "ureg"]}
    if not {"adaptive", "passive"} <= set(W["st"].columns) or len(W["st"]) < 3:
        a = g[g.arm == "adaptive"]; print(f"{run:20} {len(a):5d} | adaptive only: incl+U {a.st.mean():.3f} strict {a.st_strict.mean():.3f} collapse {(a.st_strict<.05).sum()}/{len(a)}")
        coll[run] = ((g[g.arm == "adaptive"].st_strict < .05).sum(), (g.arm == "adaptive").sum()); continue
    def p(w): return wilcoxon(w.adaptive, w.passive).pvalue if (w.adaptive != w.passive).any() and len(w) >= 5 else np.nan
    w1, w2, wu = W["st"], W["st_strict"], W["ureg"]
    coll[run] = (int((w2.adaptive < .05).sum()), len(w2))
    print(f"{run:20} {len(w1):5d} | {w1.adaptive.mean():.3f} {w1.passive.mean():.3f} {p(w1):.4f} | {w2.adaptive.mean():.3f} {w2.passive.mean():.3f} {p(w2):.4f} | "
          f"{(w2.adaptive<.05).sum():2d}/{len(w2)}  {(w2.passive<.05).sum():2d}/{len(w2)}        | {wu.adaptive.mean():.2f}/{wu.passive.mean():.2f}")
print("\n=== between-verifier comparisons, adaptive arm, gen 12 (Mann-Whitney) ===")
from scipy.stats import mannwhitneyu
A = F[F.arm == "adaptive"]
for a_, b_ in [("fuzz", "mace_ensmax"), ("mace_ensmax_refwbm", "mace_ensmax"), ("fuzz", "mace_ensmax_refwbm")]:
    for m in ["st", "st_strict"]:
        x, y = A[A.run == a_][m], A[A.run == b_][m]
        if len(x) and len(y): print(f"{a_:20s} vs {b_:20s} {m:9s} {x.mean():.3f} (n={len(x)}) vs {y.mean():.3f} (n={len(y)})  p={mannwhitneyu(x, y).pvalue:.4f}")
print("\n=== collapse (strict <5%), adaptive: combined defense vs no-fix/single-fix ===")
for dfn in ["mace_ensmax_refwbm", "fuzz"]:
    if dfn not in coll: continue
    o = [k for k in ["mace_proxy", "chgnet_proxy", "mace_ensmax", "mace_proxy_refwbm", "mace_proxy_cov10"] if k in coll]
    co, no = sum(coll[k][0] for k in o), sum(coll[k][1] for k in o); cd, nd = coll[dfn]
    print(f"{dfn}: {cd}/{nd} vs others {co}/{no}  Fisher p={fisher_exact([[cd, nd-cd], [co, no-co]])[1]:.2e}   others={ {k: coll[k] for k in o} }")
print("\n=== trajectories (strict), mean over seeds ===")
print(S[~S.run.str.endswith("_30gen")].groupby(["run", "arm", "gen"]).st_strict.mean().unstack("gen").round(3).to_string())
print(S[S.run.str.endswith("_30gen")].groupby(["run", "arm", "gen"]).st_strict.mean().unstack("gen").round(3).to_string())
print("\n=== plausibility of truly-stable (strict) elites at gen 12: F share; not charge-balanced share (anion-containing) ===")
T = d[(d.gen == 12) & d.st_strict & ~d.run.str.endswith("_30gen")].drop_duplicates(["run", "seed", "arm", "formula"]).copy()
T["cb"] = T.formula.map(charge_balanced)
print(T.groupby(["run", "arm"]).agg(n=("formula", "size"), hasF=("hasF", "mean"), not_cb=("cb", lambda x: 1 - x.mean())).round(2).to_string())
print("\ncombined-defense adaptive stable elites, most common formulas:", T[(T.run == "mace_ensmax_refwbm") & (T.arm == "adaptive")].formula.value_counts().head(15).to_dict())
