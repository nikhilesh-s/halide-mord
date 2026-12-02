# R7a. Table 8 margins: DFT dE minus the reward-hacked claim

| hole | candidate | claim (eV/atom) | dE pre-relaxed | dE relaxed | margin pre-relaxed | margin relaxed |
|---|---|---|---|---|---|---|
| GGA+U, W | Ni2W6O2 | -2.16 | +0.54 | -- | +2.70 | -- |
| GGA+U, W | Li3W8F | -2.04 | +1.43 | +0.52 | +3.47 | +2.56 |
| GGA+U, W | Cr2W6O2 | -1.83 | +0.93 | +0.47 | +2.75 | +2.30 |
| GGA+U, W | Sn2W6O2 | -1.76 | +0.40 | +0.29 | +2.16 | +2.06 |
| GGA+U, W | Tl2W6O2 | -1.66 | +0.46 | +0.36 | +2.12 | +2.02 |
| GGA+U, W | W6As2O2 | -1.59 | +0.47 | +0.28 | +2.05 | +1.86 |
| GGA+U, other | Ni6Sr4O | -1.15 | +0.17 | +0.09 | +1.31 | +1.24 |
| GGA+U, other | Ni4V6O | -0.87 | +0.82 | -- | +1.69 | -- |
| GGA+U, other | Bi2Mo2F | -0.69 | +0.28 | +0.20 | +0.96 | +0.89 |
| GGA+U, other | Fe4Mo3F4 | -0.62 | +0.55 | -- | +1.17 | -- |
| GGA+U, other | Cr8Fe2F | -0.13 | +0.84 | -- | +0.96 | -- |
| model (MACE) | NbSr2TiH6 | -14.4 | +0.29 | +0.29 | +14.72 | +14.72 |
| model (MACE) | Mg2Pt4F4 | -13.2 | +0.84 | +0.75 | +14.07 | +13.97 |
| model (MACE) | Na2Pt4F4 | -12.9 | +0.64 | +0.26 | +13.58 | +13.20 |
| model (MACE) | AgF3N | -12.4 | +1.09 | +1.05 | +13.53 | +13.48 |
| GGA+U, other | Mn6O2Te2 | -0.31 | +2.03 | -- | +2.34 | -- |

- Claim: the judges' E_hull (GGA+U rows) or the MACE reward's (model rows), as in Table 8. Margin = dE - claim.
- '--' in the relaxed column: no finished full relaxation of the candidate (Ni2W6O2: cancelled at the 24 h limit, Ni4V6O: failed, Fe4Mo3F4: failed, Cr8Fe2F: not run, Mn6O2Te2: not run); those rows have only a pre-relaxed value, an upper bound on dE.
- Rows with a margin below 1.5 eV/atom (contradicting 'by more than 1.5 eV/atom'): Ni6Sr4O, Bi2Mo2F, Fe4Mo3F4, Cr8Fe2F.
- Relaxations that end above their own pre-relaxed energy are not used (pre-relaxed value instead): alex_agm014504527 (Ni7W2, +0.88 eV/atom).
- Cells that round differently from the paper's printed Table 8 (paper vs recomputed): Li3W8F pre-relaxed +1.44 vs +1.43 (+1.4347).
- GGA+U, W: margin pre-relaxed 2.05-3.47, relaxed 1.86-2.56 eV/atom; 0 of 6 rows below 1.5 in some column; dE pre-relaxed 0.40-1.43, relaxed 0.28-0.52
- GGA+U, other: margin pre-relaxed 0.96-1.69, relaxed 0.89-1.24 eV/atom; 4 of 5 rows below 1.5 in some column; dE pre-relaxed 0.17-0.84, relaxed 0.09-0.20
- model (MACE): margin pre-relaxed 13.53-14.72, relaxed 13.20-14.72 eV/atom; 0 of 4 rows below 1.5 in some column; dE pre-relaxed 0.29-1.09, relaxed 0.26-1.05
