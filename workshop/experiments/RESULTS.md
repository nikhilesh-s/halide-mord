# Rerun results (ionic, 7-8 Oct 2026)

All GPU reruns of this package (E01-E08, E12) and E09 are finished. E10 and E11 (multi-day DFT) are partly done; see
"Pending". Outputs are in `outputs/` (same layout as `$OUT_ROOT`), and the tables merged from them are in
`analysis/results/merged/`. Rebuild those tables with:

```bash
cd workshop/experiments/analysis
uv run --no-project --python 3.12 --with scipy==1.18.1 --with pandas --with numpy --with pyarrow --with pymatgen --with ase \
    python merge_new.py --incoming ../outputs --exclude E10 --exclude E11 --out results/merged
```

## What ran

| ID | Runs | State | Checks |
|---|---|---|---|
| E01 | 30-gen fuzzing, seeds 5-9 | 5/5 done | gen-0 elites equal the original runs (Jaccard 1.000 or 0.939) |
| E02 | screening pairs, seeds 21-29 | 9/9 done | audits OK |
| E03 | seed 7 at 12 gen, 4 rewards | 4/4 done | gen-0 Jaccard 1.000 |
| E04 | judge audits of every new GA run + control | 48/48 + control | `AUDIT_CONTROL_MATCH`, max diff 0.0 (both control runs) |
| E05 | preregistered replication, seeds 30-39 x 3 rewards | 30/30 done | `PREREG.md` blob `c01901dc` in all 30 provenance files; 0 missing cells |
| E06 | CF-RL masked arms, seed 44 | 2/2 done | `EPOCH0_MATCH` 100/100 vs the original runs; `MASK_CHECK OK` |
| E07 | CF-RL seeds 45-46, all arms | 8/8 done | `MASK_CHECK OK` for all 4 masked runs |
| E08 | judge evaluation of every new RL run + control | 10/10 + control | `EVAL_CONTROL_MATCH`: 1282 rows, same order, max diff 3.8e-6 eV/atom |
| E09 | Sb2Pt + Pt4Sb8/Pt3Sb6 full relaxations | 5/5 accepted | `SCF0_MATCH` (first SCF within 6e-7 Ry of the original) |
| E10 | 4 unfinished Table 8 relaxations | 2 running, 2 not converged | see Pending |
| E11 | Mn6O2Te2 retry | MnO and Mn3Te2O accepted, 2 running | see Pending |
| E12 | locality probe without the MP2020 correction | done | MACE/ORB reproduce the original probe exactly; CHGNet/MatterSim within 0.04-0.05 eV/atom (GPU vs the original CPU) |

Other checks: `merge_new.py` on `outputs/` reproduces all 22 tables of `analysis/results/merged/` byte for byte. The test suite
passes (212 passed, 3 skipped) from a checkout outside `/n/fs/scratch/<netid>`. Inside it, 5 tests that assert the NetID
never appears in a command fail, on this branch and on `experiments-ionic` alike, because the checkout path contains it.

## Results and what they do to the paper's claims

Numbers are from `analysis/results/merged/` (E10/E11 excluded).

| Claim | Before | After the reruns | Effect |
|---|---|---|---|
| Undefended adaptive search yields fewer judge-stable elites than screening (original seeds, R1/R5) | -4.3 pts, p = 0.003; rule-free -1.8, p = 0.135 (A1) | -6.6 pts, p < 1e-4, 24/30 seeds; rule-free -5.1, p = 0.003; complete case -6.3, 11/11 | stronger; A1 resolved |
| Same claim, preregistered on fresh seeds 30-39 (R9 primary) | - | +1.0 pts [-5.5, +9.5], one-sided p = 0.50, 6/10 negative: **not confirmed** | weaker |
| Same, within 25-50 meV of the hull (R9 S3, secondary, uncorrected) | - | -18.8 to -26.2 pts, p <= 0.005, 8-10/10 negative | the gap is in the near-hull band |
| Stricter cut, original seeds (R1, tolerance -0.025) | - | -1.1 pts, p = 0.13 | the deficit is not about deeply stable elites |
| Collapse (R2, R9 S6) | 51/69 vs 5/31 | fresh seeds: 14/30 adaptive vs 4/30 screening; original: pessimistic 19/30 vs combined 5/31, fuzzing 3/30 (p <= 2e-4) | stronger |
| Fuzzing delays rather than prevents (A3, R8) | 5 seeds, p = 0.0625 | 10 seeds: peak 21.2% (gen 8, post hoc) to 13.3% at gen 30, 8/10 decline, p = 0.008; gen 30 vs screening 13.3 vs 12.2, p = 0.65 | stronger |
| Defenses do not beat screening (R4) | fuzzing row printed +6.9 (unpaired, B1) | paired: fuzzing +4.3 [+0.2, +8.3], p_Holm 0.165; combined +3.0, p_Holm 0.357 | consistent; drop "fuzzing beats screening" |
| GGA+U correction locality (B20, E12) | mechanism argued | without the correction every O-dilute cell is above the hull for every model (+0.07 to +1.2 eV/atom; -0.9 to -4.2 with it) | stronger |
| DFT deep confirmations (B14, B19, E09) | combined defense: Pt4Sb8 -0.17 eV/atom | 0.000 eV/atom once Sb2Pt is relaxed: Pt4Sb8 is PtSb2, a rediscovery; Pt3Sb6 (screening) +0.07 to +0.09 | weaker for both arms; supports "deep claims are artifacts" |
| RL: no reward variant helps ordinary chemistry (A5, R3, epochs 40-59) | matched seeds p = 0.71 | seeds 42-46 in every arm: published 1.0%, defended 2.6% (Fisher p = 0.013 pooled; seed t95 [-2.2, 8.5], seed 44 gives 9/16 hits), published+mask 2.0%, defended+mask 3.0% (vs published+mask p = 0.13) | weaker as worded: at most a small, seed-unstable gain |

## How the runs differed from the plan in `FOR_ANISH.md`

- **Partition `all`, in links of 60 minutes or less.** `/etc/slurm/job_submit.lua` sends any job above 60 min to partition `cs`
  (6 nodes). Every GPU task ran instead as a chain of <= 60-min links in `all` (`common/chain.sh`): a link first queues its
  successor (`--dependency=afterany`), works until its deadline, and cancels the successor when the task is done.
  `launch_all.py` picks GPU types from `sinfo`; `common/watchdog.py` (a 1-CPU job every 10 min) moved pending tasks to
  free GPU types, right-sized memory and retried E04/E08 tasks that hit node environment faults. Every link is logged in
  `outputs/_run/chain_log.csv`. DFT (E09-E11) kept its own walltimes and ran in `cs`.
- **Memory.** Requests follow the September peaks (CF-RL 24-28 GB, GA <= 28-40 GB) instead of 64-96 GB.
- **E01 layout.** The proxy stage ran on 5 GPUs x 6 workers instead of 3 x 6: the 3-GPU originals took 46-58 min, too long
  for one link. Workers draw no random numbers (`test_worker_count_and_gpu_cannot_change_random_streams_or_order`), and
  the gen-0 check passed for all five seeds.
- **GPU types.** GA tasks ran on A6000, RTX 3090, L40 and A5000. CF-RL ran on A6000/A40 only: on an RTX 3090 it hit JAX
  `RESOURCE_EXHAUSTED`, and links on a 3090 and an L40 went silent. E05 used 24 GB cards first, as `PREREG.md` states.
- **CF-RL freeze/resume.** The jobs import a patched copy of the CrystalFormer checkout (`cfrl/make_cf_src.py`). `ppo.py`
  saves the full training state (params, optimizer state, PRNG key, reward baseline, replay buffer) before the link
  deadline and resumes from it; the KL anchor stays the pretrained checkpoint. Check (`outputs/_run/diagnostics/`): a run
  frozen after epoch 1 and resumed matches an uninterrupted run on 100/100 sampled formulas in all 3 epochs, as does a
  plain rerun. A stall guard stops a link that writes nothing for 15 min.
- **Degenerate generated cells.** Seed 45 produced cells the reward code cannot evaluate. A zero-volume cell made CHGNet's
  neighbour search run forever (defended reward), and a singular lattice made ORB's batch relaxation raise. Both now get the
  value the original code gives a failed evaluation (inf, clipped to the worst reward); the batch relaxation is retried one
  structure at a time on a fresh relaxer only when it raises (`cfrl/patch_degenerate.py`). In the final runs this touched
  4 of 18,000 samples: Ca6ScFe3Co2O9 (epoch 1, `rl_def2_s45` and `rl_def2m_s45`), Ga2Ag5I4 (epoch 5, `rl_def2m_s45`),
  Pd2Pt9 (epoch 46, `rl_orbm_s45`). Fallback energies agree with a clean batch to 3.9 meV/atom; reordering a clean batch
  alone moves them 1.5 meV/atom (TF32).
- **One discarded run.** A first version of that fallback reused the relaxer, so every retry failed and one epoch of
  `rl_def2m_s45` (epoch 5) got 100/100 clipped rewards. That run was set aside and `rl_def2m_s45` was rerun from scratch;
  its epochs 1-4 reproduced the discarded run's exactly. No other run used that version.
- **E04 node exclusions** also cover node011 and node915-917 (`/tmp` below the 12 GB the env needs).
- **Provenance commit IDs.** The commits on this branch were rebuilt before publishing. The E05 provenance files record
  the local commits `82e0804`, `99bba24`, `f71f355` and `c9271a2`; between them only the scheduling files changed
  (`common/`, `launch_all.py`, E04 node list). `ood/`, `rlenv/`, `ga/PREREG.md` and the E05 job script are identical
  in all four and in this branch. `provenance.txt` of the RL runs lists tracked file changes of the checkout only.

## Pending

- **E10.** Ni2W6O2 and Cr8Fe2F are still relaxing (walltime 7 days). Ni4V6O and Fe4Mo3F4 stopped after 3 attempts: the
  SCF did not converge within 200 iterations at nearly relaxed geometries (cell gradient 6.7-9.8 kbar), and Ni4V6O's last
  two attempts stopped at the same point, so `MAX_ATTEMPTS=5` alone would repeat it. Finishing them needs different SCF
  settings (e.g. `mixing_beta`, `electron_maxstep`), which changes the QE inputs; that is a decision for the paper.
- **E11.** MnO (from the exact rock-salt start) and Mn3Te2O are accepted; the Mn6O2Te2 candidate and alpha-Mn are running.
  `merge_new.py` refuses E11's MnO because the original record already has an energy; the merge needs an exception for
  that relaxation before E11 can be folded in.

## Layout of `outputs/`

`E01-E03/runs`, `E05/runs`: GA run files (gzipped); `E05/provenance`: per-task commit and `PREREG.md` blob;
`E04/<E0x>/`: per-run `rows2` and `seed_level_v2` tables (+ `control/`); `E06`, `E07/rl_<arm>_s<seed>/`: `data.txt`, the
60 per-epoch sample tables, `provenance.txt`, `checks.txt` (masked arms) and `degenerate_samples.csv` where cells were
guarded (no checkpoints); `E08/rl_<arm>_s<seed>/eval_rl.csv.gz` (+ `control/`); `E09-E11`: accepted QE results
(`.json`, `.pw.out.gz`), reaction energies, SCF0 checks; `E12`: probe tables and summary; `_run/`: launch record,
`chain_log.csv`, watchdog logs, all job logs (`job_logs.tar.gz`) and the diagnostics behind the CF-RL changes.
