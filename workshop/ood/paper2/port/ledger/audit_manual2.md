# Ledger audit, chunk manual2 (common/manual_macros.tex lines 169-296)

93 rows (effective=yes, venues != UNUSED). Output: port/ledger/audit_manual2.csv. Scripts and logs: SCRATCH/ledger_work/manual2/.

| status | count |
|---|---|
| RECOMPUTED | 87 |
| MATCHES-SOURCE | 1 (preregDate) |
| NON-DATA | 3 (codeStmtOpen, codeStmtOpenShort, preregSeeds) |
| SCOPE | 1 |
| MISMATCH | 1 |
| UNVERIFIABLE | 0 |

## MISMATCH

- **holesNwithEns** (printed 1,653, line 232). Stale. The filter of ood/paper/holes_table.py (adaptive, gen 12, runs mace_ensmax, chgnet_proxy, mace_proxy, mace_ens; gold_eh<=0 and true>0 and not GGA+U-regime; unique run/seed/formula) on the current gen/figstate.pkl.gz gives **2,011** elites (706 chemical systems). I first reproduced the printed pre-rerun values exactly (1,361 and 1,653) by dropping the E02 mace_ensmax seeds 21-29 and the E03 seed-7 rows, so the filter is right and the number is out of date. `\holesN` (1,361, line 48, outside this chunk) is stale the same way: current value 1,689 (671 systems). gen/tab_holes.tex and the 80%/1% shares also need regeneration (needs ppd-mp.pkl.gz, wbm-summary.csv.gz, alex_hull.parquet, not in the repo).

## SCOPE

- **dftExtraCombPass** ("six of nine"; common/dft_section.tex: "lie within 0.05 eV of their products"). The count is right for dE <= 0.05 eV/atom (K2F6Se, RuTlF6, OsTl2F6, HgSc3N, HgK2F6, AlCs2F6), but HgSc3N is at -0.133, so "within 0.05" in the two-sided sense gives 5 of 9. Suggest "have dE <= 0.05 eV/atom".

## Notes (values right; wording or provenance worth knowing)

- declLo is the pessimistic ensemble (5.26), no longer the smallest decline (CHGNet 4.75); declChg 4.7495 rounds to 4.7 only barely.
- combDupDiff/combDupColl: the discarded run C survives only as logs (output file overwritten); 6/10 is from final-generation best/elite-mean log lines, 4/5 collapses are on the kept run.
- preregDate: the comment cites commit d006e016, not in the lifelong-submission history; the PREREG.md blob (c01901dc) is identical and its commit ccbd9ef is dated 2026-10-06 22:33:59 -0700 (7 Oct UTC).
- gpuhGA: 303.0 + 85.7 (log stamps x GPUs) + 65.6 (chain_log) = 454.3, printed "about 450". E04 audit, RL and DFT jobs excluded.
- covNoRuleD/P rest on 10 seeds only (MACE coverage gate). medDist and depth p-values are nominal two-sided Wilcoxon.
- computeStmt hardware list: nodes.txt has an rtx_6000 node, but no log with a host line maps to it; the other listed GPU types are all observed.
