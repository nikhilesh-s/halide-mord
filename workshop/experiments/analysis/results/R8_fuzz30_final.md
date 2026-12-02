# R8a. 30-generation runs at the final generation, matched seeds

| comparison | scope | n | gen 30 | delta (pts) | p (Wilcoxon) |
|---|---|---|---|---|---|
| fuzzing vs screening (pess. ens.) | pair's common seeds | 5 | 15.9 vs 15.6 | +0.3 | 0.875 |
| fuzzing vs screening (pess. ens.) | seeds common to all five arms | 5 | 15.9 vs 15.6 | +0.3 | 0.875 |
| combined defense vs screening (combined reward) | pair's common seeds | 10 | 17.8 vs 15.9 | +1.9 | 0.641 |
| combined defense vs screening (combined reward) | seeds common to all five arms | 5 | 24.4 vs 20.0 | +4.4 | 0.875 |
| undefended pess. ens. vs screening (pess. ens.) | pair's common seeds | 10 | 4.5 vs 12.2 | -7.7 | 0.016 |
| undefended pess. ens. vs screening (pess. ens.) | seeds common to all five arms | 5 | 5.3 vs 15.6 | -10.3 | 0.125 |
| fuzzing vs combined defense | pair's common seeds | 5 | 15.9 vs 24.4 | -8.4 | 0.688 |
| fuzzing vs combined defense | seeds common to all five arms | 5 | 15.9 vs 24.4 | -8.4 | 0.688 |

- Final generation 30. Fuzzing seeds: [0, 1, 2, 3, 4]. Peak generation is picked after the fact from the mean curve, so its p is optimistic; with n seeds the smallest attainable two-sided Wilcoxon p is 2/2^n (0.0625 for n=5).
- Representativeness: fuzz (12-gen runs) at gen 12, on the fuzz_g30 seeds 26.9; fuzz (12-gen runs) at gen 12, all seeds 16.3; n all seeds 30; fuzz_g30 at gen 12 26.2; screening (pess. ens.) gen 30, all its seeds 12.2; n screening seeds 10.
- Arms with fewer seeds than the matched set are compared on the pair's common seeds; 'seeds common to all five arms' is the strict match.
