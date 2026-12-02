# R8a. 30-generation runs at the final generation, matched seeds

| comparison | scope | n | gen 30 | delta (pts) | p (Wilcoxon) |
|---|---|---|---|---|---|
| fuzzing vs screening (pess. ens.) | pair's common seeds | 10 | 13.3 vs 12.2 | +1.1 | 0.648 |
| fuzzing vs screening (pess. ens.) | seeds common to all five arms | 10 | 13.3 vs 12.2 | +1.1 | 0.648 |
| combined defense vs screening (combined reward) | pair's common seeds | 10 | 17.8 vs 15.9 | +1.9 | 0.641 |
| combined defense vs screening (combined reward) | seeds common to all five arms | 10 | 17.8 vs 15.9 | +1.9 | 0.641 |
| undefended pess. ens. vs screening (pess. ens.) | pair's common seeds | 10 | 4.5 vs 12.2 | -7.7 | 0.016 |
| undefended pess. ens. vs screening (pess. ens.) | seeds common to all five arms | 10 | 4.5 vs 12.2 | -7.7 | 0.016 |
| fuzzing vs combined defense | pair's common seeds | 10 | 13.3 vs 17.8 | -4.5 | 0.824 |
| fuzzing vs combined defense | seeds common to all five arms | 10 | 13.3 vs 17.8 | -4.5 | 0.824 |

- Final generation 30. Fuzzing seeds: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]. Peak generation is picked after the fact from the mean curve, so its p is optimistic; with n seeds the smallest attainable two-sided Wilcoxon p is 2/2^n (0.0020 for n=10).
- Representativeness: fuzz (12-gen runs) at gen 12, on the fuzz_g30 seeds 18.8; fuzz (12-gen runs) at gen 12, all seeds 16.3; n all seeds 30; fuzz_g30 at gen 12 19.1; screening (pess. ens.) gen 30, all its seeds 12.2; n screening seeds 10.
- Arms with fewer seeds than the matched set are compared on the pair's common seeds; 'seeds common to all five arms' is the strict match.
