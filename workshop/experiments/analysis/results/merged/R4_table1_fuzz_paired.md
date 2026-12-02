# R4. Table 1 with the fuzzing row on its paired seeds

| reward | seeds | adaptive | screening | delta [95% CI] | p_Holm | collapsed |
|---|---|---|---|---|---|---|
| MACE, MP | 20 | 2.7 | 8.4 | -5.7 [-9.3, -2.3] | 0.027 | 17/20 |
| CHGNet, MP | 20 | 4.7 | 9.8 | -5.1 [-9.0, -1.6] | 0.073 | 14/20 |
| Mean ensemble, MP | 11 | 5.0 | 10.9 | -6.0 [-11.9, +0.1] | 0.249 | 9/11 |
| Pessimistic ensemble, MP | 30 | 5.9 | 12.0 | -6.1 [-9.5, -2.6] | 0.022 | 19/30 |
| MACE, MP+WBM | 21 | 7.7 | 9.8 | -2.2 [-7.3, +3.6] | 0.339 | 13/21 |
| MACE, coverage gate | 10 | 0.3 | 8.8 | -8.4 [-11.1, -5.6] | 0.016 | 10/10 |
| Pessimistic ensemble, MP+WBM | 31 | 15.5 | 12.5 | +3.0 [-1.5, +8.6] | 0.357 | 5/31 |
| Pessimistic ensemble, MP + fuzzing | 30 | 16.3 | 12.0 | +4.3 [+0.2, +8.3] | 0.165 | 3/30 |

- Every row's adaptive and screening arms cover the same seeds.
- Delta: paired seed-bootstrap 95% CI (10,000 resamples, rng 0); p: paired Wilcoxon (method in CSV column p_method), Holm over the 8 rows.
