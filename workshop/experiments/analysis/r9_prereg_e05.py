"""R9: the preregistered E05 replication (workshop/experiments/ga/PREREG.md), primary endpoint and secondary endpoints
S1-S6, exactly as written there. Seeds 30-39 only, generation 12, rewards chgnet_proxy / mace_ens / mace_ensmax.
Reads only the E05 outputs (E04/E05/*.seed_level_v2.csv and *.rows2.csv) that merge_new.py loads into data.e05, never
the snapshot or other incoming seeds; does nothing when they are absent.

Primary: st (rule-free judge-stable rate, share of the 64 (elite, judge) rows with true <= 0); d(r, s) = st(adaptive) -
st(screening); D(s) = mean of d(r, s) over the available rewards, .dropna(); one-sided Wilcoxon exactly as PREREG.md pins it
(scipy 1.18.1): wilcoxon(D, alternative="less", zero_method="wilcox", method=PermutationMethod(n_resamples=np.inf)), i.e.
all 2^n sign patterns; confirmed if p < 0.05. Cells are used if they have >= 60 of 64 judge rows. A complete run gives
10 seed-level cells (2 arms x checkpoints 0, 2, 4, 8, 12); runs with fewer are reported."""
from types import SimpleNamespace

import numpy as np
import pandas as pd
import scipy
from scipy.stats import PermutationMethod, wilcoxon

import lib

REWARDS = ["chgnet_proxy", "mace_ens", "mace_ensmax"]
SEEDS = list(range(30, 40))
ALPHA = 0.05
PREREG_SCIPY = "1.18.1"
WILCOXON_KW = dict(alternative="less", zero_method="wilcox", method=PermutationMethod(n_resamples=np.inf))   # PREREG.md "Test"


def d_table(S, col):
    """PREREG.md primary-endpoint code, verbatim apart from the input frame: seeds x rewards table of d(r, s)."""
    S = S[(S.gen == 12) & S.seed.between(30, 39) & S.run.isin(REWARDS) & (S.n >= 60 if "n" in S else True)]
    d = S.pivot_table(index=["seed", "run"], columns="arm", values=col)
    for a in ("adaptive", "passive"):
        if a not in d: d[a] = np.nan
    return (d.adaptive - d.passive).unstack("run").reindex(index=SEEDS, columns=REWARDS)


def endpoint(name, definition, dr):
    D = dr.mean(axis=1).dropna()                               # mean over the available rewards; seeds with none dropped
    if len(D) == 0:
        return {"endpoint": name, "definition": definition, "n_seeds": 0, "p": np.nan}, D
    p = wilcoxon(D, **WILCOXON_KW).pvalue if len(D) >= 2 and (D != 0).any() else np.nan   # < 2 seeds: not computable
    lo, hi = lib.boot_ci(D) if len(D) > 1 else (np.nan, np.nan)
    return {"endpoint": name, "definition": definition, "n_seeds": len(D), "seeds": ",".join(map(str, D.index)),
            "mean_D_pts": 100 * D.mean(), "ci_lo_pts": 100 * lo, "ci_hi_pts": 100 * hi, "n_negative": int((D < 0).sum()),
            "p": p, "method": "exact enumeration of 2^n sign patterns"}, D


def run(data, outdir=lib.RESULTS):
    if data.e05 is None:
        print("r9_prereg_e05: no E05 outputs loaded (merge_new.py --incoming with an E04/E05 folder); nothing to do", flush=True)
        return None
    S, R = data.e05.S, data.e05.R
    rows, D_primary = [], None
    dr = d_table(S, "st")
    r, D_primary = endpoint("primary", "rule-free st, tau = 0, mean of the two judges' rows", dr)
    r["decision"] = ("confirmed" if r["p"] < ALPHA else "not confirmed") if r["p"] == r["p"] else "not computable"
    rows.append(r)
    rows.append(endpoint("S1", "W-only rule (st_w)", d_table(S, "st_w"))[0])
    rows.append(endpoint("S2", "full GGA+U rule (st_strict, the paper's metric)", d_table(S, "st_strict"))[0])
    ns = lambda: SimpleNamespace(R=R, S=S)
    for tau in (0.025, 0.05):
        for rule, lab in (("none", "rule-free"), ("full", "full rule")):
            name = f"S3 tau={tau} {lab}"
            if R is None: rows.append({"endpoint": name, "definition": "needs rows2", "n_seeds": 0, "p": np.nan}); continue
            v = lib.variant_seed_level(ns(), tau, "mean", rule, gen=12)
            rows.append(endpoint(name, f"true <= {tau} eV/atom, {lab}", d_table(v, "v"))[0])
    for judge in ("both", "either"):
        name = f"S4 {judge} judges"
        if R is None: rows.append({"endpoint": name, "definition": "needs rows2", "n_seeds": 0, "p": np.nan}); continue
        v = lib.variant_seed_level(ns(), 0.0, judge, "none", gen=12)
        rows.append(endpoint(name, "rule-free, tau = 0, elite stable for " + ("both judges" if judge == "both" else "at least one judge") + ", mean over the 32 elites", d_table(v, "v"))[0])
    for rew in REWARDS:
        rows.append(endpoint(f"S5 {rew}", f"per reward: d({rew}, s) alone", dr[[rew]])[0])
    E = pd.DataFrame(rows)
    for c in ["seeds", "mean_D_pts", "ci_lo_pts", "ci_hi_pts", "n_negative", "method", "decision"]:
        if c not in E: E[c] = np.nan
    E["p (one-sided)"] = [lib.pfmt(p) for p in E.p]
    E["mean D [95% CI] (pts)"] = [f"{m:+.1f} [{lo:+.1f}, {hi:+.1f}]" if n else "--" for m, lo, hi, n in
                                  zip(E.mean_D_pts, E.ci_lo_pts, E.ci_hi_pts, E.n_seeds)]
    E["negative"] = [f"{int(k)}/{n}" if n else "--" for k, n in zip(E.n_negative.fillna(0), E.n_seeds)]
    # all ten D(s) and all 30 d(r, s) of the primary endpoint
    DT = dr.rename(columns=lambda c: f"d({c})").assign(D=D_primary.reindex(SEEDS)).reset_index().rename(columns={"index": "seed"})
    # S6: collapse, descriptive
    F = S[(S.gen == 12) & S.seed.isin(SEEDS) & S.run.isin(REWARDS) & (S.n >= 60)]
    coll = [{"reward": rew, "arm": a, "collapsed": int((g.st_strict < .05).sum()), "runs": len(g),
             "share": f"{int((g.st_strict < .05).sum())}/{len(g)}"}
            for rew in REWARDS + ["all three"] for a in ("adaptive", "passive")
            for g in [F[(F.arm == a) & ((F.run == rew) if rew != "all three" else F.run.isin(REWARDS))]]]
    C = pd.DataFrame(coll)
    # exclusions (PREREG.md "Data handling": every exclusion is reported)
    have = set(map(tuple, F[["run", "seed", "arm"]].values))
    miss = [{"reward": rew, "seed": s, "arm": a} for rew in REWARDS for s in SEEDS for a in ("adaptive", "passive") if (rew, s, a) not in have]
    X = pd.DataFrame(miss, columns=["reward", "seed", "arm"])
    dropped = [s for s in SEEDS if s not in D_primary.index]
    cells = S[S.seed.isin(SEEDS) & S.run.isin(REWARDS)].groupby(["run", "seed"]).size().reindex(
        pd.MultiIndex.from_product([REWARDS, SEEDS], names=["run", "seed"]), fill_value=0)
    short = cells[cells < 10]
    prim = E.iloc[0]
    notes = [f"Decision (primary, alpha = {ALPHA}): {prim.decision}. One-sided p = {lib.pfmt(prim.p)} on {prim.n_seeds} seeds, "
             f"by exact enumeration of all sign patterns (PREREG.md's pinned call), scipy {scipy.__version__}"
             + ("." if scipy.__version__ == PREREG_SCIPY else f" -- PREREG.md pins scipy {PREREG_SCIPY}; re-run with it before reporting."),
             f"(reward, seed) runs with fewer than the 10 seed-level cells of a complete run: {len(short)}"
             + (": " + "; ".join(f"{r} s{sd} ({n})" for (r, sd), n in short.items()) if len(short) else "") + ".",
             "Secondary endpoints: nominal p, no multiplicity correction; none can turn 'not confirmed' into 'confirmed'.",
             f"Missing (reward, seed, arm) cells (fewer than 60 judge rows or no run): {len(X)}"
             + (": " + "; ".join(f"{r.reward} s{r.seed} {r.arm}" for r in X.itertuples()) if len(X) else "") + ".",
             f"Seeds dropped (no reward left): {dropped or 'none'}.",
             "Bootstrap: 95% percentile interval over seeds, 10,000 resamples, numpy default_rng(0), as assets2.py."]
    show = ["endpoint", "definition", "n_seeds", "mean D [95% CI] (pts)", "negative", "p (one-sided)"]
    lib.write_table("R9_prereg_endpoints", E, "R9. Preregistered E05 replication (ga/PREREG.md): primary and secondary endpoints",
                    notes, latex_cols=show, outdir=outdir)
    lib.write_table("R9_prereg_D", DT, "R9b. Primary endpoint: D(s) and d(r, s) for every seed (fractions)", outdir=outdir)
    lib.write_table("R9_prereg_collapse", C, "R9c. S6: collapsed runs (st_strict < 0.05), descriptive",
                    latex_cols=["reward", "arm", "share"], outdir=outdir)
    lib.write_table("R9_prereg_exclusions", X, "R9d. Missing (reward, seed, arm) cells", outdir=outdir)
    return E, DT, C, X


if __name__ == "__main__":
    print("R9 runs through merge_new.py (needs the E05 outputs); run_all.sh on the snapshot skips it.")
