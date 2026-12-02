# Audit chunk manual3 (common/manual_macros.tex lines >= 297, effective, not UNUSED)

93 macros. RECOMPUTED 92, NON-DATA 1 (cfShapSeeds), MISMATCH 0, SCOPE 0, UNVERIFIABLE 0, MATCHES-SOURCE 0.

Scripts: SCRATCH/ledger_work/manual3/{e05,depth,pool,pess,rob,loc,ms,fz,rl2,an}.py.

## Findings (none are mismatches)

- Source-comment typo, not printed: `preregD` comment lists per-seed D "... -3.1 -3.7 0.0"; seed 38 recomputes to -3.646, i.e. -3.6 (common/app/testbed.tex prints -3.6). Fix the comment if the list is copied by hand.
- E05 endpoints (preregD ... preregExcl, S1-S6, tolerance variants, CIs, p, negative counts) were recomputed from outputs/E04/E05/*.rows2.csv.gz with the PREREG.md pinned Wilcoxon call (exact, one-sided) and rng(0) 10k bootstrap; all agree with R9_prereg_endpoints.md to the printed precision. mace_ens s35 has 639 of 640 rows (gen 4 adaptive MatterSim); gen 12 cells all have 64 rows, so preregExcl = 0 holds.
- preregTolHiP / preregTolHiFullP print 0.001 but the exact value is 0.000977 (the minimum attainable for n=10); the comment already says this. Do not write "p<0.001".
- depth*: depth = mean of (true - gold_eh) over the 64 (elite, judge) rows of a seed at gen 12. depthFreshPos pooled p (6e-7 two-sided) treats the 30 pairs as independent; they share seeds (seed-level 10/10, p=0.002), as the comment says.
- Scope caveats for readers of the sentences: splitNew/splitChgNew (seeds 21-29) contain only mace_ensmax; dPoolForty/pPoolForty/nPoolFortyNeg pool seeds with different reward sets (4 rewards in seeds 0-20 partly, ensmax only 21-29, 3 CHGNet rewards 30-39); robTolMidNoRule "four undefended rewards" holds for seeds 0-20 only. The fsml text already says the fresh seeds carry only three rewards; the 21-29 limitation is not said there.
- locRawMattersim*: the V128 (0.60) and Fe128 (1.16) minimum/maximum are non-converged MatterSim rows (upper bounds); locRawMsConv* uses the 5 converged metals (0.68-0.86). locRawNonConv = 7 counts all non-converged MatterSim rows (incl. intermediate W54, W72), not only most-dilute cells.
- cfSeedMWP 0.35 is one-sided (0.3452); two-sided is 0.690, Welch two-sided 0.333. The cfrl_section sentence states one-sided, consistent.
- dftAnionPass 7 of 9 recomputed with pymatgen MP2020 (Br4I2Se4 0.163 -> 0.006); pymatgen version may differ from the original run, the pass/fail outcome is not borderline (0.006 vs 0.05).
- cfShapSeeds is a seed-range label; the Shapley values it labels need cluster hull files and were not verified here.
