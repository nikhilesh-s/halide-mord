"""R6 (B11): each comparison the audit lists in B11, recomputed on matched seeds (the seeds every arm in the comparison
has), next to the value as the paper quotes it (each arm over its own seeds). Final generation 12, judge-stable rate
with the paper's definition. Values are percentages (rates) or percentage points (deficits = adaptive - screening)."""
import pandas as pd
from scipy.stats import page_trend_test

import lib

# screening partner used for pressure (dose) comparisons, assets2.py:248-253
DOSE_SCREEN = {"fuzz_pop192": "mace_ensmax_pop192", "fuzz": "mace_ensmax", "fuzz_pop48": "mace_ensmax_pop48"}


def deficit(S, run_):
    if run_ in DOSE_SCREEN:
        a, p = lib.arm(S, run_, "adaptive"), lib.arm(S, DOSE_SCREEN[run_], "passive")
        s = a.index.intersection(p.index)
    else:
        a, p, s = lib.pair(S, run_)
    return a.loc[s] - p.loc[s]


PAGE_H1 = {-1: "decreases from pop 192 to 48", +1: "increases from pop 192 to 48"}


def compare(name, series, kind, test="wilcoxon", own_seeds=None, direction=None):
    """series: {label: per-seed Series}. Returns one row per arm. own_seeds: instead of matching, give each arm its own
    seeds that satisfy this predicate (used only to show where the audit's seeds-0-9 numbers come from).
    direction (Page test): -1 tests for a value that decreases along the series order, +1 for one that increases;
    assets2.py:229 uses -1 for the undefended deficit (pTrendU) and +1 for the combined defense's (pTrendC)."""
    m = sorted(set.intersection(*(set(x.index) for x in series.values())))
    sel = {lab: ([s for s in x.index if own_seeds(s)] if own_seeds else m) for lab, x in series.items()}
    vals = [x.loc[m] for x in series.values()]
    method, h1 = "", ""
    if test == "wilcoxon" and len(vals) == 2: p, method = lib.wtest(vals[0] - vals[1])
    elif test == "page" and len(m) >= 5:
        p = page_trend_test(pd.concat([direction * v for v in vals], axis=1).values).pvalue; h1 = ("adaptive - screening " if kind.startswith("deficit") else "adaptive yield ") + PAGE_H1[direction]
    else: p = float("nan")
    rows = []
    for i, (lab, x) in enumerate(series.items()):
        rows.append({"comparison": name, "kind": kind, "arm": lab, "n_quoted": len(x), "quoted": 100 * x.mean(),
                     "n_matched": len(sel[lab]), "matched": 100 * x.loc[sel[lab]].mean(), "p_matched": p if i == 0 else float("nan"),
                     "test": test if i == 0 else "", "p_method": method if i == 0 else "", "page_H1": h1 if i == 0 else "",
                     "matched_seeds": ",".join(map(str, sel[lab]))})
    return rows


def run(data, outdir=lib.RESULTS):
    S = data.S
    A = lambda r: lib.arm(S, r, "adaptive")
    rows = []
    rows += compare("drift control, pessimistic: selected vs no selection", {"selected (mace_ensmax)": A("mace_ensmax"),
                    "drift (mace_ensmax_drift)": A("mace_ensmax_drift")}, "rate (%)")
    rows += compare("drift control, MACE: selected vs no selection", {"selected (mace_proxy)": A("mace_proxy"),
                    "drift (mace_proxy_drift)": A("mace_proxy_drift")}, "rate (%)")
    for base, lab, sign in [("mace_ensmax", "undefended", -1), ("mace_ensmax_refwbm", "combined defense", +1)]:   # paper's directions
        ser = {f"pop {p}": deficit(S, base + t) for p, t in [(192, "_pop192"), (96, ""), (48, "_pop48")]}
        rows += compare(f"population 192/96/48, {lab}: deficit", ser, "deficit (pts)", test="page", direction=sign)
        rows += compare(f"population 192/96/48, {lab}: deficit, each arm's own seeds 0-9 (the audit's 'matched', not matched)", ser, "deficit (pts)",
                        test="none", own_seeds=lambda s: s < 10)
        rows += compare(f"population 192/96/48, {lab}: adaptive yield", {f"pop {p}": A(base + t) for p, t in
                        [(192, "_pop192"), (96, ""), (48, "_pop48")]}, "rate (%)", test="page", direction=-1)
    rows += compare("population 192/96/48, fuzzing: deficit", {f"pop {p}": deficit(S, r) for p, r in
                    [(192, "fuzz_pop192"), (96, "fuzz"), (48, "fuzz_pop48")]}, "deficit (pts)", test="page", direction=+1)
    rows += compare("random vs targeted competitors", {"targeted (fuzz)": A("fuzz"), "random (fuzz_rand)": A("fuzz_rand")}, "rate (%)")
    rows += compare("competitors per round 8/24/48", {"8 (fuzz_B8)": A("fuzz_B8"), "24 (fuzz)": A("fuzz"), "48 (fuzz_B48)": A("fuzz_B48")},
                    "rate (%)", test="none")
    D = pd.DataFrame(rows)
    disp = D.assign(**{"as quoted": [f"{v:.1f} (n={n})" for v, n in zip(D.quoted, D.n_quoted)],
                       "on matched seeds": [f"{v:.1f} (n={n})" for v, n in zip(D.matched, D.n_matched)],
                       "p (matched)": [lib.pfmt(p) if t in ("wilcoxon", "page") else "" for p, t in zip(D.p_matched, D.test)]})
    own = D[D.comparison.str.startswith("population 192/96/48, undefended: deficit, each arm's own")]
    strict = D[D.comparison == "population 192/96/48, undefended: deficit"]
    notes = ["Tests: paired Wilcoxon for two arms (method in CSV column p_method); Page's trend test for population series, one-sided "
             "in the direction given by page_H1 (adaptive minus screening, or the adaptive yield, along pop 192 -> 96 -> 48). "
             "Deficit directions follow assets2.py:229: decreasing for the undefended ensemble (pTrendU), increasing for the combined "
             "defense (pTrendC) and, by analogy, for fuzzing; the yield test is the decreasing one (code_audit.md N3). Uncorrected.",
             "Fuzzing population arms pair with the screening arm of the same population (pressure figure); fuzzing at pop 96 pairs with mace_ensmax passive.",
             "Undefended deficits on each arm's own seeds 0-9 (not matched): " + " / ".join(f"{v:.1f} (n={n})" for v, n in zip(own.matched, own.n_matched))
             + f"; on strictly matched seeds: " + " / ".join(f"{v:.1f}" for v in strict.matched) + f" (n={strict.n_matched.iloc[0]})"
             + (". The audit's B11 'matched' -5.5/-5.6/-7.7 is the former." if data.snapshot else "."),
             "The 30-generation horizon arms are analysed in R8."]
    lib.write_table("R6_matched", disp, "R6. B11 comparisons on matched seeds", notes,
                    latex_cols=["comparison", "arm", "as quoted", "on matched seeds", "p (matched)", "page_H1"], outdir=outdir)
    return D


if __name__ == "__main__":
    D = run(lib.default_data())
    print(D.drop(columns=["matched_seeds"]).round(3).to_string(index=False))
