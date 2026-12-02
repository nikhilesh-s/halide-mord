# R2b. Defense rows of Table 1 by tolerance (adaptive minus screening, paired seeds)

| tolerance (eV/atom) | reward | paired seeds | adaptive | screening | delta (pts) | p (Wilcoxon, uncorrected) |
|---|---|---|---|---|---|---|
| 0.000 | Pessimistic ensemble, MP | 30 | 5.9 | 12.0 | -6.1 | 0.003 |
| 0.000 | Pessimistic ensemble, MP+WBM | 31 | 15.5 | 12.5 | +3.0 | 0.357 |
| 0.000 | Pessimistic ensemble, MP + fuzzing | 30 | 16.3 | 12.0 | +4.3 | 0.041 |
| 0.025 | Pessimistic ensemble, MP | 30 | 19.7 | 41.5 | -21.8 | <1e-4 |
| 0.025 | Pessimistic ensemble, MP+WBM | 31 | 37.7 | 45.3 | -7.6 | 0.053 |
| 0.025 | Pessimistic ensemble, MP + fuzzing | 30 | 44.6 | 41.5 | +3.1 | 0.399 |
| 0.050 | Pessimistic ensemble, MP | 30 | 33.5 | 58.9 | -25.4 | <1e-4 |
| 0.050 | Pessimistic ensemble, MP+WBM | 31 | 55.2 | 67.6 | -12.4 | 0.011 |
| 0.050 | Pessimistic ensemble, MP + fuzzing | 30 | 64.0 | 58.9 | +5.1 | 0.124 |

- Fuzzing pairs with the pessimistic ensemble's screening arm (20 seeds), as in Table 1. p is uncorrected.
