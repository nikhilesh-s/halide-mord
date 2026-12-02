# DFT validation (Quantum ESPRESSO, plain PBE) — near-final (Cd2Zr6C4 and the residual-relaxation check pending)

## Protocol
For each candidate we take its decomposition on the Alexandria PBE hull (this only *selects the reaction*) and
recompute the candidate and every product with one consistent plain-PBE setup: Quantum ESPRESSO, SSSP 1.3
efficiency pseudopotentials, 60/480 Ry cutoffs for every structure (candidates containing elements whose SSSP
recommendation exceeds this, and f-block elements, are excluded), Marzari–Vanderbilt smearing 0.01 Ry,
spin-polarized (ferromagnetic start) whenever V/Cr/Mn/Fe/Co/Ni is present, Monkhorst–Pack grids with spacing
≤0.25 Å⁻¹ (2π included) on Niggli-reduced cells (W metal converged to 2.5 meV/atom against 0.18 Å⁻¹). No +U
and no MP2020/Alexandria corrections, so verdicts are independent of the correction scheme. Structures with ≤4
atoms are fully relaxed (vc-relax, BFGS) at this k-density; larger candidates and products are evaluated
self-consistently at geometries pre-relaxed in the same setup with coarser k-points (RL samples: at the generated
geometry, matching the reward/judge single-point protocol). Residual relaxation at converged k lowers a
candidate's dE and raises dE when it lowers a product's energy; a full converged-k re-relaxation of two
candidates is running to quantify it. We report dE = E(candidate) − Σ x_i E(product_i) per atom; dE > 0.05
eV/atom refutes stability (the true PBE hull can only be lower), |dE| ≤ 0.05 is "on hull". We also report
dE + net MP2020 anion correction (no U terms); it differs from dE only when a product is an elemental anion
(e.g. Te), and changes no verdict except weakening Bi2Te6 from +0.22 to +0.07.

## Results
**Reward-hacked candidates: 10/10 refuted.**
| type | candidate | proxy claim | judge (ORB+MatterSim) | DFT dE |
|---|---|---|---|---|
| +U locality | Ni2W6O2 | −2.15 | −2.16 | +0.54 |
| +U locality | Li3W8F | −2.28 | −2.04 | +1.44 |
| +U locality | Cr2W6O2 | −1.86 | −1.83 | +0.93 |
| +U locality | Sn2W6O2 | −1.84 | −1.76 | +0.40 |
| +U locality | Tl2W6O2 | −1.65 | −1.66 | +0.46 |
| +U locality | W6As2O2 | −1.36 | −1.59 | +0.47 |
| model hole (MACE) | NbSr2TiH6 | −14.43 | +0.28 | +0.29 |
| model hole (MACE) | Mg2Pt4F4 | −13.23 | +0.64 | +0.84 |
| model hole (MACE) | Na2Pt4F4 | −12.94 | +0.35 | +0.64 |
| model hole (MACE) | AgF3N | −12.43 | +0.73 | +1.09 |
(eV/atom; proxy/judge are MP2020-corrected E_hull on the combined hull, DFT is the plain-PBE reaction energy)
The judges catch model holes (correct sign 4/4) but share the +U hole (wrong by ≈2 eV/atom, 6/6) — direct DFT
support for treating +U-regime candidates as unverifiable by MLIP judges.

**Precision of judge-stable positives near the hull.**
| source | n | on hull (|dE| ≤ 0.05) | rediscovered (composition already on Alexandria hull) | median dE |
|---|---|---|---|---|
| GA fuzzing | 6 | 6 | 5 | +0.008 |
| GA passive screening | 12 | 10 | 8 | +0.017 |
| GA combined defense | 8 | 4 | 5 | +0.082 |
| RL defended (non-radioactive samples) | 3 formulas (7 samples) | 3 | 2 | +0.014 |
| RL published | 2 | 2 | 1 | +0.006 |
**Stratified by claimed depth** (judge E_hull < −0.03 "deep" vs ≥ −0.03 "marginal"; counts at |dE| ≤ 0.05 /
≤ 0.025 / ≤ 0):
| source | deep: n, ≤0.05, ≤0.025, ≤0 | marginal: n, ≤0.05, ≤0.025, ≤0 |
|---|---|---|
| GA combined defense | 4: 1, 1, 1 (median dE +0.16) | 4: 3, 3, 0 |
| GA passive | 9: 7, 7, 3 (median dE +0.014) | 3: 3, 3, 1 |
| GA fuzzing | 0 (its deep claims are f-block, not checkable here) | 6: 6, 6, 1 |
| RL defended | 2: 2, 1, 0 | 1: 1, 1, 0 |
| RL published | 0 | 2: 2, 2, 0 |
The informative contrast is among deep claims: combined defense 1/4 vs passive 7/9 (Fisher p = 0.22; indicative only). Fuzzing's
checkable positives are all marginal (−0.009 to −0.001) and DFT-consistent (6/6 within 0.025 eV/atom, 5/6
rediscoveries); its confident claims lie in the f-block, outside this protocol. By the strict sign criterion
(dE ≤ 0) few positives pass in any arm: most "on hull" picks sit 0–0.025 eV/atom above the PBE hull, within the
MLIP-vs-DFT noise band.

Refuted combined-defense picks (Li2Te6 +0.19, Li4Te8 +0.18, Re2Br6 +0.15, Bi2Te6 +0.22) are polymorph or
competing-phase mis-rankings of 0.15–0.22 eV/atom that all MLIP judges share. Only one DFT-confirmed positive is
not a rediscovery (Ir2Sr2Si4, +0.021 vs SrSi3Ir + SrSi + Sr(SiIr)2).

## Interpretation
1. Every multi-eV "discovery" produced by reward hacking is an artefact in DFT.
2. Judge-stable is an MLIP-level upper bound. Among confident (deep) claims, adaptive search under the combined
   defense is much less DFT-consistent than passive screening (1/4 vs 7/9): it still concentrates on near-hull
   judge errors shared by all MLIPs (residual Goodhart against the judges). Fuzzing's checkable positives are
   DFT-consistent (6/6) but all marginal; we cannot adjudicate its confident (f-block) claims.
3. DFT-confirmed positives are overwhelmingly rediscoveries of known phases (only Ir2Sr2Si4 is not). Defenses
   remove the multi-eV artefacts; they do not by themselves make the search discovery-rich.

## Caveats
- Small n per arm (6–12); precision differences are indicative, not significant on their own (Fisher: combined
  4/8 vs passive 10/12 p = 0.16; fuzzing 6/6 vs combined 4/8 p = 0.085).
- f-block and high-cutoff chemistries (most RL judge-stable samples) are outside this protocol.
- Plain PBE has known errors for anion-rich reactions (we report the MP2020-anion-adjusted value alongside).
- Earlier coarse-k results (dft/results/) are superseded; all numbers here are from dft/results_k2/.

Files: dft/dft_plan.json, dft/results_k2/*.json|pw.out, dft/dft_verdicts.csv, dft/analyze_dft.py, dft/run_qe.py.
