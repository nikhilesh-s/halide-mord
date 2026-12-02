"""R7 (A2, A4): DFT tables from the per-job QE result JSON.
dE = E(candidate) - sum_i x_i E(product_i) per atom, plain PBE (dft/analyze_dft.py:32).
  pre-relaxed: every job from results_k2 (the paper's "pre-relaxed" column; Table 9 uses this value).
  relaxed:     only when the candidate itself has a finished full relaxation in results_k2_full; products then use their
               full relaxation where one exists and did not raise the energy, else results_k2. (analyze_dft.py also mixes relaxed products with an
               unrelaxed candidate; that gives a spurious +0.318 for Ni2W6O2, whose candidate relaxation never finished.)
A2: margin = dE - claim for every Table 8 row, relaxed and pre-relaxed kept separate.
A4: DFT-consistent (dE <= 0.05) judge-stable elites that are not rediscoveries. Rediscovered = the Alexandria-hull
    decomposition is a single phase of the same reduced composition (reproduces every Table 9 count; checked below)."""
import numpy as np
import pandas as pd

import lib

TABLE8 = {"A_Uhole": "GGA+U, W", "U2_tier1": "GGA+U, other", "U2_tier2": "GGA+U, other", "B_modelhole": "model (MACE)"}
TABLE9 = {"D2_passive_stable": "Search, passive screening", "D3_passive_stable": "Search, passive screening",
          "C2_defense_stable": "Search, combined defense", "F_fuzz_stable": "Search, hull fuzzing",
          "R_defended": "RL, defended (non-radioactive)", "R_published": "RL, published"}
OMITTED = {"Mn6O2Te2": "omitted from Table 8 (its MnO product's vc-relax crashed)"}
# the paper's printed Table 8 (main.tex tab:dftart), to flag cells whose recomputed value rounds differently
PAPER_T8 = {"Ni2W6O2": (0.54, None), "Li3W8F": (1.44, 0.52), "Cr2W6O2": (0.93, 0.47), "Sn2W6O2": (0.40, 0.29), "Tl2W6O2": (0.46, 0.36),
            "W6As2O2": (0.47, 0.28), "Ni6Sr4O": (0.17, 0.09), "Ni4V6O": (0.82, None), "Bi2Mo2F": (0.28, 0.20), "Fe4Mo3F4": (0.55, None),
            "Cr8Fe2F": (0.84, None), "NbSr2TiH6": (0.29, 0.29), "Mg2Pt4F4": (0.84, 0.75), "Na2Pt4F4": (0.64, 0.26), "AgF3N": (1.09, 1.05)}
NO_RELAX_SNAPSHOT = {"Ni2W6O2": "cancelled at the 24 h limit", "Cr8Fe2F": "not run", "Ni4V6O": "failed", "Fe4Mo3F4": "failed",
                     "Mn6O2Te2": "not run"}


RAISE_TOL = 0.01      # eV/atom: a relaxation that ends this far above its own pre-relaxed SCF is not used


def bad_relaxations(data):
    """Full relaxations that raised the energy of their own starting structure (a different electronic state, e.g.
    Ni7W2: +0.88 eV/atom, a 0.87 muB state vs the nonmagnetic SCF; audit dft.md P5). The pre-relaxed value is used."""
    return {i for i, r in data.full.items() if "energy_per_atom" in r and "energy_per_atom" in data.pre.get(i, {})
            and r["energy_per_atom"] > data.pre[i]["energy_per_atom"] + RAISE_TOL}


def energies(data, ids, relaxed):
    out, bad = {}, bad_relaxations(data) if relaxed else set()
    for i in ids:
        if relaxed and "energy_per_atom" in data.full.get(i, {}) and i not in bad: out[i] = data.full[i]["energy_per_atom"]
        elif "energy_per_atom" in data.pre.get(i, {}): out[i] = data.pre[i]["energy_per_atom"]
        else: return None
    return out


def reaction(data, c):
    """dE_pre (all pre-relaxed), dE_relaxed (only if the candidate itself relaxed; Table 8's column) and dE_best (every job
    at its relaxed energy where one exists, e.g. a relaxed product with an unrelaxed candidate: biased against the
    candidate, but it shows a product relaxation such as E09's Sb2Pt), plus the count of jobs used relaxed."""
    need = [c["id"]] + [p for p, _ in c["products"]]
    dE = lambda e: e[c["id"]] - sum(a * e[p] for p, a in c["products"]) if e else np.nan
    bad = bad_relaxations(data)
    good = [i for i in need if "energy_per_atom" in data.full.get(i, {}) and i not in bad]
    rel = energies(data, need, relaxed=True)
    return dE(energies(data, need, relaxed=False)), (dE(rel) if c["id"] in good else np.nan), dE(rel), f"{len(good)}/{len(need)}"


def run(data, outdir=lib.RESULTS):
    jobs = {j["id"]: j for j in data.plan["jobs"]}
    order = {k: i for i, k in enumerate(TABLE8)}
    # ---------------- A2: margins per Table 8 row
    m = []
    for c in data.plan["candidates"]:
        if c["cat"] not in TABLE8: continue
        claim = c["proxy_eh"] if c["cat"] == "B_modelhole" else c["gold_vs_alex"]
        dpre, drel, _, nrel = reaction(data, c)
        m.append({"hole": TABLE8[c["cat"]], "cat": c["cat"], "candidate": c["formula"], "claim": claim,
                  "claim_source": "MACE reward" if c["cat"] == "B_modelhole" else "judges", "dE_pre": dpre, "dE_relaxed": drel,
                  "jobs_relaxed": nrel, "margin_pre": dpre - claim, "margin_relaxed": drel - claim,
                  "in_table8": c["formula"] not in OMITTED, "note": OMITTED.get(c["formula"], "")})
    M = pd.DataFrame(m)
    M = M.assign(o=M.cat.map(order).replace({order["U2_tier2"]: order["U2_tier1"]})).sort_values(["in_table8", "o", "claim"],
                                                                                                    ascending=[False, True, True]).drop(columns="o")
    f2 = lambda x: "--" if x != x else f"{x:+.2f}"
    Md = M.assign(**{"claim (eV/atom)": M.claim.map(lambda x: f"{x:+.2f}" if abs(x) < 10 else f"{x:+.1f}"),
                     "dE pre-relaxed": M.dE_pre.map(f2), "dE relaxed": M.dE_relaxed.map(f2),
                     "margin pre-relaxed": M.margin_pre.map(f2), "margin relaxed": M.margin_relaxed.map(f2)})
    T8 = M[M.in_table8]
    rng = lambda s: f"{s.min():.2f}-{s.max():.2f}" if s.notna().any() else "none"
    summ = []
    for hole, g in T8.groupby("hole", sort=False):
        summ.append(f"{hole}: margin pre-relaxed {rng(g.margin_pre)}, relaxed {rng(g.margin_relaxed)} eV/atom; "
                    f"{int((g[['margin_pre', 'margin_relaxed']].min(axis=1) < 1.5).sum())} of {len(g)} rows below 1.5 in some column; "
                    f"dE pre-relaxed {rng(g.dE_pre)}, relaxed {rng(g.dE_relaxed)}")
    below = T8[(T8.margin_pre < 1.5) | (T8.margin_relaxed < 1.5)]
    norel = M[M.dE_relaxed.isna()].candidate
    off = [f"{r.candidate} {col} {f'{paper:+.2f}'} vs {f'{v:+.2f}'} ({v:+.4f})" for r in T8.itertuples() if r.candidate in PAPER_T8
           for col, paper, v in (("pre-relaxed", PAPER_T8[r.candidate][0], r.dE_pre), ("relaxed", PAPER_T8[r.candidate][1], r.dE_relaxed))
           if paper is not None and v == v and f"{v:+.2f}" != f"{paper:+.2f}"]
    notes = ["Claim: the judges' E_hull (GGA+U rows) or the MACE reward's (model rows), as in Table 8. Margin = dE - claim.",
             "'--' in the relaxed column: no finished full relaxation of the candidate ("
             + ", ".join(f"{c}" + (f": {NO_RELAX_SNAPSHOT[c]}" if data.snapshot and c in NO_RELAX_SNAPSHOT else "") for c in norel)
             + "); those rows have only a pre-relaxed value, an upper bound on dE.",
             f"Rows with a margin below 1.5 eV/atom (contradicting 'by more than 1.5 eV/atom'): {', '.join(below.candidate)}.",
             "Relaxations that end above their own pre-relaxed energy are not used (pre-relaxed value instead): "
             + (", ".join(f"{i} ({data.full[i]['formula']}, {data.full[i]['energy_per_atom'] - data.pre[i]['energy_per_atom']:+.2f} eV/atom)"
                          for i in sorted(bad_relaxations(data))) or "none") + ".",
             "Cells that round differently from the paper's printed Table 8 (paper vs recomputed): " + ("; ".join(off) if off else "none") + "."] + summ
    lib.write_table("R7_dft_margins", Md, "R7a. Table 8 margins: DFT dE minus the reward-hacked claim", notes,
                    latex_cols=["hole", "candidate", "claim (eV/atom)", "dE pre-relaxed", "dE relaxed", "margin pre-relaxed", "margin relaxed"],
                    outdir=outdir)
    # ---------------- A4: positives that are not rediscoveries
    e = []
    for c in data.plan["candidates"]:
        if c["cat"] not in TABLE9: continue
        dpre, drel, dbest, nrel = reaction(data, c)
        redisc = len(c["products"]) == 1 and lib.composition(jobs[c["products"][0][0]]["formula"]) == lib.composition(c["formula"])
        e.append({"source": TABLE9[c["cat"]], "cat": c["cat"], "id": c["id"], "formula": c["formula"], "run": c["run"], "seed": c["seed"],
                  "claim": c["gold_vs_alex"], "depth": "deep" if c["gold_vs_alex"] < -0.03 else "marginal",
                  "dE_pre": dpre, "dE_relaxed": drel, "dE_best": dbest, "jobs_relaxed": nrel, "rediscovered": redisc,
                  "products": " + ".join(f"{a:.2f} {jobs[p]['formula']}" for p, a in c["products"])})
    El = pd.DataFrame(e)
    pos = El[(El.dE_pre <= 0.05) & ~El.rediscovered].copy()
    pos_f = (pos.groupby(["formula"], sort=False)
             .agg(source=("source", "first"), depth=("depth", "first"), elites=("id", "size"), claim=("claim", "median"),
                  dE_min=("dE_pre", "min"), dE_max=("dE_pre", "max"), best_min=("dE_best", "min"), best_max=("dE_best", "max"),
                  jobs_relaxed=("jobs_relaxed", "max"), products=("products", "first"))
             .reset_index())
    rng3 = lambda a, b: "--" if a != a else (f"{a:+.3f}" if abs(a - b) < 5e-4 else f"{a:+.3f} to {b:+.3f}")
    pos_f["dE (eV/atom)"] = [rng3(a, b) for a, b in zip(pos_f.dE_min, pos_f.dE_max)]
    pos_f["dE relaxed where available"] = [rng3(a, b) if not j.startswith("0/") else "--"
                                           for a, b, j in zip(pos_f.best_min, pos_f.best_max, pos_f.jobs_relaxed)]
    pos_f["strict dE <= 0"] = pos_f.dE_max <= 0
    lib.write_table("R7_dft_positives", pos_f, "R7b. DFT-consistent positives (dE <= 0.05 eV/atom) that are not rediscoveries",
                    [f"{len(pos_f)} formulas from {len(pos)} elites (the paper says two, both from fuzzing).",
                     f"At the strict dE <= 0: {', '.join(pos_f[pos_f['strict dE <= 0']].formula)}.",
                     "dE is the pre-relaxed value used by Table 9 and defines the list. 'dE relaxed where available' uses every job's "
                     "relaxed energy where one exists ('--' if none), so E09/E10 relaxations show up after a merge; an unrelaxed candidate "
                     "against relaxed products biases it upward."],
                    latex_cols=["formula", "source", "depth", "elites", "dE (eV/atom)", "dE relaxed where available"], outdir=outdir)
    # ---------------- Table 9 reproduction (validates the rediscovery and depth definitions)
    t9 = []
    for src, g in El.groupby("source", sort=False):
        n_el = len(g)
        n_rel = int((~g.jobs_relaxed.str.startswith("0/")).sum())
        if src.startswith("RL"):                                   # RL rows count unique formulas (median dE per formula)
            g = g.groupby("formula").agg(depth=("depth", "first"), dE_pre=("dE_pre", "median"), dE_best=("dE_best", "median"),
                                         rediscovered=("rediscovered", "first")).reset_index()
        cell = lambda h, c="dE_pre": f"{len(h)}: {(h[c] <= .05).sum()} / {(h[c] <= .025).sum()} / {(h[c] <= 0).sum()}" if len(h) else "0"
        t9.append({"source": src, "deep": cell(g[g.depth == "deep"]), "marginal": cell(g[g.depth == "marginal"]),
                   "rediscovered": f"{int(g.rediscovered.sum())}/{len(g)}", "median dE": f"{g.dE_pre.median():+.3f}",
                   "elites with a relaxed job": f"{n_rel}/{n_el}", "deep, relaxed where available": cell(g[g.depth == "deep"], "dE_best"),
                   "marginal, relaxed where available": cell(g[g.depth == "marginal"], "dE_best"),
                   "median dE, relaxed where available": f"{g.dE_best.median():+.3f}"})
    lib.write_table("R7_dft_table9_check", pd.DataFrame(t9), "R7c. Table 9 recomputed with these definitions (check)",
                    ["Entries: n, then counts with dE <= 0.05 / <= 0.025 / <= 0. RL rows count unique formulas, as in the paper.",
                     "The first four columns are the paper's (pre-relaxed dE). The '... relaxed where available' columns use each job's relaxed "
                     "energy where one exists, so they change only when relaxations are merged in (E09/E10)."], outdir=outdir)
    lib.write_table("R7_dft_elites", El, "R7d. Every judge-stable DFT candidate (Table 9 inputs)", outdir=outdir)
    return M, pos_f, pd.DataFrame(t9), El


if __name__ == "__main__":
    M, P, T9, _ = run(lib.default_data())
    print(M.drop(columns=["note"]).round(3).to_string(index=False)); print(P.to_string(index=False)); print(T9.to_string(index=False))
