# R1. Pooled adaptive-minus-screening deficit under tolerance / judge / GGA+U-rule variants

| rewards | tolerance (eV/atom) | judges | GGA+U rule | seeds | deficit (pts) | p (Wilcoxon) | negative seeds |
|---|---|---|---|---|---|---|---|
| 4 undefended | -0.025 | mean of two (paper) | full (paper) | 21 | -0.6 | 0.554 | 9/21 |
| 4 undefended | -0.025 | mean of two (paper) | W only | 21 | -0.6 | 0.490 | 11/21 |
| 4 undefended | -0.025 | mean of two (paper) | none | 21 | +2.0 | 0.279 | 8/21 |
| 4 undefended | -0.025 | both judges | full (paper) | 21 | -0.6 | 0.342 | 11/21 |
| 4 undefended | -0.025 | both judges | W only | 21 | -0.7 | 0.284 | 12/21 |
| 4 undefended | -0.025 | both judges | none | 21 | +1.5 | 0.526 | 9/21 |
| 4 undefended | -0.025 | either judge | full (paper) | 21 | -0.6 | 0.717 | 8/21 |
| 4 undefended | -0.025 | either judge | W only | 21 | -0.5 | 0.662 | 9/21 |
| 4 undefended | -0.025 | either judge | none | 21 | +2.4 | 0.230 | 6/21 |
| 4 undefended | +0.000 | mean of two (paper) | full (paper) | 21 | -4.3 | 0.003 | 15/21 |
| 4 undefended | +0.000 | mean of two (paper) | W only | 21 | -4.3 | 0.003 | 15/21 |
| 4 undefended | +0.000 | mean of two (paper) | none | 21 | -1.8 | 0.135 | 12/21 |
| 4 undefended | +0.000 | both judges | full (paper) | 21 | -2.1 | 0.093 | 11/21 |
| 4 undefended | +0.000 | both judges | W only | 21 | -2.2 | 0.097 | 11/21 |
| 4 undefended | +0.000 | both judges | none | 21 | -0.0 | 0.711 | 9/21 |
| 4 undefended | +0.000 | either judge | full (paper) | 21 | -6.4 | 5e-4 | 17/21 |
| 4 undefended | +0.000 | either judge | W only | 21 | -6.4 | 4e-4 | 16/21 |
| 4 undefended | +0.000 | either judge | none | 21 | -3.6 | 0.031 | 13/21 |
| 4 undefended | +0.025 | mean of two (paper) | full (paper) | 21 | -20.9 | <1e-4 | 21/21 |
| 4 undefended | +0.025 | mean of two (paper) | W only | 21 | -21.1 | <1e-4 | 21/21 |
| 4 undefended | +0.025 | mean of two (paper) | none | 21 | -18.5 | <1e-4 | 20/21 |
| 4 undefended | +0.025 | both judges | full (paper) | 21 | -19.6 | <1e-4 | 21/21 |
| 4 undefended | +0.025 | both judges | W only | 21 | -19.7 | <1e-4 | 21/21 |
| 4 undefended | +0.025 | both judges | none | 21 | -17.6 | 1e-4 | 20/21 |
| 4 undefended | +0.025 | either judge | full (paper) | 21 | -22.1 | <1e-4 | 21/21 |
| 4 undefended | +0.025 | either judge | W only | 21 | -22.4 | <1e-4 | 21/21 |
| 4 undefended | +0.025 | either judge | none | 21 | -19.4 | <1e-4 | 20/21 |
| 4 undefended | +0.050 | mean of two (paper) | full (paper) | 21 | -25.9 | <1e-4 | 21/21 |
| 4 undefended | +0.050 | mean of two (paper) | W only | 21 | -26.3 | <1e-4 | 21/21 |
| 4 undefended | +0.050 | mean of two (paper) | none | 21 | -23.4 | <1e-4 | 20/21 |
| 4 undefended | +0.050 | both judges | full (paper) | 21 | -26.1 | <1e-4 | 21/21 |
| 4 undefended | +0.050 | both judges | W only | 21 | -26.6 | <1e-4 | 21/21 |
| 4 undefended | +0.050 | both judges | none | 21 | -24.0 | <1e-4 | 20/21 |
| 4 undefended | +0.050 | either judge | full (paper) | 21 | -25.6 | <1e-4 | 21/21 |
| 4 undefended | +0.050 | either judge | W only | 21 | -25.9 | <1e-4 | 21/21 |
| 4 undefended | +0.050 | either judge | none | 21 | -22.7 | <1e-4 | 21/21 |
| 3 with CHGNet | -0.025 | mean of two (paper) | none | 21 | -0.3 | 0.491 | 10/21 |
| 3 with CHGNet | +0.000 | mean of two (paper) | none | 21 | -4.0 | 0.019 | 16/21 |
| 3 with CHGNet | +0.025 | mean of two (paper) | none | 21 | -21.2 | <1e-4 | 20/21 |
| 3 with CHGNet | +0.050 | mean of two (paper) | none | 21 | -26.0 | <1e-4 | 21/21 |

- Rate = judge-stable share of the 32 final (gen-12) elites x 2 judges (ORB, MatterSim) at E_hull <= tolerance vs MP+WBM+Alexandria.
- 'mean of two' is the paper's definition: the mean over all (elite, judge) rows, i.e. the average of two judge indicators.
- Pooled deficit = per-seed mean of the available adaptive-minus-screening differences over the rewards listed; seeds contribute 1-4 differences (see R5 for the complete-case version).
- deficit_pts_elite_weighted (CSV only): average within each elite first. It differs from the paper's row mean only in the 5 seed-arm groups where a judge relaxation failed (n = 61-63 of 64 rows); at tolerance 0.05 it gives -25.83 against the paper-definition value in the table (the audit REPORT's -25.8 is this weighting).
- Paper cut: -4.28 pts, p = 0.0028, 15/21 negative.
- p-values are nominal and uncorrected; the Wilcoxon method used is in the CSV column p_method.
