"""R4 (B1): Table 1 recomputed with every column of the fuzzing row on the seeds that have a screening partner.
Fuzzing has no screening arm of its own; Table 1 pairs it with the pessimistic ensemble's screening arm
(mace_ensmax passive), which exists for fewer seeds. The paper printed the adaptive mean and collapse count over all
fuzzing seeds next to a delta, CI and p computed on the paired seeds. Holm is over the 8 rows, as in the paper."""
import pandas as pd

import lib


def table1(S):
    rows, praw, pmeth = [], [], []
    for run_ in lib.T1:
        a, p, s = lib.pair(S, run_)
        pr, pm = lib.wtest(a.loc[s] - p.loc[s]); praw.append(pr); pmeth.append(pm)
    for run_, pr, pm, ph in zip(lib.T1, praw, pmeth, lib.holm(praw)):
        a, p, s = lib.pair(S, run_)
        lo, hi = lib.boot_paired_ci(a.loc[s], p.loc[s])
        d = a.loc[s].mean() - p.loc[s].mean()
        rows.append({"run": run_, "n_adaptive": len(a), "n_paired": len(s), "adaptive_all": a.mean(), "adaptive_paired": a.loc[s].mean(),
                     "screening_paired": p.loc[s].mean(), "delta": d, "ci_lo": lo, "ci_hi": hi, "p_raw": pr, "p_method": pm, "p_holm": ph,
                     "collapsed_all": int((a < .05).sum()), "collapsed_paired": int((a.loc[s] < .05).sum())})
    return pd.DataFrame(rows)


def run(data, outdir=lib.RESULTS):
    T = table1(data.S)
    disp = []
    for r in T.itertuples():
        unpaired = r.n_paired < r.n_adaptive
        disp.append({"reward": lib.T1_LABEL[r.run],
                     "seeds": f"{r.n_paired} of {r.n_adaptive}*" if unpaired else str(r.n_adaptive),
                     "adaptive": lib.pct(r.adaptive_paired), "screening": lib.pct(r.screening_paired),
                     "delta [95% CI]": f"{100 * r.delta:+.1f} [{100 * r.ci_lo:+.1f}, {100 * r.ci_hi:+.1f}]",
                     "p_Holm": lib.pfmt(r.p_holm), "collapsed": f"{r.collapsed_paired}/{r.n_paired}" + (f" ({r.collapsed_all}/{r.n_adaptive} all runs)" if unpaired else "")})
    D = pd.concat([T, pd.DataFrame(disp)], axis=1)
    unp = T[T.n_paired < T.n_adaptive]
    notes = [f"*{lib.T1_LABEL[r.run]}: {r.n_adaptive} adaptive runs, of which {r.n_paired} have a screening partner "
             f"({lib.screening_run(r.run)} passive). Every column of this row uses those {r.n_paired} seeds: adaptive "
             f"{100 * r.adaptive_paired:.1f}, against {100 * r.adaptive_all:.1f} over all {r.n_adaptive} runs"
             + (" (the value the paper printed, so its delta did not equal adaptive minus screening)." if data.snapshot and r.run == "fuzz" else ".")
             for r in unp.itertuples()]
    notes += [("Every other row's" if len(unp) else "Every row's") + " adaptive and screening arms cover the same seeds.",
              "Delta: paired seed-bootstrap 95% CI (10,000 resamples, rng 0); p: paired Wilcoxon (method in CSV column p_method), "
              "Holm over the 8 rows."]
    lib.write_table("R4_table1_fuzz_paired", D, "R4. Table 1 with the fuzzing row on its paired seeds", notes,
                    latex_cols=["reward", "seeds", "adaptive", "screening", "delta [95% CI]", "p_Holm", "collapsed"], outdir=outdir)
    return T


if __name__ == "__main__":
    print(run(lib.default_data()).round(4).to_string(index=False))
