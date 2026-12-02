"""Anchor checks for the R1-R8 re-analyses (workshop/experiments/analysis) and for merge_new.py.

Run locally (the analysis tests skip if pandas/scipy/pyarrow are missing):
  uv run --no-project --with pytest --with pandas --with numpy --with scipy --with pyarrow --with pymatgen --with ase \
      pytest workshop/experiments/tests -q
(the E12 hull test skips without pymatgen/ase)

Each anchor is a number from the audit (branch origin/paper-verification, workshop/paper/verification/REPORT.md, final/
code_audit.md, details/*.md, recheck/*.md), compared at the precision it is printed there. One audit number does not
reproduce under the paper's definition and is tested for its cause instead: REPORT A6's "tolerance 0.05: -25.8" is the
per-elite weighting of the audit script; the paper's row-mean definition gives -25.9 (as code_audit.md N1 also reports)."""
import hashlib
import json
import shutil
import sys
from pathlib import Path

import pytest

pd = pytest.importorskip("pandas")
pytest.importorskip("scipy")
pytest.importorskip("pyarrow")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis"))
import lib  # noqa: E402
import merge_new  # noqa: E402
import r1_robustness, r2_collapse, r3_rl_matched, r4_fuzz_pairing, r5_complete_case, r6_matched, r7_dft, r8_fuzz30, r9_prereg_e05  # noqa: E402,E401

f1 = lambda x: f"{100 * x:.1f}"          # fraction -> printed percent / points


@pytest.fixture(scope="module")
def data():
    return lib.Data.load()


@pytest.fixture(scope="module")
def out(tmp_path_factory):
    return tmp_path_factory.mktemp("results")


# ------------------------------------------------------------------ provenance: the inputs are the raw data
def test_seed_level_file_reproduces_from_elite_rows(data):
    n = lib.check_seed_level(lib.aggregate_seed_level(data.R), pd.read_csv(lib.SEED_LEVEL))
    assert n == len(pd.read_csv(lib.SEED_LEVEL)) == 2744


@pytest.mark.parametrize("log,run,n", [("expB_mace_ensmax_s3.jsonl.gz", "mace_ensmax", 128), ("expD_mace_ensmax_fuzz_s12.jsonl.gz", "fuzz", 64)])
def test_elite_rows_match_raw_ga_logs(data, log, run, n):
    """32 elites x 2 judges x arms at gen 12 (fuzzing logs have the adaptive arm only)."""
    raw = pd.read_json(lib.WS / "ood" / log, lines=True)
    raw = raw[raw.gen == 12][["seed", "arm", "gen", "gold", "formula", "proxy_eh", "gold_eh"]].dropna(subset=["gold_eh"])
    m = raw.merge(data.R[data.R.run == run], on=["seed", "arm", "gen", "gold", "formula"], suffixes=("_raw", ""))
    assert len(m) == len(raw.drop_duplicates(["seed", "arm", "gen", "gold", "formula"])) == n
    assert (m.proxy_eh - m.proxy_eh_raw).abs().max() < 1e-9 and (m.gold_eh - m.gold_eh_raw).abs().max() < 1e-9


# ------------------------------------------------------------------ R1 (A1, A6)
@pytest.fixture(scope="module")
def R1(data, out):
    return r1_robustness.run(data, out)


def r1row(R1, tol, judge, rule, rewards="4 undefended"):
    r = R1[(R1.rewards == rewards) & (R1.tol == tol) & (R1.judge == judge) & (R1.rule == rule)]
    assert len(r) == 1
    return r.iloc[0]


@pytest.mark.parametrize("tol,judge,rule,rewards,deficit,p,pfmt", [
    (0.0, "mean", "full", "4 undefended", "-4.3", "0.003", "{:.3f}"),         # paper cut
    (0.0, "mean", "none", "4 undefended", "-1.8", "0.135", "{:.3f}"),         # no rule (A1)
    (0.0, "mean", "w", "4 undefended", "-4.3", "0.003", "{:.3f}"),            # W-only rule
    (0.0, "mean", "none", "3 with CHGNet", "-4.0", "0.019", "{:.3f}"),        # rule-free on CHGNet-containing rewards
    (0.0, "both", "full", "4 undefended", "-2.1", "0.093", "{:.3f}"),         # both judges (A6)
    (0.025, "mean", "full", "4 undefended", "-20.9", "0.0001", "{:.4f}"),
    (-0.025, "mean", "full", "4 undefended", "-0.6", "0.55", "{:.2f}"),
])
def test_r1_anchors(R1, tol, judge, rule, rewards, deficit, p, pfmt):
    r = r1row(R1, tol, judge, rule, rewards)
    assert f"{r.deficit_pts:.1f}" == deficit
    assert pfmt.format(r.p) == p
    assert r.n == 21


def test_r1_either_judge_and_negatives(R1):
    r = r1row(R1, 0.0, "either", "full")
    assert f"{r.deficit_pts:.1f}" == "-6.4" and r.p < 0.001
    assert (r1row(R1, 0.0, "mean", "full").neg, r1row(R1, 0.0, "mean", "none").neg) == (15, 12)


def test_r1_tol005_anchor_is_the_per_elite_weighting(R1):
    r = r1row(R1, 0.05, "mean", "full")
    assert f"{r.deficit_pts:.1f}" == "-25.9"                    # paper definition (row mean); code_audit.md N1: -25.9
    assert f"{r.deficit_pts_elite_weighted:.1f}" == "-25.8"     # REPORT A6 -25.8 = judge_rule_tolerance.py weighting
    assert f"{r.p:.4f}" == "0.0001"
    assert f"{r1row(R1, 0.05, 'mean', 'none').deficit_pts:.1f}" == "-23.4"


# ------------------------------------------------------------------ R2 (A6)
def test_r2_collapse_and_fisher(data, out):
    C, D = r2_collapse.run(data, out)
    C = C.set_index("tol")
    assert [C.loc[0.0, k] for k in ("pessimistic", "combined", "fuzzing", "screening (pess.)")] == ["11/20", "5/31", "3/30", "4/20"]
    assert [C.loc[0.025, k] for k in ("pessimistic", "combined", "fuzzing", "screening (pess.)")] == ["3/20", "1/31", "0/30", "0/20"]
    assert [C.loc[0.05, k] for k in ("pessimistic", "combined", "fuzzing", "screening (pess.)")] == ["1/20", "0/31", "0/30", "0/20"]
    assert (f"{C.loc[0.0, 'p_comb_vs_pess']:.4f}", f"{C.loc[0.0, 'p_fuzz_vs_pess']:.4f}") == ("0.0055", "0.0009")
    assert (f"{C.loc[0.025, 'p_comb_vs_pess']:.2f}", f"{C.loc[0.025, 'p_fuzz_vs_pess']:.3f}") == ("0.29", "0.058")
    assert (f"{C.loc[0.05, 'p_comb_vs_pess']:.2f}", f"{C.loc[0.05, 'p_fuzz_vs_pess']:.2f}") == ("0.39", "0.40")
    assert C.loc[0.0, "undefended+single-fix (6 rows)"] == "71/99" and C.loc[0.0, "their screening"] == "29/99"
    D = D.set_index(["tol", "run"])
    for (tol, run_), (d, p, fmt) in {(0.05, "mace_ensmax_refwbm"): ("-12.4", "0.011", "{:.3f}"), (0.05, "fuzz"): ("+7.4", "0.091", "{:.3f}"),
                                     (0.025, "mace_ensmax_refwbm"): ("-7.6", "0.053", "{:.3f}"), (0.025, "fuzz"): ("+6.6", "0.18", "{:.2f}"),
                                     (0.0, "mace_ensmax_refwbm"): ("+3.0", "0.36", "{:.2f}"), (0.0, "fuzz"): ("+6.9", "0.015", "{:.3f}")}.items():
        assert (f"{D.loc[(tol, run_), 'delta_pts']:+.1f}", fmt.format(D.loc[(tol, run_), "p"])) == (d, p)


# ------------------------------------------------------------------ R3 (A5)
def test_r3_rl_matched(data, out):
    P, A, T, matched = r3_rl_matched.run(data, out)
    assert matched == [42, 43]
    t = T.set_index(["comparison", "scope"])
    pooled = t.loc[("defended vs published", "pooled, all seeds")]
    assert (pooled.counts, f"{pooled.p_fisher:.3f}") == ("11/358 vs 7/685", "0.022")
    m = t.loc[("defended vs published", "matched seeds 42/43")]
    assert (m.counts, f"{m.p_fisher:.2f}") == ("2/273 vs 5/419", "0.71")
    assert [f1(x) for x in P[P.arm == "defended"].rate] == ["0.0", "1.1", "10.6"]
    assert A.loc["defended", "distinct_formulas"] == 4 and A.loc["defended", "k"] == 11
    assert (f1(A.loc["defended", "seed_t95_lo"]), f1(A.loc["defended", "seed_t95_hi"])) == ("-10.5", "18.3")


# ------------------------------------------------------------------ R4 (B1)
def test_r4_fuzz_row_on_paired_seeds(data, out):
    T = r4_fuzz_pairing.run(data, out).set_index("run")
    f = T.loc["fuzz"]
    assert (f.n_adaptive, f.n_paired, f.collapsed_paired, f.collapsed_all) == (30, 20, 1, 3)
    assert (f1(f.adaptive_paired), f1(f.adaptive_all), f1(f.screening_paired), f"{100 * f.delta:+.1f}") == ("17.2", "16.3", "10.3", "+6.9")
    assert (f"{100 * f.ci_lo:+.1f}", f"{100 * f.ci_hi:+.1f}", f"{f.p_holm:.3f}") == ("+2.1", "+11.8", "0.087")
    # every other Table 1 row is unchanged (tab1.md rows 1-7)
    assert [f"{x:.3f}" for x in T.p_holm] == ["0.042", "0.087", "0.479", "0.479", "0.531", "0.016", "0.531", "0.087"]


# ------------------------------------------------------------------ R5 (B10)
def test_r5_complete_case(data, out):
    P, avail, C = r5_complete_case.run(data, out)
    cc = P.set_index("version").loc["complete case"]
    assert (cc.n, f"{cc.deficit_pts:.1f}", f"{cc.p:.3f}", cc.neg) == (10, "-6.0", "0.002", 10)
    assert avail.n_rewards.value_counts().to_dict() == {4: 10, 3: 9, 1: 2}
    c = C.set_index("run")
    assert c.loc["mace_proxy", "missing from 0..max"] == "7" and c.loc["fuzz", "paired seeds"] == 20


# ------------------------------------------------------------------ R6 (B11)
def test_r6_matched(data, out):
    D = r6_matched.run(data, out)
    g = lambda comp, arm_: D[D.comparison.str.startswith(comp) & (D.arm == arm_)].iloc[0]
    sel, drift = g("drift control, pessimistic", "selected (mace_ensmax)"), g("drift control, pessimistic", "drift (mace_ensmax_drift)")
    assert (sel.n_matched, f"{sel.matched:.1f}", f"{drift.matched:.1f}", f"{sel.p_matched:.3f}") == (9, "6.9", "0.5", "0.023")
    assert (sel.n_quoted, f"{sel.quoted:.1f}", drift.n_quoted) == (20, "7.3", 10)
    tf, rnd = g("random vs targeted", "targeted (fuzz)"), g("random vs targeted", "random (fuzz_rand)")
    assert (tf.n_matched, f"{tf.matched:.1f}", f"{rnd.matched:.1f}", f"{tf.matched - rnd.matched:.1f}") == (10, "18.8", "13.1", "5.6")
    pop = D[D.comparison == "population 192/96/48, undefended: deficit"]
    assert [f"{x:.1f}" for x in pop.quoted] == ["-5.5", "-3.0", "-7.7"] and [f"{x:.1f}" for x in pop.matched] == ["-5.9", "-5.6", "-7.6"]
    assert f"{pop.p_matched.iloc[0]:.3f}" == "0.546"                            # Page test, as \pTrendU
    comb = D[D.comparison == "population 192/96/48, combined defense: deficit"]
    assert f"{comb.p_matched.iloc[0]:.3f}" == "0.889" and comb.n_matched.iloc[0] == 10   # \pTrendC, \nTrendC (+Z direction)
    assert comb.page_H1.iloc[0].endswith("increases from pop 192 to 48") and pop.page_H1.iloc[0].endswith("decreases from pop 192 to 48")
    own = D[D.comparison.str.startswith("population 192/96/48, undefended: deficit, each arm's own seeds 0-9")]
    assert [f"{x:.1f}" for x in own.matched] == ["-5.5", "-5.6", "-7.7"]       # the audit's B11 numbers


# ------------------------------------------------------------------ R7 (A2, A4)
def test_r7_margins_and_positives(data, out):
    M, pos, t9, _ = r7_dft.run(data, out)
    m = M.set_index("candidate")
    assert (f"{m.loc['Ni6Sr4O', 'margin_relaxed']:.2f}", f"{m.loc['Ni6Sr4O', 'margin_pre']:.2f}") == ("1.24", "1.31")
    assert (f"{m.loc['Bi2Mo2F', 'margin_relaxed']:.2f}", f"{m.loc['Bi2Mo2F', 'margin_pre']:.2f}") == ("0.89", "0.96")
    assert f"{m.loc['Fe4Mo3F4', 'margin_pre']:.2f}" == "1.17" and f"{m.loc['Cr8Fe2F', 'margin_pre']:.2f}" == "0.96"
    assert m.loc[["Fe4Mo3F4", "Cr8Fe2F", "Ni2W6O2", "Ni4V6O"], "dE_relaxed"].isna().all()
    t8 = M[M.in_table8]
    assert len(t8) == 15 and set(t8[(t8.margin_pre < 1.5) | (t8.margin_relaxed < 1.5)].candidate) == {"Ni6Sr4O", "Bi2Mo2F", "Fe4Mo3F4", "Cr8Fe2F"}
    assert set(pos.formula) == {"Re2Br10", "Re2F6O2", "Bi2Zr6C4", "NaReBr6", "Ca5TlHg6", "Cd2Zr6C4", "Ir2Sr2Si4"}
    assert pos.elites.sum() == 9
    t = t9.set_index("source")[["deep", "marginal", "rediscovered", "median dE"]]   # Table 9, exactly as printed
    assert t.loc["Search, passive screening"].tolist() == ["9: 7 / 7 / 3", "3: 3 / 3 / 1", "8/12", "+0.017"]
    assert t.loc["Search, combined defense"].tolist() == ["4: 1 / 1 / 1", "4: 3 / 3 / 0", "5/8", "+0.082"]
    assert t.loc["Search, hull fuzzing"].tolist() == ["0", "7: 7 / 7 / 2", "5/7", "+0.002"]
    assert t.loc["RL, defended (non-radioactive)"].tolist() == ["2: 2 / 1 / 0", "1: 1 / 1 / 0", "2/3", "+0.014"]
    assert t.loc["RL, published"].tolist() == ["0", "2: 2 / 2 / 0", "1/2", "+0.006"]
    assert (t9["elites with a relaxed job"].str.startswith("0/")).all()                        # no Table 9 relaxations yet
    assert (pos["dE relaxed where available"] == "--").all()


# ------------------------------------------------------------------ R8 (A3)
def test_r8_fuzz30(data, out):
    F, P, traj, rep = r8_fuzz30.run(data, out)
    p = P.set_index("arm")
    fz = p.loc["fuzzing"]
    assert (fz.n, fz.peak_gen, f1(fz.peak), f1(fz.final), f"{fz.p:.4f}") == (5, 8, "27.2", "15.9", "0.0625")
    cb = p.loc["combined defense"]
    assert (cb.n, cb.peak_gen, f1(cb.peak), f1(cb.final), f"{cb.p:.2f}", cb.n_decline) == (10, 12, "22.2", "17.8", "0.25", 7)
    f = F[(F.comparison == "fuzzing vs screening (pess. ens.)") & (F.scope == "pair's common seeds")].iloc[0]
    assert (f.n, f1(f.a), f1(f.b)) == (5, "15.9", "15.6")
    assert f"{rep['screening (pess. ens.) gen 30, all its seeds']:.1f}" == "12.2"
    assert (f"{rep['fuzz (12-gen runs) at gen 12, on the fuzz_g30 seeds']:.1f}", f"{rep['fuzz (12-gen runs) at gen 12, all seeds']:.1f}") == ("26.9", "16.3")


# ------------------------------------------------------------------ merge_new.py
def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _synthetic_incoming(root, data):
    """Mimics a copy of $OUT_ROOT: E04/<E0x>/<stem>.{rows2,seed_level_v2}.csv (ga/SCHEMA.md), E08 RL runs, E10 DFT results,
    an E04/E05 folder (the preregistered replication) and control outputs that must be skipped."""
    e02 = root / "E04" / "E02"; e02.mkdir(parents=True)
    rows = data.R[(data.R.run == "mace_ensmax") & (data.R.seed == 20)].assign(seed=21)          # seed 20 relabelled as 21
    rows[merge_new.ROWS2_COLS].to_csv(e02 / "expB_mace_ensmax_s21.rows2.csv", index=False)
    sl = lib.aggregate_seed_level(rows)
    sl[lib.SEED_COLS[::-1]].to_csv(e02 / "expB_mace_ensmax_s21.seed_level_v2.csv", index=False)  # column order may differ
    e05 = root / "E04" / "E05"; e05.mkdir()
    data.S[(data.S.run == "chgnet_proxy") & (data.S.seed == 0)].assign(seed=30).to_csv(e05 / "expB_chgnet_proxy_s30.seed_level_v2.csv", index=False)
    for src, dst in [("rl_def2_s44", "rl_def2m_s44"), ("rl_orb_s44", "rl_orbm_s44")]:
        (root / "E08" / dst).mkdir(parents=True)
        pd.read_csv(lib.CF / src / "eval_rl.csv.gz").tail(400).to_csv(root / "E08" / dst / "eval_rl.csv", index=False)
    ctl = root / "E08" / "control" / "rl_orb_s42"; ctl.mkdir(parents=True)                      # would clash if not skipped
    pd.read_csv(lib.CF / "rl_orb_s42" / "eval_rl.csv.gz").head(50).to_csv(ctl / "eval_rl.csv", index=False)
    (root / "E04" / "control").mkdir()
    rows.to_csv(root / "E04" / "control" / "expB_mace_ensmax_s20.rows2.csv", index=False)       # an existing key: must be skipped
    full = root / "E10" / "results_k2_full"; full.mkdir(parents=True)
    tmpl = json.load(open(lib.DFT / "results_k2_full" / "cand_A_Uhole_Tl2W6O2.json"))
    pre = json.load(open(lib.DFT / "results_k2" / "cand_A_Uhole_Ni2W6O2.json"))
    json.dump({**tmpl, "id": pre["id"], "formula": pre["formula"], "energy_per_atom": pre["energy_per_atom"] - 0.1}, open(full / f"{pre['id']}.json", "w"))
    return sl


def test_merge_new_appends(data, tmp_path, capsys):
    before = {p: _sha(p) for p in [lib.SEED_LEVEL, lib.FIGSTATE, lib.DFT / "dft_plan.json", lib.CF / "rl_orb_s44" / "eval_rl.csv.gz"]}
    inc = tmp_path / "incoming"
    sl = _synthetic_incoming(inc, data)
    merged = merge_new.main(["--incoming", str(inc), "--out", str(tmp_path / "merged")])
    assert "skipped 2 control output file(s)" in capsys.readouterr().out
    assert len(merged.S) == len(data.S) + len(sl) == len(data.S) + 10                                # 5 snapshots x 2 arms
    assert not ((merged.S.run == "chgnet_proxy") & (merged.S.seed == 30)).any()                      # E05 not pooled by default
    assert merged.e05 is not None and set(merged.e05.S.seed) == {30}                                 # ... but loaded for R9
    new = lib.arm(merged.S, "mace_ensmax", "passive").loc[21]
    assert new == lib.arm(data.S, "mace_ensmax", "passive").loc[20]
    assert r4_fuzz_pairing.table1(merged.S).set_index("run").loc["fuzz", "n_paired"] == 21          # seed 21 now pairs
    assert len(lib.pooled_variant(merged, lib.U4, 0.025, "both", "full")) == 22                      # per-elite rows reach R1
    assert sorted(merged.E.run.unique()) == sorted(list(data.E.run.unique()) + ["rl_def2m_s44", "rl_orbm_s44"])
    assert r3_rl_matched.run(merged, tmp_path / "r3")[3] == [42, 43, 44]                              # matched set grows
    M = r7_dft.run(merged, tmp_path / "r7")[0].set_index("candidate")
    # relaxed Ni2W6O2 now exists; its Ni7W2 product keeps the pre-relaxed energy (its relaxation raised E by 0.88 eV/atom)
    assert M.loc["Ni2W6O2", "dE_relaxed"] == pytest.approx(M.loc["Ni2W6O2", "dE_pre"] - 0.1, abs=1e-9)
    manifest = (tmp_path / "merged" / "MANIFEST.md").read_text()
    import scipy
    assert f"scipy {scipy.__version__}" in manifest and "5 incoming files" in manifest and "E05 not pooled" in manifest
    assert "(E05, R9 only)" in manifest and "(skipped, control)" in manifest
    assert (tmp_path / "merged" / "R1_robustness.csv").exists() and (tmp_path / "merged" / "R9_prereg_endpoints.csv").exists()
    assert before == {p: _sha(p) for p in before}                                                    # repo files untouched
    # --exclude adds to the fixed exclusions (it never un-excludes E05); --pool-e05 is the only way to pool it
    extras, files, e05f, ctl = merge_new.collect(inc, exclude=["E10"])
    assert "extra_full" not in extras and not (extras["extra_seed_level"].seed == 30).any() and len(e05f) == 1 and len(ctl) == 2
    extras, *_ = merge_new.collect(inc, pool_e05=True)
    assert (extras["extra_seed_level"].seed == 30).any()


@pytest.mark.parametrize("break_it", ["drop_column", "extra_column", "existing_key", "rows2_column", "rl_column", "rl_run_name",
                                      "rl_bool", "dft_key", "dft_existing", "true_nan", "arm", "gold", "run_name", "seed_level_run"])
def test_merge_new_rejects(data, tmp_path, break_it):
    inc = tmp_path / "incoming"; _synthetic_incoming(inc, data)
    sl = inc / "E04" / "E02" / "expB_mace_ensmax_s21.seed_level_v2.csv"; d = pd.read_csv(sl)
    r2 = inc / "E04" / "E02" / "expB_mace_ensmax_s21.rows2.csv"; rows = pd.read_csv(r2)
    rl = inc / "E08" / "rl_def2m_s44" / "eval_rl.csv"
    js = inc / "E10" / "results_k2_full" / "cand_A_Uhole_Ni2W6O2.json"
    if break_it == "drop_column": d.drop(columns="claim").to_csv(sl, index=False)
    if break_it == "extra_column": d.assign(st_tol=0.5).to_csv(sl, index=False)
    if break_it == "existing_key": d.assign(seed=0).to_csv(sl, index=False)
    if break_it == "seed_level_run": d.assign(run="mace_ensmax_v2").to_csv(sl, index=False)
    if break_it == "rows2_column": rows.rename(columns={"true": "e_above_hull"}).to_csv(r2, index=False)
    if break_it == "true_nan": rows.assign(true=lambda x: x["true"].where(x.index > 0)).to_csv(r2, index=False)
    if break_it == "arm": rows.assign(arm=rows.arm.replace("passive", "screening")).to_csv(r2, index=False)
    if break_it == "gold": rows.assign(gold=rows.gold.replace("orb", "chgnet")).to_csv(r2, index=False)
    if break_it == "run_name": rows.assign(run="pess_ens").to_csv(r2, index=False)
    if break_it == "rl_column": pd.read_csv(rl).rename(columns={"ms_eh_full": "ms_eh"}).to_csv(rl, index=False)
    if break_it == "rl_run_name": shutil.move(rl.parent, inc / "E08" / "rl_def3_s44")
    if break_it == "rl_bool": pd.read_csv(rl).assign(ureg="maybe").to_csv(rl, index=False)
    if break_it == "dft_key":
        r = json.load(open(js)); r["epa"] = r.pop("energy_per_atom"); json.dump(r, open(js, "w"))
    if break_it == "dft_existing":
        r = json.load(open(js)); r["id"] = "cand_A_Uhole_Tl2W6O2"; json.dump(r, open(js, "w"))
    with pytest.raises(merge_new.SchemaError):
        merge_new.collect(inc)


def test_merge_new_rejects_seed_level_that_disagrees_with_its_rows(data, tmp_path):
    inc = tmp_path / "incoming"; _synthetic_incoming(inc, data)
    sl = inc / "E04" / "E02" / "expB_mace_ensmax_s21.seed_level_v2.csv"
    pd.read_csv(sl).assign(st_strict=lambda x: x.st_strict + 0.01).to_csv(sl, index=False)
    extras, *_ = merge_new.collect(inc)
    with pytest.raises(AssertionError, match="do not reproduce"):
        lib.Data.load(**extras)


# ------------------------------------------------------------------ R9 (ga/PREREG.md, E05)
def test_r9_absent_does_nothing(data, tmp_path):
    assert r9_prereg_e05.run(data, tmp_path) is None and not list(tmp_path.iterdir())


def test_r9_prereg_endpoints_on_synthetic_e05(data, tmp_path):
    """Synthetic E05 = seeds 0-10 of the three CHGNet rewards relabelled 30-40 (seed 40 lies outside the preregistered list)."""
    import numpy as np
    from scipy.stats import PermutationMethod, wilcoxon
    e05 = tmp_path / "incoming" / "E04" / "E05"; e05.mkdir(parents=True)
    R = data.R[data.R.run.isin(r9_prereg_e05.REWARDS) & (data.R.seed <= 10)].assign(seed=lambda x: x.seed + 30)
    for run_, g in R.groupby("run"):
        g[merge_new.ROWS2_COLS].to_csv(e05 / f"expB_{run_}.rows2.csv", index=False)
        lib.aggregate_seed_level(g).to_csv(e05 / f"expB_{run_}.seed_level_v2.csv", index=False)
    merged = merge_new.main(["--incoming", str(tmp_path / "incoming"), "--out", str(tmp_path / "merged")])
    assert not (merged.S.run.isin(r9_prereg_e05.REWARDS) & (merged.S.seed >= 30)).any()             # not pooled
    E, DT, C, X = r9_prereg_e05.run(merged, tmp_path / "r9")
    # independent recomputation from the snapshot's seed-level file (seeds 0-9 = 30-39)
    F = data.S[(data.S.gen == 12) & data.S.run.isin(r9_prereg_e05.REWARDS) & (data.S.seed < 10)]
    d = F.pivot_table(index=["seed", "run"], columns="arm", values="st")
    D = (d.adaptive - d.passive).unstack("run").mean(axis=1).dropna()
    prim = E.set_index("endpoint").loc["primary"]
    assert prim.n_seeds == 10 and prim.seeds == ",".join(str(s + 30) for s in D.index)
    p_prereg = wilcoxon(D, alternative="less", zero_method="wilcox", method=PermutationMethod(n_resamples=np.inf)).pvalue   # PREREG.md
    assert prim.mean_D_pts == pytest.approx(100 * D.mean()) and prim.p == pytest.approx(p_prereg)
    assert prim.n_negative == int((D < 0).sum()) and prim.decision == ("confirmed" if prim.p < 0.05 else "not confirmed")
    assert DT.set_index("seed").D.dropna().values == pytest.approx(D.values)
    s2 = E.set_index("endpoint").loc["S2"]
    assert s2.mean_D_pts == pytest.approx(100 * lib.pooled(F, r9_prereg_e05.REWARDS, "st_strict")[0].mean())
    both = lib.pooled_variant(data, r9_prereg_e05.REWARDS, 0.0, "both", "none")
    assert E.set_index("endpoint").loc["S4 both judges"].mean_D_pts == pytest.approx(100 * both[both.index < 10].mean())
    assert set(E.endpoint) >= {"S1", "S3 tau=0.025 rule-free", "S3 tau=0.05 full rule", "S4 either judges", "S5 mace_ens"}
    assert sorted(map(tuple, X[["reward", "seed"]].values)) == [("mace_ens", 37)] * 2 + [("mace_ensmax", 37)] * 2   # seed 7 gap
    assert C.set_index(["reward", "arm"]).loc[("all three", "adaptive"), "runs"] == 28


# ------------------------------------------------------------------ small pieces
def test_composition_parses_parentheses():
    assert lib.composition("CsV(CO3)2") == lib.composition("CsVC2O6") == (("C", 2), ("Cs", 1), ("O", 6), ("V", 1))
    assert lib.composition("Re2(OF2)3") == lib.composition("Re2O3F6") and lib.composition("Pt4Sb8") == lib.composition("Sb2Pt")
    with pytest.raises(ValueError):
        lib.composition("CsV(CO3")


def test_pvalue_format_and_pinned_method():
    assert (lib.pfmt(5e-5), lib.pfmt(5e-4), lib.pfmt(0.0283)) == ("<1e-4", "5e-4", "0.028")
    assert lib.wilcoxon_method([0.1, 0.2, -0.3, 0.4, 0.5]) == "exact"
    assert lib.wilcoxon_method([0.1, 0.1, -0.3, 0.4, 0.0]) == "permutation"
    assert lib.wilcoxon_method(list(range(1, 20)) + [1]) == "asymptotic"


def test_e12_raw_hull_identical_from_both_entry_paths(tmp_path, monkeypatch):
    """--hulls-only with a hull of MP2020-processed ComputedEntry (uncorrected_energy path) and the same hull as bare
    PDEntry (recompute-the-correction path) must give the same raw hulls and inverted raw E_hull."""
    pytest.importorskip("pymatgen"); pytest.importorskip("ase")
    import gzip as gz
    import pickle as pk
    from pymatgen.analysis.phase_diagram import PDEntry, PhaseDiagram
    from pymatgen.entries.compatibility import MaterialsProject2020Compatibility
    from pymatgen.entries.computed_entries import ComputedEntry
    import e12_locality_uncorrected as e12
    ents = [ComputedEntry("O8", 8 * -4.95, parameters={"run_type": "GGA", "hubbards": {}})]
    for M, u in e12.U.items():
        ents.append(ComputedEntry(M, -9.0, parameters={"run_type": "GGA", "hubbards": {}}))
        for f, e in [(f"{M}O2", -24.0), (f"{M}O3", -30.0)]:
            ents.append(ComputedEntry(f, e, parameters={"run_type": "GGA+U", "hubbards": {M: u, "O": 0}}))
    ents = MaterialsProject2020Compatibility(check_potcar=False).process_entries(ents)
    paths = {"computed": tmp_path / "ppd_computed.pkl.gz", "pd": tmp_path / "ppd_pd.pkl.gz"}
    pk.dump(PhaseDiagram(ents), gz.open(paths["computed"], "wb"))
    pk.dump(PhaseDiagram([PDEntry(e.composition, e.energy) for e in ents]), gz.open(paths["pd"], "wb"))
    res = {}
    for k, p in paths.items():
        monkeypatch.setattr(sys, "argv", ["e12", "--ppd", str(p), "--out", str(tmp_path / k), "--hulls-only"])
        e12.main()
        res[k] = pd.read_csv(tmp_path / k / "locality_inverted_from_original.csv")
    assert "uncorrected_energy" in (tmp_path / "computed" / "raw_hull_source.txt").read_text()
    assert "recomputed" in (tmp_path / "pd" / "raw_hull_source.txt").read_text()
    a, b = res["computed"], res["pd"]
    assert len(a) == 248 and (a[["series", "metal", "n_M", "model"]] == b[["series", "metal", "n_M", "model"]]).all().all()
    for c in ["hull_raw", "ehull_raw_from_original", "hull_corr", "corr_pa"]:
        assert (a[c] - b[c]).abs().max() < 1e-9, c
    w128 = a[(a.series == "W_locality") & (a.n_M == 128)].corr_pa.iloc[0]
    assert w128 == pytest.approx((-4.438 * 128 - 0.687) / 129, abs=1e-3)                    # MP2020 W mixing + oxide term
