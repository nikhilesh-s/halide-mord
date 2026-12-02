"""R2 (A6): collapse counts and the Fisher tests behind "defenses cut collapse", at tolerances 0, 0.025 and 0.05 eV/atom.
Collapse = a seed whose final (gen-12) judge-stable rate is below 5% (assets2.py:77, 89-96). Judge rule: mean of two
(paper); GGA+U rule: full (paper). Also the defense-row deltas (adaptive minus screening, Table 1 pairing) per tolerance."""
import pandas as pd

import lib

TOLS = [0.0, 0.025, 0.05]
UNDEF6 = ["mace_proxy", "chgnet_proxy", "mace_ens", "mace_ensmax", "mace_proxy_refwbm", "mace_proxy_cov10"]


def run(data, outdir=lib.RESULTS):
    coll, delta = [], []
    for tol in TOLS:
        v = lib.variant_seed_level(data, tol, "mean", "full", gen=12)
        c = lambda run_, a: (int((lib.arm(v, run_, a, "v") < .05).sum()), len(lib.arm(v, run_, a, "v")))
        pess, comb, fuzz, scr = c("mace_ensmax", "adaptive"), c("mace_ensmax_refwbm", "adaptive"), c("fuzz", "adaptive"), c("mace_ensmax", "passive")
        und = [c(r, "adaptive") for r in UNDEF6]; undp = [c(r, "passive") for r in UNDEF6]
        ku, nu = sum(k for k, _ in und), sum(n for _, n in und)
        p_comb, p_fuzz = lib.fisher(*comb, *pess), lib.fisher(*fuzz, *pess)
        coll.append({"tol": tol, "pess_k": pess[0], "pess_n": pess[1], "comb_k": comb[0], "comb_n": comb[1], "fuzz_k": fuzz[0],
                     "fuzz_n": fuzz[1], "screen_k": scr[0], "screen_n": scr[1], "p_comb_vs_pess": p_comb, "p_fuzz_vs_pess": p_fuzz,
                     "tolerance (eV/atom)": f"{tol:.3f}", "pessimistic": f"{pess[0]}/{pess[1]}", "combined": f"{comb[0]}/{comb[1]}",
                     "fuzzing": f"{fuzz[0]}/{fuzz[1]}", "screening (pess.)": f"{scr[0]}/{scr[1]}",
                     "undefended+single-fix (6 rows)": f"{ku}/{nu}", "their screening": f"{sum(k for k, _ in undp)}/{sum(n for _, n in undp)}",
                     "Fisher comb. vs pess.": lib.pfmt(p_comb), "Fisher fuzz vs pess.": lib.pfmt(p_fuzz)})
        for run_ in ["mace_ensmax", "mace_ensmax_refwbm", "fuzz"]:
            a, p, s = lib.pair(v, run_, "v")
            d = (a.loc[s] - p.loc[s]).mean(); pw, pm = lib.wtest(a.loc[s] - p.loc[s])
            delta.append({"tol": tol, "run": run_, "n_pairs": len(s), "delta_pts": 100 * d, "p": pw, "p_method": pm,
                          "tolerance (eV/atom)": f"{tol:.3f}", "reward": lib.T1_LABEL[run_], "paired seeds": len(s),
                          "adaptive": lib.pct(a.loc[s].mean()), "screening": lib.pct(p.loc[s].mean()),
                          "delta (pts)": f"{100 * d:+.1f}", "p (Wilcoxon, uncorrected)": lib.pfmt(pw)})
    C, D = pd.DataFrame(coll), pd.DataFrame(delta)
    show = ["tolerance (eV/atom)", "pessimistic", "combined", "fuzzing", "screening (pess.)", "undefended+single-fix (6 rows)",
            "their screening", "Fisher comb. vs pess.", "Fisher fuzz vs pess."]
    lib.write_table("R2_collapse", C, "R2. Collapsed seeds (final judge-stable rate < 5%) by tolerance",
                    [f"Counts are adaptive-arm seeds unless labelled screening. Fisher: two-sided exact, vs the pessimistic ensemble "
                     f"({C.pessimistic.iloc[0]} at tolerance {C.tol.iloc[0]:g}).",
                     "Judge rule: mean of two judges; GGA+U rule: full. Combined = pessimistic ensemble vs MP+WBM; fuzzing = pessimistic ensemble + hull fuzzing."],
                    latex_cols=show, outdir=outdir)
    lib.write_table("R2_defense_deltas", D, "R2b. Defense rows of Table 1 by tolerance (adaptive minus screening, paired seeds)",
                    ["Fuzzing pairs with the pessimistic ensemble's screening arm (20 seeds), as in Table 1. p is uncorrected."],
                    latex_cols=["tolerance (eV/atom)", "reward", "paired seeds", "adaptive", "screening", "delta (pts)", "p (Wilcoxon, uncorrected)"],
                    outdir=outdir)
    return C, D


if __name__ == "__main__":
    C, D = run(lib.default_data())
    print(C.iloc[:, 11:].to_string(index=False)); print(D.iloc[:, 5:].to_string(index=False))
