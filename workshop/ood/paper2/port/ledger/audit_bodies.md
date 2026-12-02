# Ledger audit, chunk "bodies"

Scope: hardcoded.csv rows outside testbed.tex, dft_section.tex and cfrl_section.tex (295 rows; 251 after merging repeated identical numbers per line, "xN" in the note) and every number in the submitted-abstract blocks of abstracts/ABSTRACTS.md (119 rows). Output: audit_bodies.csv (370 rows).

## Counts

| status | rows |
|---|---|
| RECOMPUTED | 161 |
| NON-DATA | 200 |
| MATCHES-SOURCE | 2 |
| SCOPE | 1 |
| UNVERIFIABLE | 6 |
| MISMATCH | 0 |

Most hardcoded body numbers are settings (mu=96, lambda=192, 12 generations, 32 elites, tolerances, seed IDs, 5% collapse threshold, list labels), sourced to ood/expB.py:15-18 or PREREG.md.

## How the abstract numbers were recomputed

- R1/R2/R8/R9: re-ran experiments/analysis/merge_new.py on the original (commit 2f19fb7) figstate/seed-level snapshot plus experiments/outputs (E01-E08, E05 for R9) in a scratch tree. Output matches the committed merged/ R1, R2, R3, R5-R9 CSVs, except the last float digit in R1, R2-deltas, R4 and R5c.
- Depth (0.57-0.69 vs 0.15-0.16, 60/61, fresh 27/30), Shapley shares (57, 92, 24), n_eval, peak generations, collapse counts, seed-3 outlier, fuzz_g30 per-seed declines: computed from gen/figstate.pkl.gz (R, S) and outputs/E04/E05 rows2.
- E12 ranges, -4.44 eV per W atom (slope of corr_pa*natoms vs n_M = -4.438), 252 cell-potential pairs, 108/128 atoms: outputs/E12/locality_uncorrected.csv.
- RL (20.3% vs 2.3%, 15.0 vs 1.4 at epoch 0, 12 of 19 hits, 19/476, seed 44 = 9 of 16): eval_rl.csv.gz of cf/ plus outputs/E06-E08. 20.3486% rounds to 20.3.
- DFT: R7 margins and positives (reproduced from workshop/dft json by r7_dft.py); Pt4Sb8 vs relaxed PtSb2 2.8e-6 eV/atom from outputs/E09/reaction_energies.csv.
- Preregistration facts: 11 secondary tests = S1 (1) + S2 (1) + S3 (4) + S4 (2) + S5 (3), S6 descriptive; 6 families; Bonferroni 0.05/11 = 0.004545 so rule-free 0.025 (p=0.004883) fails and the other three (0.00293, 0.00098, 0.00098) pass; four distinct code heads in outputs/E05/provenance.

## SCOPE

- ABSTRACTS.md:42 (MRS, "87 of 91 paired runs"): the count is right (60/61 original seeds + 27/30 fresh) but the sentence "(original seeds; deeper in 87 of 91 paired runs with fresh seeds)" can be read as fresh seeds only (27/30). Suggested wording: "in 87 of 91 paired runs on original and fresh seeds". The other five abstracts give 87 of 91 without a seed label and are fine.

## UNVERIFIABLE (process claims, not data)

- Seeds 11-20 of the combined defense run twice, later run kept (common/app/urule.tex:11, venues/aes/body.tex:62, venues/lifelong/body.tex:45): the first run is not in the repo, so the duplication (and combDupDiff/combDupColl) cannot be rechecked from data.
- Positive tolerances "chosen after seeing seeds 0-20" (venues/aes/body.tex:42, venues/fsml/body.tex:29 and :38): analysis-history statement; no dated record in the repo.

## Other observations (no change needed)

- No MISMATCH found. All checked body claims hold: "100% in every row" (claim=1.0 at gen 12 for every adaptive row), "peaks at generation 2 or 4" (all four undefended rewards peak at 4, coverage gate at 2; with the rule-free st, MACE peaks at 12, but the paper metric is st_strict), 2.6x budget (2.606), 2,352 and 2,496 evaluations (= mu + 12*192), pressure.tex "5 for fuzzing", loc.tex 128/108/252 and "six shown", rlfig 12 of 19 hits, rlmask "about 100 samples" (mean 94.4, range 67-100), fuzzing 30-generation declines (all five seeds 0-4 decline; of seeds 5-9 three decline, two unchanged), seed 3 = 78.1% in both combined defense and 8-competitor fuzzing, learning rate and batch 10x below published (cf/paper_section.md:14 vs cf/rl.sh:11).
- "257k" WBM entries is a literature dataset size (labelled NON-DATA); the reference-hull files are not in the repo.
- Psi-k says "four more are unrelaxed": Ni2W6O2, Ni4V6O, Fe4Mo3F4, Cr8Fe2F (Mn6O2Te2, pre +2.03, unreliable, is not counted); consistent with the other abstracts.
- ICMCTF "13 to 14 eV/atom" (Pt fluorides and a hydride: 12.9, 13.2, 14.4) versus MRS "12 to 14" (adds Ag-N-F, 12.4): both consistent with their stated subsets.
- MatterSim uncorrected range uses only the five converged most-dilute cells (+0.68 to +0.86); V128, Fe128, W128 (0.60, 1.16, 1.15) are unconverged and excluded, as the abstracts state.
