# Audit: dftrl (common/dft_section.tex 162 rows, common/cfrl_section.tex 79 rows)

Scripts: SCRATCH/ledger_work/dftrl/{dft.py, gen.py, t9.py, an2.py, shap.py, rl1.py, rl2.py, j2.py}. Output: audit_dftrl.csv (241 rows, one per hardcoded.csv row).

## Counts by status
| status | rows |
|---|---|
| RECOMPUTED | 184 |
| NON-DATA | 40 |
| MATCHES-SOURCE | 3 |
| UNVERIFIABLE | 7 |
| MISMATCH | 5 |
| SCOPE | 2 |

Method. DFT: every Delta E, claimed E_hull, margin input and Table 9 count was rebuilt from the per-job QE JSON (workshop/dft/results_k2, results_k2_full, experiments/outputs/E09, E11) and workshop/dft/dft_plan.json, with the same layering as experiments/dft/reaction_energy.py (a relaxation that ends >0.01 eV/atom above its own SCF, Ni7W2, is dropped). The anion-correction claim was recomputed with pymatgen MP2020. The aligned-scale values of KF3 and SrF8N2 come from gen/figstate.pkl.gz column `true`. RL: Shapley table from workshop/cf/rl_review_samples.csv.gz (cf/rl_shapley.py logic), epoch-0 rate, seed-level Mann-Whitney and sample counts from the per-run eval CSVs (via rraudit/rl/E.pkl, counts match the raw files), offsets from cf/alex_mp_elem_offsets.json.

Everything in Table dftart (claimed E_hull, first-geometry and relaxed Delta E, 15 rows), Table dft (all 5 rows incl. n, pass counts, rediscovered fractions, medians), the positives list, the control, and Table cfshap reproduces after rounding. The dagger placement in Table dftart is also right: the 9 daggered rows are exactly the candidates with no coarse-k pre-relaxation JSON in workshop/dft/results (MLIP geometry), and Li3W8F, Sn2W6O2 and the four model rows have one.

## MISMATCH (all in Table dftextra, rounding only)
Recomputed from dft_plan.json (gold_vs_alex = judge E_hull at selection; Delta E with all finished relaxations) with ordinary round-half-even. None changes a pass/fail at 0.05 eV or any sentence.
- dft_section.tex:46 K2F6Se judge E_hull: printed -0.11, data -0.10461 -> -0.10.
- dft_section.tex:52 HgK2F6 judge E_hull: printed -0.07, data -0.06472 -> -0.06.
- dft_section.tex:48 RuTlF6 Delta E: printed -0.01, data -0.00454 -> -0.00.
- dft_section.tex:49 OsTl2F6 Delta E: printed -0.01, data -0.00494 -> -0.00.
- dft_section.tex:52 Na2TlF6 Delta E: printed +0.11, data +0.10499 -> +0.10 (borderline).
The printed cells look rounded away from zero for these five, while HgK2F6 Delta E (-0.00398, printed "-0.00") is rounded normally, so the table was probably hand-typed or built with mixed rounding. Fix by using -0.10, -0.06, -0.00, -0.00, +0.10 (or keep and state the rule).

## SCOPE
- cfrl_section.tex:1 "4 of 18{,}000 samples, all seed 45": the 4 events are confirmed (Ca6ScFe3Co2O9 epoch 1 in rl_def2_s45 and rl_def2m_s45; Ga2Ag5I4 epoch 5 in rl_def2m_s45; Pd2Pt9 epoch 46 in rl_orbm_s45; the first two from degenerate_samples.csv, the third from E07 job logs 31717129_2 and 31717130_3). But 18,000 = 3 runs x 60 epochs x 100, i.e. only the three runs that had an event. The patched copy with the guard ran 10 runs (seeds 45 and 46 in four arms, plus seed 44 of the two masked arms) = 60,000 samples. The sentence should say "in 3 of the 10 runs" or use 60,000. Also, job log 31716627_2 (rl_orbm_s45, first link) shows 3 more placeholder rows from RecursionError in the batch relaxation (KDyHf6CoCl18, UNi3H5, DyBe17Nb); that link failed and the run was resumed, so they may not be in the final run, but no csv exists for the orbm runs to confirm. "All seed 45" is correct.

## UNVERIFIABLE (published configuration, literature values)
Quoted from the CrystalFormer-RL paper (Cao and Wang, arXiv 2504.02367), recorded in workshop/cf/paper_section.md; the paper is not in the repo: base rate 44.7% (cfrl:1), published lr 1e-4 and batch 1000 (cfrl:7, three rows), steps 100--200 (cfrl:8), KL weight 0.1 (cfrl:9), threshold E_hull<0.1 (cfrl:10).

## Notes on rows marked RECOMPUTED that need a caveat
- Table dftart, Ni2W6O2 / Ni4V6O / Fe4Mo3F4 / Cr8Fe2F "relaxed" cells: no finished candidate relaxation exists in the repo (E10 produced only reaction_energies.csv with unrelaxed candidates; RESULTS.md Pending). The printed upper bounds (<= +0.82, +0.55) equal the first-geometry value with finished product relaxations (0.8233, 0.5501); the Cr8Fe2F bound 0.8389 likewise. The PENDING cells with \dftNiWub (0.32) sit outside this chunk's numbers.
- dft_section.tex:23 "lowered Delta E or left it unchanged": NbSr2TiH6 rises by 0.0008 eV/atom (0.2869 -> 0.2877, both print 0.29); no sign changes. Li3W8F drop 0.912.
- dft_section.tex:37 "within 0.05 eV of their products" for the six passing combined rows includes HgSc3N at -0.133 (that is dE <= 0.05, not |dE| <= 0.05).
- dft_section.tex:41 SrF8N2 "+0.23 on the aligned scale": ORB judge +0.2296, MatterSim judge +0.2244 (rounds to 0.22); KF3 +0.0536/+0.0529 -> +0.05.
- dft_section.tex:37 anion claim: Br4I2Se4 0.1630 + (-0.1573) = +0.0057; screening deep passes 7 of 9 with the correction, combined 1 of 4, as the macro says.
- cfrl_section.tex:1 epoch-0 53.8% [49.3, 58.1] is the published-reward arm (265/493, Wilson); the defended arm is 45.7%. The text does not name the arm.
- cfrl_section.tex:24 "about 490 samples per run": published and defended arms 489-498 per run, masked arms 465-480.
- cfrl_section.tex:13 8.4% / 24.7%: published and defended arm, J_ind2, threshold <= 0, all samples (radioactive and lanthanide included), epochs 40-59, seeds 42-44 (n=1478 and 1482); the judge does not exclude the radioactive chemistry the text goes on to discuss.
- NON-DATA rows include software labels (SSSP 1.3: not stored in sssp.json, only in dft/paper_section.md), seed ids, thresholds, formula subscripts (Re2Br10), epoch indices and our own RL settings (lr 1e-5, batch 100, 60 epochs; KL 0.1 rests on the default beta and the run folder names, since the command line does not pass it).
