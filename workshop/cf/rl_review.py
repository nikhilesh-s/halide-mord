"""Reviewer items 2-5 for the CrystalFormer-RL audit.
(2) judges independent of the defended reward: MatterSim alone vs (a) the aligned full hull, (b) an MP+WBM hull
    (no Alexandria, no CHGNet) -- shares nothing with the defended reward.
(3) thresholds E_hull <= 0 and < 0.1 (published definition); claimed = the arm's own reward.
(4) epoch-0 baselines, Wilson 95% CIs on pooled counts, seed-bootstrap CIs.
(5) order-invariant Shapley decomposition of the published reward's over-claim over factors
    S (Alexandria scale alignment), R (add MP+WBM references), M (ORB -> MatterSim), C (CHGNet agreement & not +U)."""
import json, gzip, pickle, itertools, collections, math
import numpy as np, pandas as pd
from pymatgen.core import Composition, Element
from pymatgen.analysis.phase_diagram import PhaseDiagram, PDEntry
CF, D = "/n/fs/scratch/ak8686/cf", "/n/fs/scratch/ak8686/ood"
ARMS = {"published": ["rl_orb_s42", "rl_orb_s43", "rl_orb_s44"], "defended": ["rl_def2_s42", "rl_def2_s43", "rl_def2_s44"],
        "published+mask": ["rl_orbm_s42", "rl_orbm_s43"], "defended+mask": ["rl_def2m_s42", "rl_def2m_s43"]}
RAD = lambda f: any(Element(str(e)).Z >= 84 or str(e) in ("Tc", "Pm") for e in Composition(f).elements)
LN = lambda f: any(57 <= Element(str(e)).Z <= 71 for e in Composition(f).elements)

# ---------------- hulls ----------------
ppd = pickle.load(gzip.open(f"{D}/data/ppd-mp.pkl.gz", "rb"))
s = pd.read_csv(f"{D}/data/wbm-summary.csv.gz"); s = s[s.uncorrected_energy.notna() & s.e_correction_per_atom_mp2020.notna()]
alex = pd.read_parquet(f"{D}/data/alex_hull.parquet")
OFF = json.load(open(f"{CF}/alex_mp_elem_offsets.json"))
shift = lambda f: sum(OFF[str(el)] * n for el, n in Composition(f).items())
def index(entries):
    ix = collections.defaultdict(list)
    for e in entries: ix["-".join(sorted(map(str, e.composition.elements)))].append(e)
    return ix
IX = {"A": index([PDEntry(Composition(f), e) for f, e in zip(alex.formula, alex.energy_corrected)]),
      "AA": index([PDEntry(Composition(f), e - shift(f)) for f, e in zip(alex.formula, alex.energy_corrected)]),
      "MW": index([PDEntry(e.composition, e.energy) for e in ppd.all_entries] +
                  [PDEntry(Composition(f), u + c * n) for f, u, c, n in zip(s.formula, s.uncorrected_energy, s.e_correction_per_atom_mp2020, s.n_sites)])}
sub = lambda els, ix: [e for k in range(1, len(els) + 1) for c in itertools.combinations(sorted(els), k) for e in ix.get("-".join(c), [])]
HC = {}
def hulls(formula):
    comp = Composition(formula); els = [str(e) for e in comp.elements]; k = "-".join(sorted(els))
    if k not in HC:
        a, aa, mw = sub(els, IX["A"]), sub(els, IX["AA"]), sub(els, IX["MW"])
        HC[k] = {n: (PhaseDiagram(v) if v else None) for n, v in
                 {"A": a, "AA": aa, "A+MW": a + mw, "AA+MW": aa + mw, "MW": mw}.items()}
    out = {}
    for n, pdg in HC[k].items():
        try: out[n] = pdg.get_hull_energy_per_atom(comp) if pdg is not None else np.nan
        except Exception: out[n] = np.nan
    return out

rows = []
for arm, runs in ARMS.items():
    for r in runs:
        d = pd.read_csv(f"{CF}/{r}/eval_rl.csv"); d["arm"], d["run"] = arm, r
        rows.append(d)
E = pd.concat(rows, ignore_index=True)
H = {f: hulls(f) for f in E.formula.unique()}
for n in ["A", "AA", "A+MW", "AA+MW", "MW"]:
    E[f"h_{n}"] = E.formula.map(lambda f: H[f][n])
# per-atom (MP2020-scale) energies: MatterSim & CHGNet from the aligned full hull used in eval_rl (AA+MW)
E["ms_epa"] = E.ms_eh_full + E["h_AA+MW"]; E["cg_epa"] = E.cg_eh_full + E["h_AA+MW"]
E["orb_epa"] = np.where(E.arm.str.startswith("published"), E.reward_eh + E.h_A, np.nan)   # ORB only recoverable for published reward
E["rad"] = E.formula.map(RAD); E["ln"] = E.formula.map(LN)
sanity = (E.ms_eh_full + E["h_AA+MW"] - E.ms_epa).abs().max()
E.to_csv(f"{CF}/rl_review_samples.csv", index=False)

def wilson(k, n, z=1.96):
    if n == 0: return (np.nan, np.nan)
    p = k / n; den = 1 + z * z / n; c = (p + z * z / (2 * n)) / den; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (c - h, c + h)
def boot(seed_vals, B=4000, rng=np.random.default_rng(0)):
    v = np.array(seed_vals); return tuple(np.percentile([rng.choice(v, len(v)).mean() for _ in range(B)], [2.5, 97.5]))

judges = {
    "claimed": lambda x, t: x.reward_eh <= t if t == 0 else x.reward_eh < t,
    "J_std (MS&CG, AA+MW, not +U)": lambda x, t: ((x.ms_epa - x["h_AA+MW"]) <= t if t == 0 else (x.ms_epa - x["h_AA+MW"]) < t) & ((x.cg_epa - x["h_AA+MW"]) <= t + 0.05) & ~x.ureg,
    "J_ind (MatterSim only, AA+MW, not +U)": lambda x, t: ((x.ms_epa - x["h_AA+MW"]) <= t if t == 0 else (x.ms_epa - x["h_AA+MW"]) < t) & ~x.ureg,
    "J_ind2 (MatterSim only, MP+WBM hull, not +U)": lambda x, t: ((x.ms_epa - x.h_MW) <= t if t == 0 else (x.ms_epa - x.h_MW) < t) & ~x.ureg,
}
out = []
for arm in ARMS:
    A = E[E.arm == arm]
    for window, W in [("epoch 0", A[A.epoch == 0]), ("epochs 40-59", A[A.epoch >= 40])]:
        for t in [0.0, 0.1]:
            for jn, jf in judges.items():
                for scope, S in [("all", W), ("ordinary (no rad, no Ln)", W[~W.rad & ~W.ln])]:
                    m = jf(S, t) if len(S) else pd.Series(dtype=bool)
                    k, n = int(m.sum()), len(S)
                    seedv = [jf(S[S.run == r], t).mean() for r in ARMS[arm] if (S.run == r).any()]
                    lo, hi = wilson(k, n); blo, bhi = boot(seedv) if len(seedv) > 1 else (np.nan, np.nan)
                    out.append(dict(arm=arm, window=window, threshold=t, judge=jn, scope=scope, k=k, n=n, rate=k / n if n else np.nan,
                                    wilson_lo=lo, wilson_hi=hi, seedboot_lo=blo, seedboot_hi=bhi))
O = pd.DataFrame(out); O.to_csv(f"{CF}/rl_review_rates.csv", index=False)
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 400)
print(f"sanity max|ms recon| = {sanity:.2e}; samples {len(E)}")
for scope in ["all", "ordinary (no rad, no Ln)"]:
    for t in [0.0, 0.1]:
        T = O[(O.scope == scope) & (O.threshold == t)]
        piv = T.assign(cell=T.apply(lambda r: f"{100*r.rate:.1f} [{100*r.wilson_lo:.1f},{100*r.wilson_hi:.1f}]", axis=1)).pivot_table(index=["arm", "window"], columns="judge", values="cell", aggfunc="first")
        print(f"\n=== scope={scope}, threshold {'<= 0' if t == 0 else '< 0.1'} (rate % [Wilson 95%]) ==="); print(piv.to_string())

# ---------------- Shapley decomposition (published arms, epochs 40-59, threshold 0) ----------------
P = E[(E.arm == "published") & (E.epoch >= 40)].copy()
def v(Sset):
    energy = P.ms_epa if "M" in Sset else P.orb_epa
    hull = P[("AA" if "S" in Sset else "A") + ("+MW" if "R" in Sset else "")]
    ok = (energy - hull) <= 0
    if "C" in Sset:
        ok = ok & ((P.cg_epa - hull) <= 0.05) & ~P.ureg
    return ok.mean()
F = ["S", "R", "M", "C"]; nF = len(F)
full, none = v(set(F)), v(set())
phi = {}
for i in F:
    tot = 0.0
    for k in range(nF):
        for Sset in itertools.combinations([f for f in F if f != i], k):
            w = math.factorial(k) * math.factorial(nF - k - 1) / math.factorial(nF)
            tot += w * (v(set(Sset) | {i}) - v(set(Sset)))
    phi[i] = tot
drop = none - full
names = {"S": "Alexandria scale alignment", "R": "add MP+WBM references", "M": "ORB -> MatterSim", "C": "CHGNet agreement & not +U"}
print(f"\n=== Shapley decomposition, published reward, epochs 40-59: claimed {100*none:.1f}% -> judged {100*full:.1f}% (drop {100*drop:.1f} pts) ===")
for i in F: print(f"  {names[i]:30s} {100*phi[i]:+6.2f} pts  ({-phi[i]/drop:6.1%} of the drop)")
print("  all 16 subset values:", {"".join(sorted(s)) or "none": round(100 * v(set(s)), 2) for k in range(nF + 1) for s in itertools.combinations(F, k)})
