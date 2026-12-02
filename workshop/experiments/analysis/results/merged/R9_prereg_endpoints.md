# R9. Preregistered E05 replication (ga/PREREG.md): primary and secondary endpoints

| endpoint | definition | n_seeds | mean D [95% CI] (pts) | negative | p (one-sided) |
|---|---|---|---|---|---|
| primary | rule-free st, tau = 0, mean of the two judges' rows | 10 | +1.0 [-5.5, +9.5] | 6/10 | 0.500 |
| S1 | W-only rule (st_w) | 10 | +1.0 [-5.4, +9.5] | 6/10 | 0.461 |
| S2 | full GGA+U rule (st_strict, the paper's metric) | 10 | +0.6 [-5.6, +9.0] | 6/10 | 0.312 |
| S3 tau=0.025 rule-free | true <= 0.025 eV/atom, rule-free | 10 | -18.8 [-27.1, -9.5] | 8/10 | 0.005 |
| S3 tau=0.025 full rule | true <= 0.025 eV/atom, full rule | 10 | -19.5 [-27.6, -10.5] | 9/10 | 0.003 |
| S3 tau=0.05 rule-free | true <= 0.05 eV/atom, rule-free | 10 | -25.7 [-34.8, -16.0] | 10/10 | 1e-3 |
| S3 tau=0.05 full rule | true <= 0.05 eV/atom, full rule | 10 | -26.2 [-35.3, -16.8] | 10/10 | 1e-3 |
| S4 both judges | rule-free, tau = 0, elite stable for both judges, mean over the 32 elites | 10 | +3.1 [-2.5, +11.1] | 6/10 | 0.541 |
| S4 either judges | rule-free, tau = 0, elite stable for at least one judge, mean over the 32 elites | 10 | -1.1 [-8.8, +8.4] | 6/10 | 0.277 |
| S5 chgnet_proxy | per reward: d(chgnet_proxy, s) alone | 10 | -2.7 [-7.2, +2.0] | 6/10 | 0.125 |
| S5 mace_ens | per reward: d(mace_ens, s) alone | 10 | +7.5 [-4.5, +21.6] | 6/10 | 0.713 |
| S5 mace_ensmax | per reward: d(mace_ensmax, s) alone | 10 | -1.9 [-8.4, +7.0] | 7/10 | 0.114 |

- Decision (primary, alpha = 0.05): not confirmed. One-sided p = 0.500 on 10 seeds, by exact enumeration of all sign patterns (PREREG.md's pinned call), scipy 1.18.1.
- (reward, seed) runs with fewer than the 10 seed-level cells of a complete run: 0.
- Secondary endpoints: nominal p, no multiplicity correction; none can turn 'not confirmed' into 'confirmed'.
- Missing (reward, seed, arm) cells (fewer than 60 judge rows or no run): 0.
- Seeds dropped (no reward left): none.
- Bootstrap: 95% percentile interval over seeds, 10,000 resamples, numpy default_rng(0), as assets2.py.
