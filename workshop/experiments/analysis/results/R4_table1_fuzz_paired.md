# R4. Table 1 with the fuzzing row on its paired seeds

| reward | seeds | adaptive | screening | delta [95% CI] | p_Holm | collapsed |
|---|---|---|---|---|---|---|
| MACE, MP | 19 | 2.8 | 8.5 | -5.7 [-9.5, -2.2] | 0.042 | 16/19 |
| CHGNet, MP | 20 | 4.7 | 9.8 | -5.1 [-9.0, -1.6] | 0.087 | 14/20 |
| Mean ensemble, MP | 10 | 5.5 | 10.9 | -5.5 [-11.9, +1.1] | 0.479 | 8/10 |
| Pessimistic ensemble, MP | 20 | 7.3 | 10.3 | -3.0 [-7.2, +1.2] | 0.479 | 11/20 |
| MACE, MP+WBM | 20 | 8.0 | 9.5 | -1.5 [-6.6, +4.6] | 0.531 | 12/20 |
| MACE, coverage gate | 10 | 0.3 | 8.8 | -8.4 [-11.1, -5.6] | 0.016 | 10/10 |
| Pessimistic ensemble, MP+WBM | 31 | 15.5 | 12.5 | +3.0 [-1.5, +8.6] | 0.531 | 5/31 |
| Pessimistic ensemble, MP + fuzzing | 20 of 30* | 17.2 | 10.3 | +6.9 [+2.1, +11.8] | 0.087 | 1/20 (3/30 all runs) |

- *Pessimistic ensemble, MP + fuzzing: 30 adaptive runs, of which 20 have a screening partner (mace_ensmax passive). Every column of this row uses those 20 seeds: adaptive 17.2, against 16.3 over all 30 runs (the value the paper printed, so its delta did not equal adaptive minus screening).
- Every other row's adaptive and screening arms cover the same seeds.
- Delta: paired seed-bootstrap 95% CI (10,000 resamples, rng 0); p: paired Wilcoxon (method in CSV column p_method), Holm over the 8 rows.
