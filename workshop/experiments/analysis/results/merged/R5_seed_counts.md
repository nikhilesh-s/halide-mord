# R5c. Seeds per GA configuration (final generation 12)

| run | adaptive seeds | screening seeds | paired seeds | missing from 0..max |
|---|---|---|---|---|
| mace_proxy | 20 | 20 | 20 | - |
| chgnet_proxy | 20 | 20 | 20 | - |
| mace_ens | 11 | 11 | 11 | - |
| mace_ensmax | 30 | 30 | 30 | - |
| mace_proxy_refwbm | 21 | 21 | 21 | - |
| mace_proxy_cov10 | 10 | 10 | 10 | - |
| mace_ensmax_refwbm | 31 | 31 | 31 | - |
| fuzz | 30 | 30 | 30 | - |
| fuzz_B48 | 10 | 30 | 10 | 10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29 |
| fuzz_B8 | 10 | 30 | 10 | 10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29 |
| fuzz_g30 | 10 | 30 | 10 | 10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29 |
| fuzz_pop192 | 5 | 30 | 5 | 5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29 |
| fuzz_pop48 | 5 | 30 | 5 | 5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29 |
| fuzz_rand | 10 | 30 | 10 | 10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29 |
| mace_ensmax_cm | 10 | 10 | 10 | - |
| mace_ensmax_drift | 10 | 30 | 10 | 10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29 |
| mace_ensmax_g30 | 10 | 10 | 10 | - |
| mace_ensmax_pop192 | 10 | 10 | 10 | - |
| mace_ensmax_pop48 | 10 | 10 | 10 | - |
| mace_ensmax_refwbm_g30 | 10 | 10 | 10 | - |
| mace_ensmax_refwbm_pop192 | 10 | 10 | 10 | - |
| mace_ensmax_refwbm_pop48 | 10 | 10 | 10 | - |
| mace_proxy_drift | 10 | 20 | 10 | 10,11,12,13,14,15,16,17,18,19 |
| mace_proxy_g30 | 5 | 5 | 5 | - |

- Fuzzing, drift and fuzz-variant runs pair with mace_ensmax passive (or mace_proxy passive for mace_proxy_drift), as in assets2.py.
