# R2. Collapsed seeds (final judge-stable rate < 5%) by tolerance

| tolerance (eV/atom) | pessimistic | combined | fuzzing | screening (pess.) | undefended+single-fix (6 rows) | their screening | Fisher comb. vs pess. | Fisher fuzz vs pess. |
|---|---|---|---|---|---|---|---|---|
| 0.000 | 11/20 | 5/31 | 3/30 | 4/20 | 71/99 | 29/99 | 0.005 | 9e-4 |
| 0.025 | 3/20 | 1/31 | 0/30 | 0/20 | 49/99 | 0/99 | 0.287 | 0.058 |
| 0.050 | 1/20 | 0/31 | 0/30 | 0/20 | 38/99 | 0/99 | 0.392 | 0.400 |

- Counts are adaptive-arm seeds unless labelled screening. Fisher: two-sided exact, vs the pessimistic ensemble (11/20 at tolerance 0).
- Judge rule: mean of two judges; GGA+U rule: full. Combined = pessimistic ensemble vs MP+WBM; fuzzing = pessimistic ensemble + hull fuzzing.
