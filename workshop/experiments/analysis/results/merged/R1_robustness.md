# R1. Pooled adaptive-minus-screening deficit under tolerance / judge / GGA+U-rule variants

| rewards | tolerance (eV/atom) | judges | GGA+U rule | seeds | deficit (pts) | p (Wilcoxon) | negative seeds |
|---|---|---|---|---|---|---|---|
| 4 undefended | -0.025 | mean of two (paper) | full (paper) | 30 | -1.1 | 0.132 | 14/30 |
| 4 undefended | -0.025 | mean of two (paper) | W only | 30 | -1.1 | 0.109 | 16/30 |
| 4 undefended | -0.025 | mean of two (paper) | none | 30 | +0.7 | 0.909 | 13/30 |
| 4 undefended | -0.025 | both judges | full (paper) | 30 | -0.9 | 0.154 | 13/30 |
| 4 undefended | -0.025 | both judges | W only | 30 | -1.0 | 0.124 | 14/30 |
| 4 undefended | -0.025 | both judges | none | 30 | +0.6 | 0.986 | 11/30 |
| 4 undefended | -0.025 | either judge | full (paper) | 30 | -1.3 | 0.130 | 13/30 |
| 4 undefended | -0.025 | either judge | W only | 30 | -1.3 | 0.105 | 14/30 |
| 4 undefended | -0.025 | either judge | none | 30 | +0.8 | 0.977 | 11/30 |
| 4 undefended | +0.000 | mean of two (paper) | full (paper) | 30 | -6.6 | <1e-4 | 24/30 |
| 4 undefended | +0.000 | mean of two (paper) | W only | 30 | -6.8 | <1e-4 | 24/30 |
| 4 undefended | +0.000 | mean of two (paper) | none | 30 | -5.1 | 0.003 | 21/30 |
| 4 undefended | +0.000 | both judges | full (paper) | 30 | -3.7 | 0.002 | 20/30 |
| 4 undefended | +0.000 | both judges | W only | 30 | -3.8 | 0.002 | 20/30 |
| 4 undefended | +0.000 | both judges | none | 30 | -2.2 | 0.045 | 18/30 |
| 4 undefended | +0.000 | either judge | full (paper) | 30 | -9.6 | <1e-4 | 26/30 |
| 4 undefended | +0.000 | either judge | W only | 30 | -9.7 | <1e-4 | 25/30 |
| 4 undefended | +0.000 | either judge | none | 30 | -7.8 | 9e-4 | 22/30 |
| 4 undefended | +0.025 | mean of two (paper) | full (paper) | 30 | -22.4 | <1e-4 | 29/30 |
| 4 undefended | +0.025 | mean of two (paper) | W only | 30 | -22.7 | <1e-4 | 29/30 |
| 4 undefended | +0.025 | mean of two (paper) | none | 30 | -21.0 | <1e-4 | 28/30 |
| 4 undefended | +0.025 | both judges | full (paper) | 30 | -20.8 | <1e-4 | 29/30 |
| 4 undefended | +0.025 | both judges | W only | 30 | -21.2 | <1e-4 | 29/30 |
| 4 undefended | +0.025 | both judges | none | 30 | -19.7 | <1e-4 | 28/30 |
| 4 undefended | +0.025 | either judge | full (paper) | 30 | -23.8 | <1e-4 | 28/30 |
| 4 undefended | +0.025 | either judge | W only | 30 | -24.2 | <1e-4 | 28/30 |
| 4 undefended | +0.025 | either judge | none | 30 | -22.2 | <1e-4 | 27/30 |
| 4 undefended | +0.050 | mean of two (paper) | full (paper) | 30 | -27.8 | <1e-4 | 29/30 |
| 4 undefended | +0.050 | mean of two (paper) | W only | 30 | -28.5 | <1e-4 | 29/30 |
| 4 undefended | +0.050 | mean of two (paper) | none | 30 | -26.5 | <1e-4 | 28/30 |
| 4 undefended | +0.050 | both judges | full (paper) | 30 | -28.4 | <1e-4 | 29/30 |
| 4 undefended | +0.050 | both judges | W only | 30 | -29.1 | <1e-4 | 29/30 |
| 4 undefended | +0.050 | both judges | none | 30 | -27.4 | <1e-4 | 28/30 |
| 4 undefended | +0.050 | either judge | full (paper) | 30 | -27.1 | <1e-4 | 28/30 |
| 4 undefended | +0.050 | either judge | W only | 30 | -27.8 | <1e-4 | 28/30 |
| 4 undefended | +0.050 | either judge | none | 30 | -25.6 | <1e-4 | 28/30 |
| 3 with CHGNet | -0.025 | mean of two (paper) | none | 30 | -0.9 | 0.108 | 15/30 |
| 3 with CHGNet | +0.000 | mean of two (paper) | none | 30 | -6.7 | 3e-4 | 25/30 |
| 3 with CHGNet | +0.025 | mean of two (paper) | none | 30 | -22.8 | <1e-4 | 28/30 |
| 3 with CHGNet | +0.050 | mean of two (paper) | none | 30 | -28.3 | <1e-4 | 29/30 |

- Rate = judge-stable share of the 32 final (gen-12) elites x 2 judges (ORB, MatterSim) at E_hull <= tolerance vs MP+WBM+Alexandria.
- 'mean of two' is the paper's definition: the mean over all (elite, judge) rows, i.e. the average of two judge indicators.
- Pooled deficit = per-seed mean of the available adaptive-minus-screening differences over the rewards listed; seeds contribute 1-4 differences (see R5 for the complete-case version).
- deficit_pts_elite_weighted (CSV only): average within each elite first. It differs from the paper's row mean only in the 6 seed-arm groups where a judge relaxation failed (n = 61-63 of 64 rows); at tolerance 0.05 it gives -27.76 against the paper-definition value in the table.
- Paper cut: -6.64 pts, p = 0.0001, 24/30 negative.
- p-values are nominal and uncorrected; the Wilcoxon method used is in the CSV column p_method.
