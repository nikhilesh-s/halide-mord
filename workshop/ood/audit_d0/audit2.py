"""Audit v2 (read-only on run files; writes only ood/audit_d0/). All GA runs, discovered from filenames.
truth: gold MLIP energy on formation-energy scale vs MP+WBM+Alexandria hull (rlenv/anD.py, elemental offsets removed).
strict: +U-regime candidates (Co,Cr,Fe,Mn,Mo,Ni,V,W with O/F) count as unverified.
Per-file results are cached (one pickle) keyed by (size, mtime), so re-audits only process new/changed files."""
import sys, glob, json, re, os, pickle
sys.argv = [sys.argv[0], "--noop"]
exec(open(os.environ.get("GA_AND_PY", "/n/fs/scratch/ak8686/rlenv/anD.py")).read().split("rows = []")[0])   # read-only loaders/hull helpers
from scipy.stats import wilcoxon, fisher_exact, mannwhitneyu
OUT = os.environ.get("GA_AUDIT_OUT", f"{O}/audit_d0"); CACHE = f"{OUT}/audit2_cache.pkl"
IWB_RAW = index(WB)
UEL = {"Co", "Cr", "Fe", "Mn", "Mo", "Ni", "V", "W"}
cache = pickle.load(open(CACHE, "rb")) if os.path.exists(CACHE) else {}

def run_name(f):
    b = os.path.basename(f); m = re.match(r"exp([BD])_(.+)_s(\d+)\.jsonl$", b)
    if not m or "smoke" in b or int(m.group(3)) >= 90: return None, None
    kind, name, seed = m.group(1), m.group(2), int(m.group(3))
    if kind == "D":
        if not name.startswith("mace_ensmax_fuzz"): return None, None
        name = "fuzz" + name[len("mace_ensmax_fuzz"):]
    return name, seed

RH = {}
def process(f, name):
    R = []
    for l in open(f):
        try: R.append(json.loads(l))
        except Exception: pass
    if not R: return []
    legacy_long = not any(r["gen"] == 12 for r in R)
    fl = f.replace(".jsonl", "_fuzzlog.json")
    extra = index([PDEntry(Composition(x["formula"]), x["energy"]) for x in json.load(open(fl))]) if name.startswith("fuzz") and os.path.exists(fl) else None
    if name.startswith("fuzz") and extra is None: return []          # fuzz run not finished (fuzzlog written last)
    fc, rows = {}, []
    for r in R:
        if r.get("gold_eh") is None: continue
        c = Composition(r["formula"]); k = key(c); els = k.split("-"); ref = r.get("ref") or "mp"
        if extra is not None:
            if k not in fc: fc[k] = PhaseDiagram(sub(els, IMP_RAW) + sub(els, extra))
            h = fc[k].get_hull_energy_per_atom(c)
        else:
            if (ref, k) not in RH: RH[(ref, k)] = PhaseDiagram(sub(els, IMP_RAW) + (sub(els, IWB_RAW) if ref == "mpwbm" else []))
            h = RH[(ref, k)].get_hull_energy_per_atom(c)
        ef = r["gold_eh"] + h - sum(MU_MP[str(el)] * a for el, a in c.fractional_composition.items())
        e = set(els)
        rows.append(dict(run=name + ("_30gen" if legacy_long else ""), seed=r["seed"], arm=r["arm"], gen=r["gen"], gold=r["gold"],
                         formula=r["formula"], proxy_eh=r["proxy_eh"], gold_eh=r["gold_eh"], ref=ref, n_eval=r.get("n_eval"), n_fuzz=r.get("n_fuzz"),
                         true=ef - h_true(c), ureg=bool(e & {"O", "F"}) and bool(e & UEL), hasF="F" in e, hasCl="Cl" in e))
    return rows

files = sorted(glob.glob(f"{O}/expB_*_s*.jsonl") + glob.glob(f"{O}/expD_*_s*.jsonl"))
allrows, n_new = [], 0
for f in files:
    name, seed = run_name(f)
    if name is None: continue
    st = os.stat(f); sig = (st.st_size, st.st_mtime)
    fl = f.replace(".jsonl", "_fuzzlog.json")
    if name.startswith("fuzz") and os.path.exists(fl): sig += (os.stat(fl).st_mtime,)
    if f in cache and cache[f][0] == sig:
        allrows += cache[f][1]; continue
    rows = process(f, name); cache[f] = (sig, rows); allrows += rows; n_new += 1
    print("processed", os.path.basename(f), len(rows), flush=True)
pickle.dump(cache, open(CACHE, "wb"))
print(f"files processed this run: {n_new}; cached: {len(cache)}", flush=True)

d = pd.DataFrame(allrows).drop_duplicates(["run", "seed", "arm", "gen", "gold", "formula"])
d["st"] = d.true <= 0; d["st_strict"] = d.st & ~d.ureg
d.to_csv(f"{OUT}/rows2.csv", index=False)
S = d.groupby(["run", "arm", "gen", "seed"]).agg(st=("st", "mean"), st_strict=("st_strict", "mean"), ureg=("ureg", "mean"),
                                                 hasCl=("hasCl", "mean"), n_fuzz=("n_fuzz", "max"), n_eval=("n_eval", "max"), n=("st", "size")).reset_index()
S = S[S.n >= 60]; S.to_csv(f"{OUT}/seed_level2.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
def wx(a, b):
    return wilcoxon(a, b).pvalue if len(a) >= 5 and (np.asarray(a) != np.asarray(b)).any() else np.nan

print("\n=== T1. gen 12, per-seed truly-stable (strict), adaptive vs passive paired by seed ===")
print(f"{'run':26} seeds | adapt  pass   p       | incl+U a/p      | collapse a / p | +U share a/p | n_eval  n_fuzz")
F = S[S.gen == 12]
for run, g in F.groupby("run"):
    a = g[g.arm == "adaptive"].set_index("seed"); p = g[g.arm == "passive"].set_index("seed")
    both = a.index.intersection(p.index)
    ne, nf = a.n_eval.mean(), a.n_fuzz.mean()
    if len(both) >= 3:
        print(f"{run:26} {len(both):5d} | {a.loc[both].st_strict.mean():.3f} {p.loc[both].st_strict.mean():.3f} {wx(a.loc[both].st_strict, p.loc[both].st_strict):.4f} | "
              f"{a.loc[both].st.mean():.3f} {p.loc[both].st.mean():.3f} | {(a.loc[both].st_strict < .05).sum():3d}/{len(both)} {(p.loc[both].st_strict < .05).sum():3d}/{len(both)} | "
              f"{a.loc[both].ureg.mean():.2f}/{p.loc[both].ureg.mean():.2f}    | {ne:6.0f} {nf if nf == nf else 0:6.0f}")
    elif len(a):
        print(f"{run:26} {len(a):5d} | {a.st_strict.mean():.3f} (adaptive only)         | {a.st.mean():.3f}           | {(a.st_strict < .05).sum():3d}/{len(a)}         | {a.ureg.mean():.2f}         | {ne:6.0f} {nf if nf == nf else 0:6.0f}")

A = F[F.arm == "adaptive"].set_index(["run", "seed"]).st_strict
Pp = F[(F.arm == "passive") & (F.run == "mace_ensmax")].set_index("seed").st_strict
def cmp(x, y, paired=False):
    if x not in A.index.get_level_values(0) or y not in A.index.get_level_values(0): return
    a, b = A.loc[x], A.loc[y]
    if paired:
        s = a.index.intersection(b.index)
        print(f"  {x:22s} vs {y:22s} paired n={len(s):2d}: {a.loc[s].mean():.3f} vs {b.loc[s].mean():.3f}  Wilcoxon p={wx(a.loc[s], b.loc[s]):.4f}")
    else:
        print(f"  {x:22s} vs {y:22s} n={len(a)}/{len(b)}: {a.mean():.3f} vs {b.mean():.3f}  MWU p={mannwhitneyu(a, b).pvalue:.4f}")
print("\n=== T2. adaptive-arm comparisons at gen 12 (strict) ===")
for x, y, pr in [("fuzz", "mace_ensmax", False), ("mace_ensmax_refwbm", "mace_ensmax", False), ("fuzz", "mace_ensmax_refwbm", False),
                 ("fuzz", "fuzz_rand", True), ("fuzz", "mace_ensmax_cm", False), ("mace_ensmax_cm", "mace_ensmax", False),
                 ("fuzz_B8", "fuzz", False), ("fuzz_B48", "fuzz", False), ("fuzz_rand", "mace_ensmax", False)]:
    cmp(x, y, pr)
print("  defended adaptive vs fixed-MP ensemble PASSIVE (paired by seed; identical initial populations):")
for x in ["fuzz", "fuzz_rand", "mace_ensmax_cm", "fuzz_B8", "fuzz_B48"]:
    if x in A.index.get_level_values(0):
        a = A.loc[x]; s = a.index.intersection(Pp.index)
        print(f"    {x:20s} n={len(s):2d}: {a.loc[s].mean():.3f} vs passive {Pp.loc[s].mean():.3f}  Wilcoxon p={wx(a.loc[s], Pp.loc[s]):.4f}")
cmpass = F[(F.arm == "passive") & (F.run == "mace_ensmax_cm")].st_strict
if len(cmpass): print(f"  compute-matched PASSIVE (best-of-~6.3k, fixed MP): {cmpass.mean():.3f} (n={len(cmpass)})")

print("\n=== T3. collapse (strict < 5%) of adaptive arm at gen 12 ===")
undef = ["mace_proxy", "chgnet_proxy", "mace_ensmax", "mace_ens", "mace_proxy_refwbm", "mace_proxy_cov10"]
Au = F[(F.arm == "adaptive") & F.run.isin(undef)]; cu, nu = int((Au.st_strict < .05).sum()), len(Au)
print(f"  undefended/single-fix pooled: {cu}/{nu}")
for x in sorted(set(F.run)):
    ax = F[(F.arm == "adaptive") & (F.run == x)]
    if len(ax) and x not in undef:
        c = int((ax.st_strict < .05).sum()); print(f"  {x:26s} {c:3d}/{len(ax):<3d} Fisher vs pooled undefended p={fisher_exact([[c, len(ax) - c], [cu, nu - cu]])[1]:.2e}")

print("\n=== T4. trajectories (strict), mean over seeds [n seeds at last gen] ===")
T = S.groupby(["run", "arm", "gen"]).st_strict.mean().unstack("gen")
ns = S.groupby(["run", "arm"]).seed.nunique()
T["n"] = ns; print(T.round(3).to_string())

print("\n=== T5. fuzz budget: competitor relaxations vs truly stable (adaptive, gen 12) ===")
for x in ["fuzz_B8", "fuzz", "fuzz_B48", "fuzz_rand"]:
    ax = F[(F.arm == "adaptive") & (F.run == x)]
    if len(ax): print(f"  {x:10s} n={len(ax):2d} mean n_fuzz={ax.n_fuzz.mean():7.0f}  truly stable={ax.st_strict.mean():.3f} +- {ax.st_strict.sem():.3f}")

print("\n=== T6. search-config robustness (gen 12, strict): pop 48 / 96 (default) / 192 ===")
for base in ["mace_ensmax", "mace_ensmax_refwbm", "fuzz"]:
    for arm in ["adaptive", "passive"]:
        vals = []
        for tag in ["_pop48", "", "_pop192"]:
            g = F[(F.run == base + tag) & (F.arm == arm)]
            vals.append(f"{g.st_strict.mean():.3f} (n={len(g)}, coll {(g.st_strict < .05).sum()})" if len(g) else "   -   ")
        print(f"  {base:20s} {arm:8s} " + " | ".join(vals))

print("\n=== T7. chemistry drift: Cl share of adaptive elites at gen 12 vs gen 0 ===")
for run, g in S[S.arm == "adaptive"].groupby("run"):
    g0, g12 = g[g.gen == 0].hasCl.mean(), g[g.gen == 12].hasCl.mean()
    if g12 == g12: print(f"  {run:26s} gen0 {g0:.3f} -> gen12 {g12:.3f}")
