# Analysis side of the paper revision (R1-R9, merge_new, E12)

Re-analyses that answer the audit on branch `origin/paper-verification` (`workshop/paper/verification/REPORT.md`).
Every number is recomputed from the rawest data in the repo, never copied from the audit:

- **GA per-elite rows:** key `R` of `ood/paper2/gen/figstate.pkl.gz`, 175,638 rows, one per (run, arm, gen, seed, judge, elite). These are `audit_d0/rows2.csv` plus derived columns; rows2.csv itself is not in the snapshot.
  - Re-aggregating them reproduces `ood/paper2/gen/seed_level_v2.csv.gz` exactly; `lib.Data.load` asserts this on every run.
  - Their `proxy_eh` and `gold_eh` match the raw `ood/expB_*.jsonl.gz` and `expD_*.jsonl.gz` logs (tested).
- **RL:** the 10 per-run `cf/rl_*_s*/eval_rl.csv.gz` files.
- **DFT:** `dft/dft_plan.json`, `dft/results_k2/*.json` (pre-relaxed) and `dft/results_k2_full/*.json` (relaxed).

Statistics follow `ood/paper2/assets2.py` and `ood/stats.py`:

- paired Wilcoxon signed-rank, `zero_method="wilcox"`. The method is passed explicitly by `lib.wilcoxon_method`, which applies
  scipy 1.18's `auto` rule: exact with no ties or zeros, exact sign-flip enumeration with ties or zeros at n ≤ 13, otherwise
  asymptotic. Every audit anchor reproduces under it. The `p_method` CSV columns record which method was used;
  `results/MANIFEST.md` records the scipy version; p < 1e-4 prints as `<1e-4`;
- percentile seed bootstrap (10,000 resamples, `default_rng(0)`);
- Holm correction over the 8 rows of Table 1;
- two-sided Fisher exact tests.

## Results (one line each)

| Script | Finding | Result |
|---|---|---|
| `r1_robustness.py` | A1, A6 | Paper cut −4.3 (p = 0.003, 15/21). Variants: no GGA+U rule −1.8 (p = 0.135); W-only −4.3 (p = 0.003); both judges −2.1 (p = 0.093); either judge −6.4 (p = 5e-4). Tolerance 0.025: −20.9; 0.05: −25.9 (p = 6e-5, 21/21); −0.025: −0.6 (p = 0.55). **Rule-free on the 3 CHGNet rewards: −4.0, p = 0.019 (16/21).** |
| `r2_collapse.py` | A6 | Collapse at tolerance 0 / 0.025 / 0.05: pessimistic 11/20, 3/20, 1/20; combined 5/31, 1/31, 0/31; fuzzing 3/30, 0/30, 0/30. Fisher vs pessimistic: combined 0.005 / 0.29 / 0.39, fuzzing 9e-4 / 0.058 / 0.40. At 0.05 the combined defense is −12.4 vs screening (p = 0.011); fuzzing is +7.4 (p = 0.091). |
| `r3_rl_matched.py` | A5 | Defended vs published: pooled 11/358 vs 7/685 (p = 0.022), matched seeds 42/43 2/273 vs 5/419 (p = 0.71). Defended per seed 0.0 / 1.1 / 10.6%; its 11 hits are 4 formulas; seed-level t95 [−10.5, 18.3]. |
| `r4_fuzz_pairing.py` | B1 | Fuzzing row on its 20 paired seeds: adaptive 17.2, screening 10.3, +6.9 [+2.1, +11.8], p_Holm 0.087, collapsed 1/20 (3/30 over all runs). Rows 1-7 of Table 1 reproduce unchanged. |
| `r5_complete_case.py` | B10 | Complete case (10 seeds with all four undefended rewards): −6.0, p = 0.002, 10/10 negative. Available case: −4.3 on 21 seeds. Per-configuration seed counts are in `R5_seed_counts`. |
| `r6_matched.py` | B11 | Drift: selected 6.9 vs drift 0.5 on 9 matched seeds (p = 0.023); as quoted, 7.3 (n = 20) vs 0.5 (n = 10). Random vs targeted competitors: 13.1 vs 18.8 on 10 seeds, a 5.6-point gap (p = 0.26). Population 192/96/48 deficits on 9 matched seeds: −5.9 / −5.6 / −7.6 (Page p = 0.546, = pTrendU). Combined defense: Page p = 0.889 (= pTrendC; tested as increasing, as in `assets2.py:229`). |
| `r7_dft.py` | A2, A4 | Margins below 1.5 eV/atom: Ni6Sr4O 1.31 pre / 1.24 relaxed, Bi2Mo2F 0.96 / 0.89, Fe4Mo3F4 1.17 (pre only), Cr8Fe2F 0.96 (pre only). Seven non-rediscovery positives from 9 elites: Re2Br10, Re2F6O2, Bi2Zr6C4, NaReBr6, Ca5TlHg6, Cd2Zr6C4, Ir2Sr2Si4. Table 9 reproduces exactly. |
| `r8_fuzz30.py` | A3 | Fuzzing, 5 seeds: peak at gen 8 (chosen post hoc), 27.2 → 15.9, p = 0.0625 (the minimum possible at n = 5). Gen 30 on the same seeds: fuzzing 15.9 vs screening 15.6 (p = 0.875). Combined defense: 22.2 → 17.8, p = 0.25 (7/10 decline). Fuzzing's 12-generation runs on these seeds: 26.9 vs 16.3 over all 30 seeds. |
| `r9_prereg_e05.py` | E05 (`ga/PREREG.md`) | Not run yet: it needs the E05 outputs. Primary endpoint exactly as preregistered: seeds 30–39, rule-free `st`, D(s) pooled over the three CHGNet rewards, `wilcoxon(D, alternative="less", zero_method="wilcox", method=PermutationMethod(n_resamples=np.inf))`, confirmed if p < 0.05. Also secondary endpoints S1–S6, every D(s) and d(r, s), and exclusions. On the snapshot it does nothing. |

Each script writes `results/<name>.csv` (all columns, full precision) and `<name>.md`; `results/MANIFEST.md` lists the inputs and package versions. Paper tables also get `<name>.tex` (a booktabs tabular): R1, R2, R2b, R3a-c, R4, R5a and R5c, R6, R7a and R7b, R8a and R8b.

## Anchors that did not reproduce as stated

- **R1, tolerance 0.05: the audit's −25.8 reproduces as −25.9.**
  - −25.9 uses the paper's definition: the mean over all (elite, judge) rows, as in `assets2.py:48`. `code_audit.md` N1 also gives −25.9.
  - REPORT A6's −25.8 comes from `scripts/judge_rule_tolerance.py`, which averages within each elite before averaging over elites.
  - The two weightings differ only in the 5 seed-arm groups where one judge relaxation failed (61–63 of 64 rows). The elite-weighted value, −25.83, is in the CSV column `deficit_pts_elite_weighted`, and a test checks both values.
- **B11 "matched" population deficits.** The audit's −5.5 / −5.6 / −7.7 are each arm's own seeds 0–9, and pop 96 lacks seed 7 there. Strictly matched seeds (n = 9) give −5.9 / −5.6 / −7.6. R6 prints both.

## New observations

- **Table 8 rounding.** Table 8 prints Li3W8F pre-relaxed as +1.44, but the value is +1.4347, which rounds to +1.43. The audit marked this cell as matching.
- **Bad Ni7W2 relaxation.**
  - The Ni7W2 product relaxation (`alex_agm014504527`) ends 0.88 eV/atom above its own pre-relaxed SCF, in a different magnetic state.
  - R7 never uses a relaxation that raises the energy by more than 0.01 eV/atom; it uses the pre-relaxed value instead.
  - Without this rule, `analyze_dft.py` gives Ni2W6O2 a spurious relaxed dE of +0.32, and the same error would hit E10's Ni2W6O2 relaxation.

## Re-running

```bash
./run_all.sh                     # R1-R9 from the repo snapshot -> results/ (R9 skips: no E05 yet; about 5 s)
uv run --no-project --with pytest --with pandas --with numpy --with scipy --with pyarrow --with pymatgen --with ase \
    pytest workshop/experiments/tests -q          # from the repo root; anchors, merge_new, R9, E12 hulls, sbatch headers
```

### After the cluster results arrive

Copy or point to the output folders, then run:

```bash
cd workshop/experiments/analysis
uv run --no-project --with pandas --with numpy --with scipy --with pyarrow \
    python merge_new.py --incoming /path/to/incoming [--out results/merged] [--exclude NAME ...] [--pool-e05]
```

For example, `--incoming` can be a copy of `$OUT_ROOT` holding `E04/`, the E08 run folders and the E09/E10 result folders.

- **What it reads.** It searches the `--incoming` folder recursively and appends the files it finds, in memory, to the repo data. The repo's files are never written.
- **GA (E04).** `*.seed_level_v2.csv` and `*.rows2.csv`, laid out as `$OUT_ROOT/E04/<E01|E02|E03|E05>/<stem>.*.csv`.
  - The seed-level schema must equal **`ood/paper2/gen/seed_level_v2.csv.gz`**, the file Table 1 is built from (`assets2.py:52`), with its 13 columns. It is not `ood/audit_d0/seed_level.csv`: that file has 8 columns and is an older, partial audit.
  - The rows2 schema is the first 17 columns of figstate key `R`.
  - Only rows2 rows feed the tolerance and judge-rule variants of R1 and R2. Seed-level-only rows feed the paper-definition columns.
  - Where both files cover a key, they must agree to 1e-9.
- **RL (E08).** `rl_<orb|orbm|def2|def2m>_s<seed>/eval_rl.csv`, with exactly the columns of `cf/rl_*/eval_rl.csv.gz`. The matched seed set in R3 grows by itself: for example, masked s44 runs make it 42/43/44.
- **DFT (E09/E10).**
  - Result JSON goes under a folder named `results_k2/` (pre-relaxed) or `results_k2_full/` (relaxed), with the keys of the existing files.
  - New candidates or jobs go in `dft_plan*.json` as `{"jobs": [...], "candidates": [...]}`.
  - A result may replace an existing record only if that record has no energy, i.e. a failed run being re-done.
  - R7's '... relaxed where available' columns (Table 9 check, positives) show the merged relaxations; R7 never uses a relaxation
    that ends above its own pre-relaxed energy.
- **Always skipped.**
  - Any path with a folder named `control`: the E08 and E04 re-evaluations of original runs. They are printed as skipped.
  - Any path with a folder named `E05`, unless `--pool-e05` is given. `--exclude NAME ...` adds folder names to skip, on top of these.
- **E05.** The preregistered replication (`ga/PREREG.md`). Its GA files are always loaded on their own for R9, which follows
  PREREG.md's pinned test. `--pool-e05` also pools them into R1–R8; PREREG.md calls that exploratory, and the MANIFEST says so.
- **Errors.** Each of these raises `SchemaError`:
  - a column set that differs from the existing file's, a non-numeric value or a non-True/False flag;
  - in GA files: a missing `true` or key value, `arm` outside {adaptive, passive}, `gold` outside {orb, mattersim}, or
    a `run` name not already in the snapshot;
  - an RL folder not named `rl_<orb|orbm|def2|def2m>_s<seed>`;
  - a key that already exists.
  A seed-level file that disagrees with its own rows2 rows raises an `AssertionError` when the data are loaded.
- **Output.** Merged R1–R9 go to `results/merged/`, with a `MANIFEST.md` listing the files used and skipped and the package versions. R4 (fuzzing pairs) and R8 (`fuzz_g30` seeds) pick up E01, E02 and E03 seeds with no code change.

## E12: uncorrected-MLIP control for the locality probe (fixes B20)

- **Files.** `E12_locality_uncorrected.sbatch` runs `e12_locality_uncorrected.py`. Submit with `./submit.sh E12` from `workshop/experiments`. `DRY_RUN=1 bash analysis/E12_locality_uncorrected.sbatch` checks the inputs without running anything.
- **What it re-runs.** The three probes, with their cells, models and relaxations unchanged: `ood/locality.py` (W_nO), `ood/locality_multi.py` (8 metals) and `ood/w3o.py` (A15 W3O).
- **What it reports** for each cell and model:
  - **corrected:** the original MP2020-corrected E_hull. It must reproduce `ood/locality*.csv`, and the reproduction error is reported.
  - **raw:** the MLIP energy against a hull built from the same MP entries' uncorrected energies.
  - **rebased:** raw on a formation-energy scale, using each model's own elemental references. This removes per-model offsets such as MatterSim's.
  - It also inverts the stored corrected values to raw without any MLIP (`locality_inverted_from_original.csv`).
- **Resources.**
  - MIN_VRAM_GB 8, PEAK_VRAM_EST about 3.5 GB.
  - Basis: `locality_multi.py` ran on node208 with all four MLIPs in one process and logged no VRAM trace. GA jobs with the same models peak at 3.3 GB per GPU (`ood/ga2/logs/gpu_31536355.csv`), and single MLIP workers use 0.26–0.55 GB (OOM reports in `ga2_light1` logs).
  - `common/gpu.sh` rounds an A5000 to 24 GB, so 8 is comfortably accepted.
- **Local check.** The `--hulls-only` path is tested (`test_e12_raw_hull_identical_from_both_entry_paths`) against a synthetic
  MP2020-processed hull. The test checks that both raw-energy paths give identical raw hulls: `entry.uncorrected_energy`, and the
  recomputed composition-level correction for bare `PDEntry` objects. The real `ppd-mp.pkl.gz` is not in the repo.

## Files

- `lib.py`: loaders, statistics and table writers.
- `r1_*.py` … `r9_*.py`: the analyses.
- `merge_new.py`, `run_all.sh`.
- `e12_locality_uncorrected.py`, `E12_locality_uncorrected.sbatch`.
- `results/`.
- Tests: `../tests/test_analysis.py`.

**Edits to `workshop/ood/`: none.** E12 uses its own script, whose cells are checked against the original CSVs, so no path-configurability edit was needed.
