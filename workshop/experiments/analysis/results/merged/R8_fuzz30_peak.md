# R8b. Peak-to-final decline of the judge-stable rate (per arm, all its seeds)

| arm | n | peak gen (post hoc) | peak -> final (%) | seeds declining | p (Wilcoxon) |
|---|---|---|---|---|---|
| fuzzing | 10 | 8 | 21.2 -> 13.3 | 8/10 | 0.0078 |
| combined defense | 10 | 12 | 22.2 -> 17.8 | 7/10 | 0.2500 |
| undefended pess. ens. | 10 | 4 | 10.2 -> 4.5 | 8/10 | 0.1367 |
| screening (pess. ens.) | 10 | 4 | 12.8 -> 12.2 | 4/10 | 0.9375 |
| screening (combined reward) | 10 | 30 | 15.9 -> 15.9 | 0/10 | n/a |

- Final generation 30. Fuzzing seeds: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]. Peak generation is picked after the fact from the mean curve, so its p is optimistic; with n seeds the smallest attainable two-sided Wilcoxon p is 2/2^n (0.0020 for n=10).
