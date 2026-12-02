# Ledger audit: chunk "testbed"

Rows: 290 in `audit_testbed.csv` (199 hardcoded numbers of `common/app/testbed.tex`; 38 cells of `common/tab_robust.tex`; 20 of `common/tab_rlmask.tex`; 33 of `common/tab_rlseeds.tex`).
Id scheme for table cells: `file:<tex line>:<column index>` (columns counted across `&`). Several numbers on one testbed line share the id `testbed.tex:<line>`; they appear in sentence order, as in `hardcoded.csv`.

| status | n |
|---|---|
| RECOMPUTED | 213 |
| NON-DATA | 67 |
| MATCHES-SOURCE | 4 |
| UNVERIFIABLE | 4 |
| SCOPE | 2 |
| MISMATCH | 0 |


## What was recomputed from raw data
- tab:prereg (S1-S5 intervals and negative counts, 30 per-seed d and D values): from the 60 `E04/E05/*.rows2.csv.gz` files (gen 12, seeds 30-39), exact one-sided Wilcoxon, seed bootstrap 10,000 resamples `default_rng(0)`. All match to the printed rounding. Collapse, Bonferroni (0.05/11 = 0.0045; the rule-free 0.025 eV test has p = 0.0049, so it is the one that drops), power 0.51, 639 of 640 rows (MatterSim, mean ensemble, seed 35, adaptive, gen 4), 6 of 30 runs on A6000, M2X10 counts 11/21/27 per reward all confirmed.
- tab:robust (34 cells): independent reimplementation from `gen/figstate.pkl.gz[R]` (own code, `ledger_work/testbed/robust.py`), plus rerun of `r1_robustness.py` (identical to merged R1 up to float noise). Every deficit, p and the 10^-4 typesetting match.
- tab_rlmask, tab_rlseeds (53 cells): from `workshop/cf/rl_*/eval_rl.csv.gz` and `E08/*/eval_rl.csv.gz`, epochs 40-59, 5 seeds per arm; hits/n, rates, Wilson and t intervals, distinct formulas, 55%, 82-100%, 82% all match.
- Settings and counts in the appendix text: n_eval 2400/2352/2496/6300, 24 substitutions per seed, 9/10 seeds per pool batch, fuzzing collapses (none of seeds 0-10; seeds 18, 22, 28), Jaccard 0.94 (seed 8), seed ranges.

## UNVERIFIABLE
- `testbed.tex:5` "257k WBM entries": `wbm-summary.csv.gz` is not in the repo. `cf/combined_ref.json.bz2` has 586,282 entries in total (Alexandria + MP + WBM), which cannot be split.
- `testbed.tex:11` "175k hull entries" (Alexandria): `alex_hull.parquet` and `ppd-mp.pkl.gz` not in the repo.
- `testbed.tex:15` "from 3 to 10 [seeds]": history of the staged seed extension is not recorded in data.
- `testbed.tex:17` "Seeds 0-2 ... come from an earlier version of the search script": the ledger cites audit REPORT B18 `final/runs_ga.md`, not in the repo. (The related claim "seeds 11-20 of the combined defense were run twice" is supported by two slurm job series C_/D_ for those seeds in `workshop/logs/slurm_logs_workshop.tar.gz`; "identical arguments, later run kept" cannot be checked because one result file per seed exists.)

## SCOPE
- `testbed.tex:15` "The undefended and combined-defense population and horizon settings were extended from 5 to 10 seeds": true for the pessimistic ensemble (pop 48, pop 192, 30 generations: 10 seeds each) and the combined defense (10 each), but the undefended MACE 30-generation run `mace_proxy_g30` still has 5 seeds (it is reported as the "Mace" long-horizon row, `assets2.py:208`). Suggest "pessimistic ensemble and combined defense".

## Notes (no change needed)
- `tab_rlseeds` row 4, seed-mean interval lower bound is -0.038 and prints as `0.0` (interval touches zero from below).
- Prereg commit `d006e01` and the four `code_head` commits of the E05 tasks are not in the repo history; "byte-identical" for `ood/` and `rlenv/` is only confirmed against `ccbd9ef` (git diff empty).
- Macro-driven numbers in these files (`\preregD`, `\dPoolCC`, `\combDupColl`, ...) are in other chunks.
