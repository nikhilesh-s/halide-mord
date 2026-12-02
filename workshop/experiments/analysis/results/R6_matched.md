# R6. B11 comparisons on matched seeds

| comparison | arm | as quoted | on matched seeds | p (matched) | page_H1 |
|---|---|---|---|---|---|
| drift control, pessimistic: selected vs no selection | selected (mace_ensmax) | 7.3 (n=20) | 6.9 (n=9) | 0.023 |  |
| drift control, pessimistic: selected vs no selection | drift (mace_ensmax_drift) | 0.5 (n=10) | 0.5 (n=9) |  |  |
| drift control, MACE: selected vs no selection | selected (mace_proxy) | 2.8 (n=19) | 1.7 (n=9) | 0.500 |  |
| drift control, MACE: selected vs no selection | drift (mace_proxy_drift) | 0.3 (n=10) | 0.3 (n=9) |  |  |
| population 192/96/48, undefended: deficit | pop 192 | -5.5 (n=10) | -5.9 (n=9) | 0.546 | adaptive - screening decreases from pop 192 to 48 |
| population 192/96/48, undefended: deficit | pop 96 | -3.0 (n=20) | -5.6 (n=9) |  |  |
| population 192/96/48, undefended: deficit | pop 48 | -7.7 (n=10) | -7.6 (n=9) |  |  |
| population 192/96/48, undefended: deficit, each arm's own seeds 0-9 (the audit's 'matched', not matched) | pop 192 | -5.5 (n=10) | -5.5 (n=10) |  |  |
| population 192/96/48, undefended: deficit, each arm's own seeds 0-9 (the audit's 'matched', not matched) | pop 96 | -3.0 (n=20) | -5.6 (n=9) |  |  |
| population 192/96/48, undefended: deficit, each arm's own seeds 0-9 (the audit's 'matched', not matched) | pop 48 | -7.7 (n=10) | -7.7 (n=10) |  |  |
| population 192/96/48, undefended: adaptive yield | pop 192 | 7.7 (n=10) | 8.2 (n=9) | 0.208 | adaptive yield decreases from pop 192 to 48 |
| population 192/96/48, undefended: adaptive yield | pop 96 | 7.3 (n=20) | 6.9 (n=9) |  |  |
| population 192/96/48, undefended: adaptive yield | pop 48 | 5.2 (n=10) | 5.7 (n=9) |  |  |
| population 192/96/48, combined defense: deficit | pop 192 | 4.7 (n=10) | 4.7 (n=10) | 0.889 | adaptive - screening increases from pop 192 to 48 |
| population 192/96/48, combined defense: deficit | pop 96 | 3.0 (n=31) | 7.7 (n=10) |  |  |
| population 192/96/48, combined defense: deficit | pop 48 | 1.1 (n=10) | 1.1 (n=10) |  |  |
| population 192/96/48, combined defense: deficit, each arm's own seeds 0-9 (the audit's 'matched', not matched) | pop 192 | 4.7 (n=10) | 4.7 (n=10) |  |  |
| population 192/96/48, combined defense: deficit, each arm's own seeds 0-9 (the audit's 'matched', not matched) | pop 96 | 3.0 (n=31) | 7.7 (n=10) |  |  |
| population 192/96/48, combined defense: deficit, each arm's own seeds 0-9 (the audit's 'matched', not matched) | pop 48 | 1.1 (n=10) | 1.1 (n=10) |  |  |
| population 192/96/48, combined defense: adaptive yield | pop 192 | 17.2 (n=10) | 17.2 (n=10) | 0.220 | adaptive yield decreases from pop 192 to 48 |
| population 192/96/48, combined defense: adaptive yield | pop 96 | 15.5 (n=31) | 20.8 (n=10) |  |  |
| population 192/96/48, combined defense: adaptive yield | pop 48 | 14.5 (n=10) | 14.5 (n=10) |  |  |
| population 192/96/48, fuzzing: deficit | pop 192 | -1.6 (n=5) | -1.6 (n=5) | 0.079 | adaptive - screening increases from pop 192 to 48 |
| population 192/96/48, fuzzing: deficit | pop 96 | 6.9 (n=20) | 9.4 (n=5) |  |  |
| population 192/96/48, fuzzing: deficit | pop 48 | 11.2 (n=5) | 11.2 (n=5) |  |  |
| random vs targeted competitors | targeted (fuzz) | 16.3 (n=30) | 18.8 (n=10) | 0.262 |  |
| random vs targeted competitors | random (fuzz_rand) | 13.1 (n=10) | 13.1 (n=10) |  |  |
| competitors per round 8/24/48 | 8 (fuzz_B8) | 23.6 (n=10) | 23.6 (n=10) |  |  |
| competitors per round 8/24/48 | 24 (fuzz) | 16.3 (n=30) | 18.8 (n=10) |  |  |
| competitors per round 8/24/48 | 48 (fuzz_B48) | 12.8 (n=10) | 12.8 (n=10) |  |  |

- Tests: paired Wilcoxon for two arms (method in CSV column p_method); Page's trend test for population series, one-sided in the direction given by page_H1 (adaptive minus screening, or the adaptive yield, along pop 192 -> 96 -> 48). Deficit directions follow assets2.py:229: decreasing for the undefended ensemble (pTrendU), increasing for the combined defense (pTrendC) and, by analogy, for fuzzing; the yield test is the decreasing one (code_audit.md N3). Uncorrected.
- Fuzzing population arms pair with the screening arm of the same population (pressure figure); fuzzing at pop 96 pairs with mace_ensmax passive.
- Undefended deficits on each arm's own seeds 0-9 (not matched): -5.5 (n=10) / -5.6 (n=9) / -7.7 (n=10); on strictly matched seeds: -5.9 / -5.6 / -7.6 (n=9). The audit's B11 'matched' -5.5/-5.6/-7.7 is the former.
- The 30-generation horizon arms are analysed in R8.
