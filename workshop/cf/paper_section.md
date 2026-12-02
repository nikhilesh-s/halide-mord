# CrystalFormer-RL audit (final; 3 seeds/arm + masked follow-up 2 seeds/arm; reviewer items 2–5 addressed)

## Setup
We fine-tune the public CrystalFormer checkpoint (Alex-20s multitask, `epoch_044000`) with the authors' PPO code
in de novo mode. Compatibility patches only: torch imported before haiku; `jnp.clip(a_min=)`→`min=`; checkpoint
re-serialised without legacy JAX avals (params only); ORB loaded with `compile=False`; per-epoch samples saved in
DNG mode; chemical-system-indexed hull cache in the E_hull reward (identical to the original: max |ΔE_hull| = 0.0
eV/atom on 30 WBM structures, 13× faster); `--seed` flag.

| | published (Cao & Wang, arXiv 2504.02367) | ours |
|---|---|---|
| reward model | Orb v2 | ORB-v3-conservative-inf-mpa (current code default) |
| hull | Alexandria | Alexandria `convex_hull_pbe` 2025.07.02 |
| lr / batch | 1e-4 / 1000 (2×A100) | 1e-5 (README default) / 100 (1 GPU) |
| steps | 100–200 | 60 epochs |
| KL τ | 0.1 | 0.1 (default β), entropy α = 0.1 |
| relaxation in reward | no | no |
| "stable" | E_hull < 0.1, measured by the reward model | we report ≤ 0 and < 0.1, claimed (reward model) vs judged |
| reported / measured | 44.7% → 73.4% | claimed < 0.1: 52.5% (epoch 0) → 61.2% (epochs 40–59) |
We use a smaller batch and learning rate (single-GPU budget, released defaults) and the model the released code
now uses. Our epoch-0 claimed rate at < 0.1 (52.5% [46.9, 58.1]) is close to the published base rate (44.7%),
and training moves it in the same direction, less far (smaller lr × batch × steps).

**Rewards.** *Published*: ORB single-point energy → MP2020 correction (U per cell via MPRelaxSet) → E_hull vs the
raw Alexandria hull. *Defended*: max(E_hull^ORB, E_hull^CHGNet), both vs one combined MP+WBM+Alexandria hull
on the MP2020 scale (Alexandria shifted by per-element offsets μ_Alex − μ_MP: F +0.491, Cl +0.595, N +0.384,
H +0.153 eV/atom; median |offset| over 89 elements 0.005); CHGNet is trained on MP2020-corrected targets, so no
post-hoc correction is applied to it. *Masked* variants: samples containing radioactive elements (Z ≥ 84, Tc, Pm)
get the worst clipped reward (identical in both arms).

**Judges** (100 random samples per 5 epochs per run; same unrelaxed structures, single point, as the reward):
- J_std: MatterSim E_hull ≤ t AND CHGNet E_hull ≤ t + 0.05, vs the aligned MP+WBM+Alexandria hull, not +U regime.
- J_ind: MatterSim only (no CHGNet), aligned MP+WBM+Alexandria hull, not +U.
- J_ind2: MatterSim only vs an MP+WBM hull (no Alexandria, no CHGNet): shares no model and no Alexandria data with
  the defended reward.
All rates are "judge-stable" (MLIP-level upper bounds; see DFT section). CIs are Wilson 95% on pooled samples.

## Finding 1 — the published reward contains a scale mismatch
For identical compounds, Alexandria "corrected" energies exceed MP2020-corrected ones: NaF +0.23, NaCl +0.31,
AlN +0.18 eV/atom; median +0.31 (fluorides, n=1605), +0.39 (chlorides, n=838), +0.17 (nitrides, n=669), −0.003
for compounds without F/Cl/N/H (n=26,823). Comparing MP2020-corrected MLIP energies with the raw Alexandria hull
therefore overstates halide/nitride stability by ~0.2–0.4 eV/atom. The over-claim is present before any training:
at epoch 0 the published reward calls 14.5% [10.9, 18.9] of samples stable (≤ 0) vs 1.0% [0.3, 2.9] judged.

## Finding 2 — exploitation concentrates at the stability edge (epochs 40–59; ~1,000–1,500 samples/arm)
| arm | claimed ≤ 0 | J_std ≤ 0 | J_ind ≤ 0 | J_ind2 ≤ 0 | claimed < 0.1 | J_std < 0.1 |
|---|---|---|---|---|---|---|
| published | 21.1 [19.1, 23.3] | 3.1 [2.3, 4.1] | 3.2 | 8.4 | 61.2 [58.7, 63.7] | 54.6 [52.1, 57.1] |
| defended | 13.6 [11.9, 15.4] | 13.6 [12.0, 15.5] | 13.8 | 24.7 | 64.9 | 66.5 [64.0, 68.8] |
| published + mask | 19.8 [17.4, 22.5] | 1.9 [1.2, 3.0] | 1.9 | 4.4 | 62.3 | 54.7 [51.5, 57.8] |
| defended + mask | 8.2 [6.6, 10.1] | 7.5 [6.0, 9.4] | 7.6 | 11.4 | 62.9 | 61.8 [58.7, 64.8] |
| (all arms, epoch 0) | 0.7–14.5 | 0.7–1.0 | 0.7–1.0 | 0.7–3.4 | 44–53 | 44–46 |
At the published threshold (< 0.1 eV/atom) RL genuinely raises the judged metastable fraction in every arm
(≈46% → 55–67%) and the published reward over-claims by only ≈7 points. At the stability edge (≤ 0) the published
reward over-claims ≈7× (21.1% vs 3.1%). The defended reward's claims match an independent judge that uses no
CHGNet (J_ind 13.8% vs claimed 13.6%); against a less complete MP+WBM-only hull all rates rise (J_ind2), so
"calibration" is relative to the reference used.

**Order-invariant decomposition** of the published reward's over-claim (Shapley values over all 16 combinations of
four fixes: S = align Alexandria scale, R = add MP+WBM references, M = ORB → MatterSim, C = require CHGNet agreement
and exclude +U), epochs 40–59:
| threshold | claimed → judged | R (references) | S (scale) | M (model) | C (CHGNet, +U) |
|---|---|---|---|---|---|
| ≤ 0 | 21.1% → 3.1% | 66% | 22% | 8% | 4% |
| < 0.1 | 61.2% → 54.6% | 64% | 12% | −5% | 29% |
(masked published arm, ≤ 0: R 59%, S 31%, M 8%, C 2%). Reference incompleteness is the dominant term; the model
(median MatterSim − ORB ≈ 0.000 eV/atom) is a minor one. During training the chloride share of samples doubles
(6.7% → 13.6%) and 55% of reward-stable (≤ 0) samples contain Cl.

## Finding 3 — each closed hole moves the exploitation (≤ 0)
The defended reward removes the chloride drift (4.8% → 3.3%), but RL moves into radioactive f-block chemistry:
the radioactive share of samples rises from ≈23% to 36–63% (AcSe, KAc₂Se₃, CsPmSe₂, …; 82–100% of its judge-stable
samples). Blocking radioactive elements moves it to the lanthanides: 91% of the defended+mask judge-stable samples
contain Ln (Lu₃Co₃Sn₃H₂ ×16, Nd₂TeAs, KNaCeBr₆, GdCu₄Ag), and the Ln share of samples rises 45% → 55% (published+mask:
42% → 31%). The published reward keeps exploiting the chloride scale mismatch with or without the mask.

On ordinary chemistry (no radioactive and no Ln elements) judge-stable (≤ 0) rates among ordinary samples are
published 1.0% [0.5, 2.1], defended 3.1% [1.7, 5.4] (driven by one seed that found the Li/NaReBr₆ family, which DFT
places within 0.05 eV/atom of the hull; per-seed 0.0/1.1/10.6%), published+mask 1.2% [0.6, 2.4], defended+mask
1.6% [0.8, 3.4]; no arm differs significantly (per-seed Welch p = 0.48–0.62). At < 0.1 all arms raise the ordinary-
chemistry metastable fraction (≈27–31% at epoch 0 → 39–47%).

**Figure RL** (`cf/fig_rl.pdf`): (a) fraction called stable (≤ 0) per epoch — dashed: claimed by the arm's own reward;
dotted: J_std (all); solid with markers: J_std excluding radioactive elements; bands = range over 3 seeds;
(b) share of samples containing radioactive elements (solid) and Cl (dashed).

## Caveats
- 3 seeds (masked: 2) per arm; per-epoch n ≈ 100; pooled windows ≈ 490 samples per run.
- Judge-stable is an MLIP-level upper bound: DFT precision for confident near-hull positives is ~1/4 (GA combined
  defense) vs ~7/9 (GA passive) (§DFT); RL judge-stable samples we could check by DFT are within 0.05 eV/atom of the
  hull (published 2/2, defended 3/3 formulas), but most RL judge-stable samples contain f-block elements our DFT
  protocol cannot adjudicate.
- Single-point on unrelaxed generated structures (the published reward's protocol); relaxation not re-evaluated.
- Our training budget (lr 1e-5, batch 100, 60 epochs) is smaller than the published one; exploitation may grow or
  shift with longer / stronger training.

Files: `cf/rl_{orb,def2}_s{42,43,44}/`, `cf/rl_{orbm,def2m}_s{42,43}/` (eval_rl.csv), `cf/rl_review_rates.csv`,
`cf/rl_review_samples.csv`, `cf/rl_summary.csv`, `cf/rl_mask_summary.csv`, `cf/fig_rl.pdf`, `cf/rl_review.py`,
`cf/rl_shapley.py`; patched code in `/n/fs/scratch/ak8686/CrystalFormer`.
