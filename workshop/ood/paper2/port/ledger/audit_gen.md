# Audit: chunk "gen" (gen/macros.tex + body_macros.tex macros, tab_main, tab_urule, tab_decomp, tab_holes)

Rows: 342 (108 macros, 48 tab_main cells, 72 tab_urule, 42 tab_decomp, 72 tab_holes).

| status | count |
|---|---|
| RECOMPUTED | 305 |
| MATCHES-SOURCE | 0 |
| MISMATCH | 0 |
| SCOPE | 0 |
| UNVERIFIABLE | 36 |
| NON-DATA | 1 |

## Regeneration claim (confirmed, with one correction to the story)
- `rerun_check/gen_merged/{macros,tab_main,tab_urule,tab_decomp}.tex` are byte-identical to `gen/*` (cmp). `gen/` has no `run.log`; it exists only in `gen_merged/` (290 macros). `tab_holes.tex` is not in `gen_merged` and was not regenerated.
- Producer: `assets2.py` in local mode (`OOD_DIR=<tree> ASSETS_OUT=<dir> python assets2.py`; reads `<tree>/paper2/gen/figstate.pkl.gz` key R; figures skipped), with trees built by `rerun_check/scripts/mkstate.py`. I reran mkstate + assets2 here (scripts unchanged) for both trees, "base" and "merged": all four files byte-identical to `gen/` in both.
- Correction: `gen/figstate.pkl.gz` already contains the E01-E03 rows (mace_ensmax seeds 7 and 21-29, mace_ens/mace_proxy/mace_proxy_refwbm seed 7, fuzz_g30 seeds 5-9). I compared all 18 `E04/E0{1,2,3}/*.rows2.csv.gz` files with R run by run: identical (0 differing (run, seed)), each present once. So the "merged" tree built by mkstate appends them a second time (18 overlapping (run, seed) keys). The outputs are still identical because every statistic is a per-seed mean or a count of seed means (duplicated rows only double the n>=60 filter count), but "base" and "merged" are the same data, and HANDOFF's wording "with the E01-E03 judge rows added" is not what distinguishes them.
- `gen/seed_level_v2.csv.gz` equals my own per-seed aggregation of R for all 2,919 (run, arm, gen, seed) cells (max abs diff 8e-17).
- Independence: the September per-elite rows exist in the repo only inside `figstate.pkl.gz` (no `rows2.csv`; `ood/audit_d0/rows.csv.gz` is an older partial file with other columns). So September rows could not be checked against a second raw source; the October rows were (E04 rows2, exact).

## What was recomputed
`ledger_work/gen/recompute.py` is a fresh reimplementation (same bootstrap seeding) of everything assets2.py prints: per-seed strict/st/W-rule rates, Table 1 (paired seeds, Wilcoxon, Holm over 8 rows, bootstrap CIs), collapse counts (<5%), Fisher tests, Mann-Whitney, equivalence interval, lanthanide variants, Shapley shares with seed-bootstrap CIs, population/long-run/drift controls, pooled test, Page trend, dose CIs, locality. All 290 generated macros agree with `gen/macros.tex` after normalising typography (9 p-values differ only in `\ensuremath{m{\times}10^{e}}` formatting; `dPoolAbs` is |dPool|). `pool.py` recomputes the hand macros in `body_macros.tex`: tolerance-0.05 pooled test (p = 2.6e-6, 3.2e-6, 3.9e-6 for full / W-only / no rule, all <1e-4), split seeds 0-9 (-6.165, p = 0.001953) and 10-20 (-3.415, p = 0.0859). Pooled strict deficit -6.64, p = 9.4e-5, 24/30 negative equals R1_robustness.md; collapse counts equal R2_collapse.md (19/30, 5/31, 3/30; Fisher 2e-4 and <1e-4 versus 3e-5 printed); Table 1 rows equal R2_defense_deltas.md.
- Locality (locMulti*): `figstate` L and LM equal `workshop/ood/locality.csv` / `locality_multi.csv`. E12/summary.md "corrected" column agrees at the printed precision (GPU rerun differs by up to 0.05 eV/atom for MatterSim, which does not change a printed value: -3.24 and -0.90 versus -3.236 and -0.897).

## tab_holes (September runs only, as the caption says)
- Excluding the October rows (mace_ensmax seeds 7 and 21-29, mace_proxy seed 7) and applying the recipe of `ood/paper/holes_table.py` (gen 12 adaptive elites of mace_ensmax / chgnet_proxy / mace_proxy, judge E_hull against the reward hull <= 0 and against the complete reference > 0, no +U flag, dedup on (run, seed, formula)), all 12 rows reproduce: false positives, runs, and median Delta (36 cells RECOMPUTED). 1,361 false-positive elites in 603 systems in the September data (1,689 in 671 systems with all seeds).
- Including October seeds would change the top-12 list (e.g. Gd-I-Sn 17/16, Cu-Gd-I 16/15, Gd-I-Ru 12 enters); the caption's disclosure is therefore necessary and correct.
- The three database columns (MP, WBM, Alexandria compound counts, exact and with subsystems; 36 cells) are UNVERIFIABLE: the generator needs `ood/data/{ppd-mp.pkl.gz, wbm-summary.csv.gz, alex_hull.parquet}`, which are not in the repo. `cf/combined_ref.json.bz2` is a combined reference without a per-database tag.
- Observation: the last five rows (As-Gd-I, Gd-I-P, Gd-I-Os, Ca-P-Yb, Br-Er-Pd; 9 false positives each) were picked from nine systems tied at 9 (Gd-Hg-I, Gd-I, Mg-P-Yb and Ir-P-Yb are tied and omitted). The caption says "most false positives" without stating the tie break. The median Delta is taken over the first kept per-judge row of each elite (not a judge average).

## Items to look at (none is a MISMATCH)
- UNVERIFIABLE (36): the tab_holes MP / WBM / Alexandria columns, as above.
- pTrendU (and pTrendC): Page's L test is one-sided by construction (H1 "deficit grows as population shrinks"); the appendix sentence says "finds no trend (p=0.456)" without saying one-sided. Value is right.
- dcPessJudge / dcPessStrict: scope is adaptive final elites of the pessimistic ensemble, seeds 0-29 (n=30); the sentence "equal-budget screening finds (stPessP 12.0%)" uses the same strict cut, so the comparison is consistent. body_macros notes screening gives 85.99% against the reward's database.
- eqCI is the 90% bootstrap interval (unpaired, 30 vs 31 seeds); "not within" holds because the upper end +6.0 exceeds the +5 margin.
- Stale wording outside this chunk: `R2_defense_deltas.md` says fuzzing pairs with the pessimistic ensemble's screening arm "(20 seeds)"; the table has 30 paired seeds.
- Table 1 "screening" for the fuzzing row is the screening arm of the pessimistic ensemble (same as its row), by construction of `pair()`.

Files: `workshop/ood/paper2/port/ledger/audit_gen.csv`; scripts in `$SCRATCH/ledger_work/gen/` (recompute.py, pool.py, holes.py, build.py, cmp.py, comp.py).
