# DFT reruns (E09–E11)

These jobs repeat the paper's Quantum ESPRESSO protocol, `dft/run_qe.py` as driven by `dft/full_relax.sh`, on the structures the audit found unfinished (`paper/verification/REPORT.md` B3, B4, B14, B19; details in `final/code_dft.md`).

Run everything from `workshop/experiments/`. First run `dft/preflight.sh` on the login node. It must end with `PREFLIGHT OK`.

| ID | fixes | priority | CPU cores | RAM | time per task × tasks | total CPU-hours | exact submit command | outputs |
|---|---|---|---|---|---|---|---|---|
| E09 | B19 (Sb₂Pt was a single point, so Pt₄Sb₈'s ΔE of −0.17 is an artifact); B14 (Pt₄Sb₈ is a confirmation shared by two arms) | 1 | 16 | 32G | 24:00:00 × 5 | ~80 expected (5 × ~1 h × 16); 1,920 max | `./submit.sh E09` | `$OUT_ROOT/E09/reaction_energies.csv` (both sides relaxed), `reaction_energies_product_only.csv` (Table 9 protocol with only Sb₂Pt relaxed), `results_k2_full/`, `attempts/` |
| E10 | B19 (four Table 8 rows have no relaxation); B4 ("running" and "--"; the quoted ranges mix relaxed and pre-relaxed values) | 1 | 16 | 48G | 7-00:00:00 × 4 | ~3,100 expected (~195 task-h × 16); 10,752 max | `./submit.sh E10` | `$OUT_ROOT/E10/reaction_energies.csv`, `results_k2_full/`, `attempts/` |
| E11 | B3 (wrong reason given for omitting Mn₆O₂Te₂); B19 (its 887 kbar geometry) | 2 | 16 | 48G | 4-00:00:00 × 4 | ~1,200 expected (~75 task-h × 16); 6,144 max | `./submit.sh E11` | `$OUT_ROOT/E11/reaction_energies.csv`, `results_k2/` (MnO), `results_k2_full/`, `attempts/` |

**Dependencies.** None. The three experiments are independent and can be submitted together.

Each experiment is one array job. Every task ends by running the post-step, `reaction_energy.py`, under a lock, so the last task to finish writes the complete table. No `--dependency` chain is needed.

**Re-running the post-step.** To re-run it by hand on the login node, paste the `CMD ... reaction_energy.py ...` lines that `DRY_RUN=1 bash dft/E10_table8_relax.sbatch` prints.

**Resubmitting.** Resubmitting the same ID is safe and does not repeat finished work:

- Accepted tasks are skipped.
- An attempt that was killed restarts from its last converged geometry. A copy of the live `pw.out` is written to `attempts/<id>/a<n>/live.pw.out` every 5 minutes.
- To rerun a single task: `./submit.sh E10 --array=3`.
- To allow more restarts: `MAX_ATTEMPTS=5 ./submit.sh E10 --array=3`.
- To go faster: `./submit.sh E10 -c 32 --mem=96G`. No QE input changes, but the MPI layout (k-point pools) does, and Fe₄Mo₃F₄ showed that the layout can decide whether a marginal SCF converges. Use this only if the queue, not the walltime, is the bottleneck, and check `scf0_check.txt` afterwards.

## What each job runs

| ID | plan index: structure (atoms) | cutoff tier | start geometry |
|---|---|---|---|
| E09 | 38 Sb₂Pt (12); 79, 80, 98 Pt₄Sb₈ (12); 104 Pt₃Sb₆ (9) | 60/480 (global) | Protocol `PREVDIR`. Sb₂Pt starts from its coarse-k geometry, the one its k2 single point used. The candidates start from the plan (MLIP) geometry. |
| E10 | 66 Ni₂W₆O₂ (10); 161 Ni₄V₆O (11) | 60/480 | Ni₄V₆O starts from ionic step 13 of its crashed run, the last step whose SCF converged. Ni₂W₆O₂ starts from the plan geometry, because its cancelled run saved no geometry. |
| E10 | 169 Cr₈Fe₂F (11); 173 Fe₄Mo₃F₄ (11) | 90/1080 (`_e90` jobs) | Plan geometry. Cr₈Fe₂F never ran (`full_relax` task 31 has no log). Fe₄Mo₃F₄ died in its first SCF, so it is retried on 10 MPI ranks (see "Restarts" below). |
| E11 | 176 MnO (2, k2 pass, NSTEP 80); 177 Mn₆O₂Te₂ (10, two passes); 174 Mn₃Te₂O (24); 175 α-Mn (29) | 65/780 (`_e65` jobs) | MnO starts from an exactly cubic rock-salt cell (deviation D2). The others start from the plan geometry. |

E09 runs Pt₄Sb₈ three times because the plan has three Pt₄Sb₈ entries: 79 and 98 have identical atoms, and 80 is the combined defense's structure. Pt₃Sb₆ is included because it also decomposes to Sb₂Pt.

Every product in the E10 reactions already has a finished relaxation, or is a cell of ≤4 atoms relaxed in the k2 pass, so E10 runs only the candidates. `tests/test_dft.py` checks this for all three experiments.

## Protocol settings kept, with evidence

- **Cutoffs.** Never set by these jobs. `run_qe.py:30` reads `job.get("ecut", plan["ecut"])`, so each job inherits its reaction's original tier:
  - 60/480 Ry: global, `dft_plan.json` `"ecut"`;
  - 90/1080 Ry: Cr₈Fe₂F, Fe₄Mo₃F₄ and their products;
  - 65/780 Ry: the Mn₆O₂Te₂ reaction.

  The test also checks these against the cutoffs printed in each original k2 `pw.out` (`dft/qe_outputs_workshop.tar.gz`).
- **K-points.** `KSPACING=0.25`, as in `full_relax.sh:5` and `run_qe.py:12`. All original k2 JSON files record `"kspacing": 0.25`.
- **Calculation.** `CALC=vc-relax` and `NSTEP=150`, as in `full_relax.sh:5`. MnO uses `NSTEP=80`, the k2 small-cell default (`run_qe.py:37`).
- **Start geometry.** `PREVDIR=results_k2_relax:results`, as in `full_relax.sh:5`. The jobs prepend only their own start folder.
- **Unchanged physics.** Pseudopotentials (SSSP efficiency, `sssp.json`), MV smearing of 0.01 Ry, ferromagnetic 2 μB starts, all convergence thresholds and `mixing_beta` 0.3 are untouched (`run_qe.py:31-42`). No QE input parameter is set by these jobs.
- **Plan file.** The jobs read the repo's snapshot `dft/dft_plan.json`. The copy in `$DATA_ROOT` was edited after the snapshot. Each task checks that its plan index still maps to the expected job id; `preflight.sh` warns if the two plans differ for a target job.

## Timing basis

Timings come from the original logs (`logs/slurm_logs_workshop.tar.gz`, `dft/logs/full_*.out`) and from the `pw.out` files. The original full relaxations ran on 16 ranks, the k2 single points on 10.

- **E09.** The k2 single points took 1–4 minutes (Sb₂Pt: 86 s for 11 SCF iterations). Comparable full relaxations: Mg₂Pt₄F₄ took 24 minutes and Na₂Pt₄F₄ 1.4 hours. Expect about 1 hour per task. The 24-hour limit is `full_relax.sh`'s own and leaves room for restarts.
- **E10.**
  - Ni₂W₆O₂ was cancelled at 24:00:00 (`full_7.out`). Its sister structure Cr₂W₆O₂ needed 87 steps in 21.0 hours (`full_8.out`).
  - Ni₄V₆O ran 13 steps in 9.1 hours, 0.70 hours per step (92 SCF iterations each), so a full 150-step attempt can take up to 105 hours.
  - Fe₄Mo₃F₄ spent 2.95 hours on 200 SCF iterations without converging.
  - Cr₈Fe₂F's k2 SCF took 3.2 hours (144 iterations). At roughly 1 hour per step, 150 steps could take up to about 150 hours.

  A 7-day limit therefore covers at least one complete 150-step attempt for every row.
- **E11.**
  - MnO is tiny.
  - The Mn₆O₂Te₂ SCF took 18.5 minutes for 43 iterations; two passes take about 10–25 hours.
  - Mn₃Te₂O took 56 minutes per SCF and α-Mn 4.35 hours (116 iterations). Relaxing them takes about 11–44 hours.
  - QE estimates 13.5 GB (Mn₃Te₂O) and 12.8 GB (Mn) at 10 ranks, which is about 1.5 GB per rank and about 26 GB at 16 ranks. Hence 48G.

## Restarts and acceptance (`lib.sh`)

These rules do not change any QE input.

- **Retries.** Each task makes up to `MAX_ATTEMPTS=3` attempts. Each new attempt starts from the previous run's last ionic step with a converged SCF (`start_geom.py from-pwout`). This is the protocol's own `PREVDIR` chaining, extended to runs that died without a JSON.
- **MPI layout after a first-SCF failure.** If a run died in its very first SCF, the next attempt uses the other MPI layout (16 ↔ 10 ranks), and keeps it for later attempts, including after a resubmission. No QE input changes, only the k-point pool split. It is used because Fe₄Mo₃F₄'s first vc-relax SCF failed on 16 ranks, while the identical k2 SCF converged on 10 ranks in 60 iterations.
- **Start of each attempt.** An attempt with no restart geometry gets the experiment's own start (E11 MnO: the rock-salt cell, D2), not the plan cell.
- **Acceptance.** A result is accepted only if all of these hold:
  - it has an energy;
  - `bfgs_converged` is true and no SCF failed;
  - its `pw.out` contains "bfgs converged" and does not contain "bfgs failed". `run_qe.py:59` also sets `bfgs_converged=True` after "bfgs failed … convergence not achieved", because QE prints "End final coordinates" in both cases. Of 72 original relaxation outputs, only Ni₇W₂ has this false positive.
  - its final energy is less than 0.02 eV/atom above the lowest energy of the same run. Of 70 original vc-relax runs, this rejects only Ni₇W₂ (0.89 eV/atom); the next largest is 0.004.
- **First-SCF check.** When an attempt starts from the same geometry as the original k2 single point, its first SCF total energy must equal the first "!" line of the original k2 `pw.out` to 1e-5 Ry. Example: Fe₄Mo₃F₄, −1922.75666420 Ry. The result goes to `scf0_check.txt` as `SCF0_MATCH` or `SCF0_MISMATCH`; a mismatch means a different electronic state, so inspect it before using the result. The k2 JSON energies cannot be used here: they differ from the "!" line by 1–5·10⁻⁴ Ry.

## Deviations (state these in the paper's methods if the results are used)

- **D1. E10 (and all post-steps): broken Ni₇W₂ relaxation.**
  - *What the files show.* `results_k2_full/alex_agm014504527.json` (Ni₇W₂, the 0.26-weight product of Ni₂W₆O₂) has E = −4113.046 eV/atom. That is 0.881 eV/atom above its own k2 single point (−4113.928). It is the only one of 30 relaxed results that is higher than its single point; the next is −0.0000.
  - *It is a failed relaxation, not a magnetic-state change.* The `pw.out` shows 0.00 μB at every ionic step. The relaxation reached its minimum at −4113.941 eV/atom, with force 0.001 Ry/bohr and P −0.25 kbar, and the first final SCF reproduced that minimum. QE then restarted BFGS and took one bad step (total force 0.82 Ry/bohr). It ended with "bfgs failed … convergence not achieved" (`pw.out` lines 4882–4909), at 0.28 Ry/bohr of residual force and P 13.8 kbar. `run_qe.py` still recorded `bfgs_converged=True`, because "End final coordinates" was printed.
  - *What we do.* E10's post-step passes `--drop-full alex_agm014504527`, so this one documented record is replaced by Ni₇W₂'s k2 energy. Nothing else is substituted. `reaction_energy.py` also reports, without substituting, any relaxed energy more than 0.01 eV/atom above its own k2 single point in the `flags` column; in the original data that is only this record.
  - *Effect.* Ni₇W₂'s k2 energy is 12.8 meV/atom above the true minimum, which moves Ni₂W₆O₂'s ΔE by at most −3.3 meV/atom, the conservative direction for a refutation. Without the drop, `reaction_energy.py` reproduces `analyze_dft.py`'s spurious +0.318 for Ni₂W₆O₂, with the flag.
  - *Why not re-relax Ni₇W₂.* It was not re-relaxed, because a rerun with identical inputs could repeat the bad restart step, and the bound above is already small.
- **D2. E11: MnO start geometry.** The original k2 vc-relax crashed after one BFGS step in QE's `checkallsym` ("not orthogonal operation").
  - *Cause.* The Alexandria cell is rock salt with 0.05% noise: edges 3.1942, 3.1926 and 3.1926 Å, and angles 119.97/90.02° after Niggli reduction. spglib finds Fmmm (8 operations) instead of Fm-3m (48), and QE found 4.
  - *What we do.* Start from the same cell made exactly cubic at the same volume (a = 4.5168 Å, Fm-3m, 48 operations). `start_geom.py rocksalt` asserts that the cell is rock salt before it does this.
  - *What stays the same.* The minimum sought is the same.
- **D3. E11: second vc-relax for Mn₆O₂Te₂.** The MLIP geometry sits at 887 kbar, and vc-relax keeps the plane-wave basis of its starting cell. The candidate therefore gets a second vc-relax restarted from the first one's final geometry. Mn₃Te₂O and Mn are the protocol's own full relaxations (`full_relax` tasks 35 and 36, never run). Mn₆O₂Te₂'s own vc-relax (task 30) also never ran.
- **D4. Walltime and restarts.** 7 days (E10) and 4 days (E11) instead of 24 hours, plus the restart and acceptance rules above. These rules are stricter than `analyze_dft.py`, which accepted any relaxed JSON that had an energy.

## Edits to original code

`workshop/dft/run_qe.py` has four lines changed, all path overrides. Each default equals the old hard-coded value, and no numerics changed. `tests/test_dft.py::test_run_qe_edits_are_path_overrides_only` checks this against git HEAD.

| line | variable | default |
|---|---|---|
| 8 | `DFT = $DFT_DIR` | `/n/fs/scratch/ak8686/dft` |
| 9 | `QE = $QE_BIN` | `/n/fs/scratch/ak8686/qeenv/bin` |
| 10 | plan = `$DFT_PLAN` | `{DFT}/dft_plan.json` |
| 34 | work dir = `$QE_WORKDIR` | `/tmp/ak8686/qe` |

No other file under `workshop/dft/` was changed.

## Files

| file | purpose |
|---|---|
| `E09_sb2pt_relax.sbatch`, `E10_table8_relax.sbatch`, `E11_mn6o2te2_retry.sbatch` | The jobs. `DRY_RUN=1 bash dft/E1x_*.sbatch` prints the environment, the job list and every command. |
| `lib.sh` | Shared driver: attempts, restarts, acceptance, the first-SCF check, a 5-minute copy of the live `pw.out`, the post-step lock, and a refusal to run if OUT_ROOT is inside an original DATA_ROOT subfolder (`common/guards.sh`). |
| `reaction_energy.py` | ΔE exactly as in `analyze_dft.py` (`dft_dE`, `dE_relaxed`), with rerun folders layered over the originals, `--drop-full` for documented bad records (D1), and a report-only `flags` column. Stdlib only. `dE_anion` is not computed: it needs pymatgen, and for Pt₄Sb₈ → Sb₂Pt it is 0. |
| `start_geom.py` | Restart geometry from a `pw.out` (`from-pwout`), or the cubic rock-salt start for D2 (`rocksalt`). |
| `preflight.sh` | Login-node checks (see top of file). |

## Open questions for Anish

1. **QE environment.** Does `$DATA_ROOT/qeenv/bin/{python,pw.x,mpirun}` still exist? The original runs used that conda env's own `mpirun`, not a module, and PWSCF v.7.5. If it is gone, a rebuilt QE changes binaries; tell us before running.
2. **Pseudopotentials and logs.** Are the SSSP files in `$DATA_ROOT/dft/sssp/`? Preflight checks their md5 sums. Are the original `pw.out` files in `$DATA_ROOT/dft/results_k2_full/` (restart geometries) and `results_k2/` (first-SCF references)? If they are missing, unpack the repo copy under OUT_ROOT and preflight will accept it:

   ```bash
   mkdir -p $OUT_ROOT/qe_outputs && tar xzf $MATSCI_SRC/dft/qe_outputs_workshop.tar.gz -C $OUT_ROOT/qe_outputs dft/results_k2_full dft/results_k2
   ```
3. **Walltime.** Does partition `all` allow `-t 7-00:00:00`? Check with `sinfo -p all -o %l`. If the limit is lower, submit with `-t <max>`. The restart chain continues on resubmission.
4. **SCF failures.** If Ni₄V₆O or Fe₄Mo₃F₄ fail all three attempts with SCF non-convergence, the protocol-preserving options are used up. The next step would be a mixing change (for example `mixing_beta` 0.1). That is a deviation needing author sign-off and a `run_qe.py` change beyond paths, so it is not prepared here.
5. **E11 merge.** E11 writes a new MnO energy to `E11/results_k2/`, replacing a record that has an energy (the crashed partial relaxation). The analysis builder's `merge_new.py` refuses such replacements by design. Use E11's own `reaction_energies.csv`, or leave E11 out of that merge.
6. **What to expect from E09.** Pt₄Sb₈ (79/98) and Sb₂Pt are probably the same pyrite PtSb₂, so the fully relaxed ΔE should come out close to 0. If it stays near −0.17, report it rather than "fixing" it.
