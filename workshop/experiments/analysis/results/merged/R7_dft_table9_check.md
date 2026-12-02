# R7c. Table 9 recomputed with these definitions (check)

| source | deep | marginal | rediscovered | median dE | elites with a relaxed job | deep, relaxed where available | marginal, relaxed where available | median dE, relaxed where available |
|---|---|---|---|---|---|---|---|---|
| Search, combined defense | 4: 1 / 1 / 1 | 4: 3 / 3 / 0 | 5/8 | +0.082 | 1/8 | 4: 1 / 1 / 0 | 4: 3 / 3 / 0 | +0.082 |
| Search, passive screening | 9: 7 / 7 / 3 | 3: 3 / 3 / 1 | 8/12 | +0.017 | 2/12 | 9: 6 / 6 / 1 | 3: 3 / 3 / 1 | +0.020 |
| RL, published | 0 | 2: 2 / 2 / 0 | 1/2 | +0.006 | 0/2 | 0 | 2: 2 / 2 / 0 | +0.006 |
| RL, defended (non-radioactive) | 2: 2 / 1 / 0 | 1: 1 / 1 / 0 | 2/3 | +0.014 | 0/8 | 2: 2 / 1 / 0 | 1: 1 / 1 / 0 | +0.014 |
| Search, hull fuzzing | 0 | 7: 7 / 7 / 2 | 5/7 | +0.002 | 0/7 | 0 | 7: 7 / 7 / 2 | +0.002 |

- Entries: n, then counts with dE <= 0.05 / <= 0.025 / <= 0. RL rows count unique formulas, as in the paper.
- The first four columns are the paper's (pre-relaxed dE). The '... relaxed where available' columns use each job's relaxed energy where one exists, so they change only when relaxations are merged in (E09/E10).
