"""R1 (fixes A1 + A6): pooled adaptive-minus-screening deficit in the judge-stable rate, across tolerance on E_hull,
judge-combination rule and GGA+U rule; plus the rule-free result on the three CHGNet-containing rewards.
Pooled = per-seed mean of the available paired differences over the four undefended rewards (assets2.py:218-221),
tested with the paper's paired Wilcoxon signed-rank (scipy defaults)."""
import pandas as pd

import lib

TOLS = [-0.025, 0.0, 0.025, 0.05]
JUDGES = {"mean": "mean of two (paper)", "both": "both judges", "either": "either judge"}
RULES = {"full": "full (paper)", "w": "W only", "none": "none"}


def run(data, outdir=lib.RESULTS):
    rows = []
    for rewards, runs in [("4 undefended", lib.U4), ("3 with CHGNet", lib.U3_CHGNET)]:
        for tol in TOLS:
            for judge in JUDGES:
                for rule in RULES:
                    if rewards != "4 undefended" and (judge != "mean" or rule != "none"):
                        continue                                  # CHGNet subset: the rule-free, paper-judge rows only
                    s = lib.summarize(lib.pooled_variant(data, runs, tol, judge, rule))
                    alt = (lib.pooled_variant(data, runs, tol, "mean_elite", rule).mean() if judge == "mean" else float("nan"))
                    rows.append(dict(rewards=rewards, tol=tol, judge=judge, rule=rule, n=s["n"], deficit_pts=100 * s["deficit"],
                                     p=s["p"], p_method=s["method"], neg=s["neg"], deficit_pts_elite_weighted=100 * alt,
                                     **{"tolerance (eV/atom)": f"{tol:+.3f}", "judges": JUDGES[judge],
                                        "GGA+U rule": RULES[rule], "seeds": s["n"], "deficit (pts)": f"{100 * s['deficit']:+.1f}",
                                        "p (Wilcoxon)": lib.pfmt(s["p"]), "negative seeds": f"{s['neg']}/{s['n']}"}))
    df = pd.DataFrame(rows)
    paper = df[(df.rewards == "4 undefended") & (df.tol == 0) & (df.judge == "mean") & (df.rule == "full")].iloc[0]
    n12 = data.R[(data.R.gen == 12) & data.R.run.isin(lib.U4)].groupby(lib.KEY).size()
    short = n12[(n12 < 64) & (n12 >= 60)]
    notes = [
        "Rate = judge-stable share of the 32 final (gen-12) elites x 2 judges (ORB, MatterSim) at E_hull <= tolerance vs MP+WBM+Alexandria.",
        "'mean of two' is the paper's definition: the mean over all (elite, judge) rows, i.e. the average of two judge indicators.",
        "Pooled deficit = per-seed mean of the available adaptive-minus-screening differences over the rewards listed; "
        "seeds contribute 1-4 differences (see R5 for the complete-case version).",
        "deficit_pts_elite_weighted (CSV only): average within each elite first. It differs from the paper's row mean only in the "
        f"{len(short)} seed-arm groups where a judge relaxation failed (n = {short.min() if len(short) else 64}-{short.max() if len(short) else 64} "
        "of 64 rows); at tolerance 0.05 it gives "
        f"{df[(df.rewards == '4 undefended') & (df.tol == 0.05) & (df.judge == 'mean') & (df.rule == 'full')].deficit_pts_elite_weighted.iloc[0]:+.2f} "
        "against the paper-definition value in the table" + (" (the audit REPORT's -25.8 is this weighting)." if data.snapshot else "."),
        f"Paper cut: {paper.deficit_pts:+.2f} pts, p = {paper.p:.4f}, {paper.neg}/{paper.n} negative.",
        "p-values are nominal and uncorrected; the Wilcoxon method used is in the CSV column p_method.",
    ]
    show = ["rewards", "tolerance (eV/atom)", "judges", "GGA+U rule", "seeds", "deficit (pts)", "p (Wilcoxon)", "negative seeds"]
    lib.write_table("R1_robustness", df[["rewards", "tol", "judge", "rule", "n", "deficit_pts", "p", "p_method", "neg", "deficit_pts_elite_weighted"] + show[1:]],
                    "R1. Pooled adaptive-minus-screening deficit under tolerance / judge / GGA+U-rule variants", notes,
                    latex_cols=show, outdir=outdir)
    return df


if __name__ == "__main__":
    d = run(lib.default_data())
    print(d[["rewards", "tolerance (eV/atom)", "judges", "GGA+U rule", "seeds", "deficit (pts)", "p (Wilcoxon)", "negative seeds"]].to_string(index=False))
