# R2b. Defense rows of Table 1 by tolerance (adaptive minus screening, paired seeds)

| tolerance (eV/atom) | reward | paired seeds | adaptive | screening | delta (pts) | p (Wilcoxon, uncorrected) |
|---|---|---|---|---|---|---|
| 0.000 | Pessimistic ensemble, MP | 20 | 7.3 | 10.3 | -3.0 | 0.120 |
| 0.000 | Pessimistic ensemble, MP+WBM | 31 | 15.5 | 12.5 | +3.0 | 0.357 |
| 0.000 | Pessimistic ensemble, MP + fuzzing | 20 | 17.2 | 10.3 | +6.9 | 0.015 |
| 0.025 | Pessimistic ensemble, MP | 20 | 20.4 | 40.2 | -19.8 | 4e-4 |
| 0.025 | Pessimistic ensemble, MP+WBM | 31 | 37.7 | 45.3 | -7.6 | 0.053 |
| 0.025 | Pessimistic ensemble, MP + fuzzing | 20 | 46.9 | 40.2 | +6.6 | 0.177 |
| 0.050 | Pessimistic ensemble, MP | 20 | 35.2 | 58.0 | -22.7 | 3e-4 |
| 0.050 | Pessimistic ensemble, MP+WBM | 31 | 55.2 | 67.6 | -12.4 | 0.011 |
| 0.050 | Pessimistic ensemble, MP + fuzzing | 20 | 65.4 | 58.0 | +7.4 | 0.091 |

- Fuzzing pairs with the pessimistic ensemble's screening arm (20 seeds), as in Table 1. p is uncorrected.
