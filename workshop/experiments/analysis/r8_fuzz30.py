"""R8 (A3): 30-generation runs. Fuzzing vs screening (and the combined defense) at the final generation on matched
seeds, and peak-to-final declines. Seeds, generations and the matched set are discovered from the data, so the script
re-runs unchanged when merge_new.py adds fuzz_g30 seeds. Pairing follows assets2.py:253: fuzzing and the undefended
ensemble use the undefended ensemble's 30-generation screening arm; the combined defense uses its own."""
import pandas as pd

import lib

ARMS = {"fuzzing": ("fuzz_g30", "adaptive"), "combined defense": ("mace_ensmax_refwbm_g30", "adaptive"),
        "undefended pess. ens.": ("mace_ensmax_g30", "adaptive"), "screening (pess. ens.)": ("mace_ensmax_g30", "passive"),
        "screening (combined reward)": ("mace_ensmax_refwbm_g30", "passive")}
PAIRS = [("fuzzing", "screening (pess. ens.)"), ("combined defense", "screening (combined reward)"),
         ("undefended pess. ens.", "screening (pess. ens.)"), ("fuzzing", "combined defense")]


def curves(S, run_, a):
    t = S[(S.run == run_) & (S.arm == a)].pivot(index="seed", columns="gen", values="st_strict")
    return t.dropna()                                                   # seeds with every snapshot


def run(data, outdir=lib.RESULTS):
    S = data.S
    C = {k: curves(S, *v) for k, v in ARMS.items()}
    final = max(c.columns.max() for c in C.values())
    fin = {k: c[final] for k, c in C.items()}
    matched_all = sorted(set.intersection(*(set(v.index) for v in fin.values())))
    rows = []
    for x, y in PAIRS:
        s = sorted(set(fin[x].index) & set(fin[y].index))
        for scope, ss in [("pair's common seeds", s), ("seeds common to all five arms", matched_all)]:
            a, b = fin[x].loc[ss], fin[y].loc[ss]
            p, pm = lib.wtest(a - b)
            rows.append({"comparison": f"{x} vs {y}", "scope": scope, "n": len(ss), "seeds": ",".join(map(str, ss)), "a": a.mean(), "b": b.mean(),
                         "delta": a.mean() - b.mean(), "p": p, "p_method": pm, f"gen {final}": f"{lib.pct(a.mean())} vs {lib.pct(b.mean())}",
                         "delta (pts)": f"{100 * (a.mean() - b.mean()):+.1f}", "p (Wilcoxon)": lib.pfmt(p)})
    F = pd.DataFrame(rows)
    pk = []
    for k, c in C.items():
        m = c.mean(); g = int(m.idxmax()); d = c[g] - c[final]
        p, pm = lib.wtest(c[g] - c[final])
        pk.append({"arm": k, "n": len(c), "peak_gen": g, "peak": m[g], "final": m[final], "p": p, "p_method": pm, "n_decline": int((d > 0).sum()),
                   "min_attainable_p": 2 / 2 ** len(c), "peak gen (post hoc)": g, "peak -> final (%)": f"{lib.pct(m[g])} -> {lib.pct(m[final])}",
                   "seeds declining": f"{int((d > 0).sum())}/{len(c)}", "p (Wilcoxon)": "n/a" if p != p else f"{p:.4f}"})
    P = pd.DataFrame(pk)
    traj = pd.concat({k: c.loc[[s for s in matched_all if s in c.index]].mean() * 100 for k, c in C.items()}, axis=1).T.round(2)
    traj.columns = [f"gen {g}" for g in traj.columns]; traj.insert(0, "n_seeds", len(matched_all))
    traj = traj.reset_index().rename(columns={"index": "arm"})
    f12 = lib.arm(S, "fuzz", "adaptive")
    g30 = sorted(C["fuzzing"].index)
    rep = {"fuzz (12-gen runs) at gen 12, on the fuzz_g30 seeds": 100 * f12.loc[[s for s in g30 if s in f12.index]].mean(),
           "fuzz (12-gen runs) at gen 12, all seeds": 100 * f12.mean(), "n all seeds": len(f12),
           "fuzz_g30 at gen 12": 100 * C["fuzzing"][12].mean() if 12 in C["fuzzing"] else float("nan"),
           f"screening (pess. ens.) gen {final}, all its seeds": 100 * fin["screening (pess. ens.)"].mean(),
           "n screening seeds": len(fin["screening (pess. ens.)"])}
    notes = [f"Final generation {final}. Fuzzing seeds: {g30}. Peak generation is picked after the fact from the mean curve, so its p is optimistic; "
             f"with n seeds the smallest attainable two-sided Wilcoxon p is 2/2^n ({2 / 2 ** len(g30):.4f} for n={len(g30)}).",
             "Representativeness: " + "; ".join(f"{k} {v:.1f}" if isinstance(v, float) else f"{k} {v}" for k, v in rep.items()) + ".",
             "Arms with fewer seeds than the matched set are compared on the pair's common seeds; 'seeds common to all five arms' is the strict match."]
    lib.write_table("R8_fuzz30_final", F, f"R8a. 30-generation runs at the final generation, matched seeds", notes,
                    latex_cols=["comparison", "scope", "n", f"gen {final}", "delta (pts)", "p (Wilcoxon)"], outdir=outdir)
    lib.write_table("R8_fuzz30_peak", P, "R8b. Peak-to-final decline of the judge-stable rate (per arm, all its seeds)", notes[:1],
                    latex_cols=["arm", "n", "peak gen (post hoc)", "peak -> final (%)", "seeds declining", "p (Wilcoxon)"], outdir=outdir)
    lib.write_table("R8_fuzz30_trajectory", traj, "R8c. Mean judge-stable rate (%) by generation on the seeds common to all arms", outdir=outdir)
    return F, P, traj, rep


if __name__ == "__main__":
    F, P, T, rep = run(lib.default_data())
    print(F.iloc[:, :8].round(4).to_string(index=False)); print(P.iloc[:, :8].round(4).to_string(index=False)); print(T.to_string(index=False)); print(rep)
