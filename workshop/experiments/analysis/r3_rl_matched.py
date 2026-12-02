"""R3 (A5): CrystalFormer-RL ordinary-chemistry judge-stable rate per seed for the four arms, distinct formulas, and the
pooled test against the matched-seed test. Window: epochs >= 40 (evaluated epochs 40, 45, 50, 55, 59). Ordinary =
no radioactive (Z >= 84, Tc, Pm) and no lanthanide element. Judge-stable = cf/rl_review.py standard judge at 0 eV/atom.
Matched seeds = seeds present in all four arms; they grow automatically when merge_new.py adds runs (e.g. masked s44)."""
import numpy as np
import pandas as pd
from scipy.stats import t as tdist

import lib

ARMS = ["published", "defended", "published+mask", "defended+mask"]
PAIRS = [("defended", "published"), ("defended+mask", "published+mask"), ("defended+mask", "published"), ("published+mask", "published")]


def run(data, outdir=lib.RESULTS):
    W = data.E[(data.E.epoch >= 40) & ~data.E.rad & ~data.E.ln]
    per = []
    for (a, s), g in W.groupby(["arm", "seed"]):
        hits = g[g.js]
        per.append({"arm": a, "seed": s, "n": len(g), "k": int(g.js.sum()), "rate": g.js.mean(),
                    "distinct_formulas": hits.formula.nunique(), "formulas": "; ".join(f"{f} x{c}" for f, c in hits.formula.value_counts().items())})
    P = pd.DataFrame(per).sort_values(["arm", "seed"], key=lambda c: c.map(ARMS.index) if c.name == "arm" else c)
    matched = sorted(set.intersection(*[set(P[P.arm == a].seed) for a in ARMS]))
    arm_rows = []
    for a in ARMS:
        g = P[P.arm == a]; gm = g[g.seed.isin(matched)]; r = g.rate.values
        lo, hi = (r.mean() + np.array([-1, 1]) * tdist.ppf(.975, len(r) - 1) * r.std(ddof=1) / np.sqrt(len(r))) if len(r) > 1 else (np.nan, np.nan)
        hits = W[(W.arm == a) & W.js]
        arm_rows.append({"arm": a, "seeds": ",".join(map(str, g.seed)), "k": int(g.k.sum()), "n": int(g.n.sum()),
                         "pooled_rate": g.k.sum() / g.n.sum(), "seed_mean_rate": r.mean(), "seed_t95_lo": lo, "seed_t95_hi": hi,
                         "distinct_formulas": hits.formula.nunique(), "k_matched": int(gm.k.sum()), "n_matched": int(gm.n.sum())})
    A = pd.DataFrame(arm_rows).set_index("arm")
    tests = []
    for x, y in PAIRS:
        for scope, kx, nx, ky, ny in [("pooled, all seeds", A.k[x], A.n[x], A.k[y], A.n[y]),
                                       (f"matched seeds {'/'.join(map(str, matched))}", A.k_matched[x], A.n_matched[x], A.k_matched[y], A.n_matched[y])]:
            p = lib.fisher(kx, nx, ky, ny)
            tests.append({"comparison": f"{x} vs {y}", "scope": scope, "k1": kx, "n1": nx, "k2": ky, "n2": ny, "p_fisher": p,
                          "counts": f"{kx}/{nx} vs {ky}/{ny}", "rates (%)": f"{100 * kx / nx:.1f} vs {100 * ky / ny:.1f}", "p (Fisher)": lib.pfmt(p)})
    T = pd.DataFrame(tests)
    disp = P.assign(**{"rate (%)": (100 * P.rate).round(1), "hits": P.k.astype(str) + "/" + P.n.astype(str)})
    lib.write_table("R3_rl_per_seed", disp[["arm", "seed", "n", "k", "rate", "distinct_formulas", "hits", "rate (%)", "formulas"]],
                    "R3. Ordinary-chemistry judge-stable samples per seed, epochs 40-59",
                    [f"Matched seeds (present in all four arms): {matched}."],
                    latex_cols=["arm", "seed", "hits", "rate (%)", "distinct_formulas"], outdir=outdir)
    Ad = A.reset_index().assign(**{"pooled (%)": lambda d: (100 * d.pooled_rate).round(1),
                                   "seed mean [t95] (%)": lambda d: [f"{100 * m:.1f} [{100 * l:.1f}, {100 * h:.1f}]" for m, l, h in
                                                                     zip(d.seed_mean_rate, d.seed_t95_lo, d.seed_t95_hi)]})
    lib.write_table("R3_rl_arms", Ad, "R3b. Arm totals, seed-level intervals and distinct formulas",
                    ["seed t95: t interval over per-seed rates (2-3 seeds), which, unlike the Wilson interval on pooled samples, respects seed clustering."],
                    latex_cols=["arm", "seeds", "k", "n", "pooled (%)", "seed mean [t95] (%)", "distinct_formulas"], outdir=outdir)
    lib.write_table("R3_rl_tests", T, "R3c. Pooled vs matched-seed Fisher tests (ordinary chemistry, epochs 40-59)",
                    ["Pooled-sample Fisher ignores seed clustering; with 2-3 seeds per arm no test can separate the arms."],
                    latex_cols=["comparison", "scope", "counts", "rates (%)", "p (Fisher)"], outdir=outdir)
    return P, A, T, matched


if __name__ == "__main__":
    P, A, T, m = run(lib.default_data())
    print(P.to_string(index=False)); print(A.to_string()); print(T[["comparison", "scope", "counts", "p (Fisher)"]].to_string(index=False))
