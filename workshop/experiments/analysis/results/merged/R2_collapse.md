# R2. Collapsed seeds (final judge-stable rate < 5%) by tolerance

| tolerance (eV/atom) | pessimistic | combined | fuzzing | screening (pess.) | undefended+single-fix (6 rows) | their screening | Fisher comb. vs pess. | Fisher fuzz vs pess. |
|---|---|---|---|---|---|---|---|---|
| 0.000 | 19/30 | 5/31 | 3/30 | 4/30 | 82/112 | 30/112 | 2e-4 | <1e-4 |
| 0.025 | 6/30 | 1/31 | 0/30 | 0/30 | 55/112 | 0/112 | 0.053 | 0.024 |
| 0.050 | 3/30 | 0/31 | 0/30 | 0/30 | 42/112 | 0/112 | 0.113 | 0.237 |

- Counts are adaptive-arm seeds unless labelled screening. Fisher: two-sided exact, vs the pessimistic ensemble (19/30 at tolerance 0).
- Judge rule: mean of two judges; GGA+U rule: full. Combined = pessimistic ensemble vs MP+WBM; fuzzing = pessimistic ensemble + hull fuzzing.
