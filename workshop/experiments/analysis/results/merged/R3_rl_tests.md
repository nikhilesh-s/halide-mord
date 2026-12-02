# R3c. Pooled vs matched-seed Fisher tests (ordinary chemistry, epochs 40-59)

| comparison | scope | counts | rates (%) | p (Fisher) |
|---|---|---|---|---|
| defended vs published | pooled, all seeds | 16/611 vs 10/1035 | 2.6 vs 1.0 | 0.013 |
| defended vs published | matched seeds 42/43/44/45/46 | 16/611 vs 10/1035 | 2.6 vs 1.0 | 0.013 |
| defended+mask vs published+mask | pooled, all seeds | 34/1151 vs 32/1607 | 3.0 vs 2.0 | 0.129 |
| defended+mask vs published+mask | matched seeds 42/43/44/45/46 | 34/1151 vs 32/1607 | 3.0 vs 2.0 | 0.129 |
| defended+mask vs published | pooled, all seeds | 34/1151 vs 10/1035 | 3.0 vs 1.0 | 0.001 |
| defended+mask vs published | matched seeds 42/43/44/45/46 | 34/1151 vs 10/1035 | 3.0 vs 1.0 | 0.001 |
| published+mask vs published | pooled, all seeds | 32/1607 vs 10/1035 | 2.0 vs 1.0 | 0.054 |
| published+mask vs published | matched seeds 42/43/44/45/46 | 32/1607 vs 10/1035 | 2.0 vs 1.0 | 0.054 |

- Pooled-sample Fisher ignores seed clustering; with 2-3 seeds per arm no test can separate the arms.
