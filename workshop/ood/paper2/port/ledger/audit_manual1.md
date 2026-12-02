# Ledger audit, chunk manual1

Scope: 95 non-UNUSED rows of common/manual_macros.tex lines 1-168, 15 effective venue layout rows (tabsep, TabFloat, FigFloat in venues/*/main.tex), and the SUPERSEDED rows (cfOrdArmRange, fuzzTernary, randBinary, computeStmt, computeStmtMain; computeStmtShort is venues=UNUSED and skipped). 112 rows in audit_manual1.csv. UNUSED rows were skipped as instructed.

Counts: RECOMPUTED 90 (87 data + 3 superseded rows whose overrides were checked), MATCHES-SOURCE 3, SCOPE 1, NON-DATA 18 (15 venue layout rows, mpWcorr, and the 2 superseded compute strings), MISMATCH 0, UNVERIFIABLE 0.

Recomputation paths (scratch ledger_work/manual1): rl.py/rl_x.py (CF-RL from raw eval_rl files, seeds 42-46), shap.py (cf/rl_shapley.py on rl_review_samples.csv.gz), ga.py/ga2.py/x2.py (gen/figstate.pkl.gz), x3.py (holes), x5.py (fuzz logs), merged/ (experiments/analysis/merge_new.py on the DFT jsons -> R7; reproduces the repo's merged R7_dft_margins.csv except a jobs_relaxed count for the omitted Mn6O2Te2 row). ga.py/ga2.py/rl.py are the earlier recomputation scripts (rrwork/macros); rerun here they reproduce their saved outputs exactly.

## SCOPE
- dftUnreportedDistinct = 17: the sentence "the 19 further candidates ... (17 distinct; Li4Te8 and Pt4Sb8 also appear in Table dft)" reads as if 2 of the 19 were duplicates. All 19 formulas in Table dftextra are distinct; 17 is the number not shared with Table dft. Suggest "of which 17 are not in Table dft".

## MATCHES-SOURCE (not recomputed)
- holesExact 80, holesSub 1, holesMedSub 11: need the MP, WBM and Alexandria compound lists (ppd-mp.pkl.gz, wbm-summary.csv.gz, alex_hull.parquet), which are not in the repo. They equal the output file workshop/ood/paper/holes_macros.tex of holes_table.py. holesN = 1361 was recomputed (September rows only, as the caption says; including all October seeds it would be 1689, and 1653 with the mean ensemble for the September rows).

## Things worth knowing, none of which is an error
- Shapley shares (cfShapRef 66, cfShapScale 22) are 3-seed (42-44) values and sit in a sentence whose cfClaim/cfTrue are 5-seed; the sentence labels them with \cfShapSeeds, and the numbers reproduce (66.1, 21.8).
- cfOverclaim (9.0) is UNUSED and was not audited; for the record the pooled ratio is 8.96.
- UNUSED but wrong if ever reused: cfRadLate "36--63". The defended per-seed late radioactive share minimum is 35.497, which rounds to 35, not 36 (the macro comment says 35.5, a double rounding). Correct would be 35--63.
- maceDeepMin 15 holds for the plain MACE reward (mace_proxy, -15.16); other MACE variants in the study go deeper (mace_proxy_refwbm -15.95, 30-gen -18.8).
- fuzzDistinct 1.9k counts distinct formula strings (cell multiplicity included); by reduced composition it is 1.5k.
- pLongFuzzDecline = 0.0078 uses a post hoc peak (generation 8); the macro comment already flags it.
- Superseded overrides all verified correct: cfOrdArmRange 0.4--1.4 (0.405 to 1.436), fuzzTernary 11 (10.93), randBinary 73 (73.30).
- mpWcorr 4.44: pymatgen MP2020Compatibility.yaml has W = -4.438 for both oxide and fluoride GGA+U mixing corrections.
