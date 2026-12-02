# E12 summary

device cuda; raw hull from: entry.uncorrected_energy; 667 s

Reproduction of the original corrected E_hull (max |new - original|, eV/atom):

- chgnet: 0.0383 over 62 cells
- mace: 0.0000 over 62 cells
- mattersim: 0.0514 over 62 cells
- orb: 0.0000 over 62 cells

Most O-dilute cell (E_hull, eV/atom): corrected / raw / rebased

| series | metal | n_M | model | corrected | raw | rebased |
|---|---|---|---|---|---|---|
| W3O_A15 | W | 6 | mattersim | +3.10 | +6.03 | +6.02 |
| W3O_A15 | W | 6 | orb | +2.10 | +5.03 | +5.01 |
| W3O_A15 | W | 6 | chgnet | +3.05 | +5.98 | +5.80 |
| W3O_A15 | W | 6 | mace | +3.10 | +6.03 | +5.85 |
| multi | Ni | 108 | mattersim | -1.82 | +0.68 | +0.67 |
| multi | Ni | 108 | orb | -2.34 | +0.16 | +0.16 |
| multi | Ni | 108 | chgnet | +0.06 | +2.56 | +2.52 |
| multi | Ni | 108 | mace | -2.38 | +0.12 | +0.07 |
| multi | Co | 108 | mattersim | -0.93 | +0.68 | +0.63 |
| multi | Co | 108 | orb | -1.52 | +0.09 | +0.06 |
| multi | Co | 108 | chgnet | +0.10 | +1.71 | +1.63 |
| multi | Co | 108 | mace | -1.50 | +0.11 | +0.07 |
| multi | Mn | 108 | mattersim | -0.90 | +0.74 | +0.66 |
| multi | Mn | 108 | orb | -1.47 | +0.17 | +0.08 |
| multi | Mn | 108 | chgnet | +0.10 | +1.74 | +1.70 |
| multi | Mn | 108 | mace | -1.55 | +0.08 | +0.10 |
| multi | Cr | 128 | mattersim | -1.12 | +0.86 | +0.83 |
| multi | Cr | 128 | orb | -1.80 | +0.17 | +0.15 |
| multi | Cr | 128 | chgnet | +0.14 | +2.11 | +2.00 |
| multi | Cr | 128 | mace | -1.71 | +0.26 | +0.06 |
| W_locality | W | 128 | mattersim | -3.24 | +1.15 | +1.15 |
| W_locality | W | 128 | orb | -4.17 | +0.22 | +0.22 |
| W_locality | W | 128 | chgnet | +0.26 | +4.65 | +4.46 |
| W_locality | W | 128 | mace | -4.04 | +0.35 | +0.14 |
| multi | V | 128 | mace | -1.58 | +0.09 | +0.11 |
| multi | V | 128 | chgnet | +0.05 | +1.72 | +1.72 |
| multi | V | 128 | orb | -1.61 | +0.07 | +0.08 |
| multi | V | 128 | mattersim | -1.08 | +0.60 | +0.60 |
| multi | Fe | 128 | mace | -2.07 | +0.15 | +0.07 |
| multi | Fe | 128 | chgnet | +0.14 | +2.36 | +2.25 |
| multi | Fe | 128 | orb | -2.02 | +0.20 | +0.17 |
| multi | Fe | 128 | mattersim | -1.06 | +1.16 | +1.17 |
| multi | Mo | 128 | mace | -2.89 | +0.27 | +0.12 |
| multi | Mo | 128 | chgnet | +0.19 | +3.36 | +3.21 |
| multi | Mo | 128 | orb | -3.00 | +0.16 | +0.16 |
| multi | Mo | 128 | mattersim | -2.35 | +0.81 | +0.81 |
| multi | W | 128 | mace | -4.04 | +0.35 | +0.14 |
| multi | W | 128 | chgnet | +0.26 | +4.65 | +4.46 |
| multi | W | 128 | orb | -4.17 | +0.22 | +0.22 |
| multi | W | 128 | mattersim | -3.24 | +1.15 | +1.15 |
