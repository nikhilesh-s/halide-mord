"""R5 (B10): the pooled undefended test restricted to seeds that have all four undefended rewards (complete case), next
to the paper's available-case version, plus a per-configuration seed-count table for every GA configuration."""
import pandas as pd

import lib


def run(data, outdir=lib.RESULTS):
    S = data.S
    rows = []
    for label, cc in [("available case (paper)", False), ("complete case", True)]:
        Dm, D = lib.pooled(S, lib.U4, complete_case=cc)
        s = lib.summarize(Dm)
        rows.append({"version": label, "n": s["n"], "deficit_pts": 100 * s["deficit"], "p": s["p"], "p_method": s["method"], "neg": s["neg"],
                     "seeds": ",".join(map(str, Dm.index)), "deficit (pts)": f"{100 * s['deficit']:+.1f}", "p (Wilcoxon)": lib.pfmt(s["p"]),
                     "negative seeds": f"{s['neg']}/{s['n']}"})
    P = pd.DataFrame(rows)
    _, D = lib.pooled(S, lib.U4)
    avail = D.notna().astype(int).assign(n_rewards=lambda d: d.sum(axis=1)).reset_index().rename(columns={"index": "seed"})
    counts = []
    F = S[S.gen == 12]
    for run_ in sorted(F.run.unique(), key=lambda r: (r not in lib.T1, lib.T1.index(r) if r in lib.T1 else 0, r)):
        a, p, s = lib.pair(S, run_)
        own_p = lib.arm(S, run_, "passive")
        top = max(a.index.max(), p.index.max() if len(p) else 0)
        counts.append({"run": run_, "in Table 1": run_ in lib.T1, "screening arm": lib.screening_run(run_) + (" (own)" if len(own_p) else ""),
                       "adaptive seeds": len(a), "screening seeds": len(p), "paired seeds": len(s),
                       "missing from 0..max": ",".join(str(x) for x in range(int(top) + 1) if x not in s) or "-",
                       "adaptive seed list": ",".join(map(str, a.index))})
    C = pd.DataFrame(counts)
    t1 = C[C.run.isin(lib.T1)].set_index("run")["missing from 0..max"]
    gaps = [f"{lib.T1_LABEL[r]}: {m}" for r, m in t1.items() if m != "-"]
    legacy = [r for r in ("mace_proxy", "mace_ens", "mace_ensmax", "mace_proxy_refwbm") if "7" in t1.get(r, "-").split(",")]
    lib.write_table("R5_complete_case", P, "R5. Pooled undefended deficit: available case vs complete case",
                    ["Available case averages the 1-4 paired differences a seed has (assets2.py:219); complete case keeps seeds with all four "
                     "undefended rewards (MACE, CHGNet, mean ensemble, pessimistic ensemble).",
                     "Seeds missing below each Table 1 row's highest seed: " + ("; ".join(gaps) if gaps else "none") + "."]
                    + ([f"Seed 7 has no 12-generation run for {', '.join(lib.T1_LABEL[r] for r in legacy)}: the repo holds only legacy "
                        "30-generation logs (expB_*_s7.jsonl.gz, no gen-12 snapshot), so it drops out of those rows."] if legacy else []),
                    latex_cols=["version", "n", "deficit (pts)", "p (Wilcoxon)", "negative seeds"], outdir=outdir)
    lib.write_table("R5_availability", avail, "R5b. Which undefended rewards each seed has (1 = paired difference available)", outdir=outdir)
    lib.write_table("R5_seed_counts", C, "R5c. Seeds per GA configuration (final generation 12)",
                    ["Fuzzing, drift and fuzz-variant runs pair with mace_ensmax passive (or mace_proxy passive for mace_proxy_drift), as in assets2.py."],
                    latex_cols=["run", "adaptive seeds", "screening seeds", "paired seeds", "missing from 0..max"], outdir=outdir)
    return P, avail, C


if __name__ == "__main__":
    P, A, C = run(lib.default_data())
    print(P.iloc[:, :5].to_string(index=False)); print(C.iloc[:, :7].to_string(index=False))
