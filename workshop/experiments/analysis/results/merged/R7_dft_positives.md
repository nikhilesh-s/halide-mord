# R7b. DFT-consistent positives (dE <= 0.05 eV/atom) that are not rediscoveries

| formula | source | depth | elites | dE (eV/atom) | dE relaxed where available |
|---|---|---|---|---|---|
| Re2Br10 | Search, passive screening | deep | 1 | +0.014 | -- |
| Re2F6O2 | Search, passive screening | deep | 1 | -0.008 | -- |
| Bi2Zr6C4 | Search, passive screening | marginal | 1 | -0.013 | -- |
| Ca5TlHg6 | RL, published | marginal | 1 | +0.012 | -- |
| NaReBr6 | RL, defended (non-radioactive) | deep | 3 | +0.011 to +0.015 | -- |
| Cd2Zr6C4 | Search, hull fuzzing | marginal | 1 | -0.006 | -- |
| Ir2Sr2Si4 | Search, hull fuzzing | marginal | 1 | +0.021 | -- |

- 7 formulas from 9 elites (the paper says two, both from fuzzing).
- At the strict dE <= 0: Re2F6O2, Bi2Zr6C4, Cd2Zr6C4.
- dE is the pre-relaxed value used by Table 9 and defines the list. 'dE relaxed where available' uses every job's relaxed energy where one exists ('--' if none), so E09/E10 relaxations show up after a merge; an unrelaxed candidate against relaxed products biases it upward.
