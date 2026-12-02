# R5. Pooled undefended deficit: available case vs complete case

| version | n | deficit (pts) | p (Wilcoxon) | negative seeds |
|---|---|---|---|---|
| available case (paper) | 21 | -4.3 | 0.003 | 15/21 |
| complete case | 10 | -6.0 | 0.002 | 10/10 |

- Available case averages the 1-4 paired differences a seed has (assets2.py:219); complete case keeps seeds with all four undefended rewards (MACE, CHGNet, mean ensemble, pessimistic ensemble).
- Seeds missing below each Table 1 row's highest seed: MACE, MP: 7; Mean ensemble, MP: 7; Pessimistic ensemble, MP: 7; MACE, MP+WBM: 7; Pessimistic ensemble, MP + fuzzing: 7,21,22,23,24,25,26,27,28,29.
- Seed 7 has no 12-generation run for MACE, MP, Mean ensemble, MP, Pessimistic ensemble, MP, MACE, MP+WBM: the repo holds only legacy 30-generation logs (expB_*_s7.jsonl.gz, no gen-12 snapshot), so it drops out of those rows.
