# GA / fuzzing reruns (E01-E05)

These jobs rerun the evolutionary testbed and the fuzzing runs on ionic. Each one reproduces an original configuration
and changes only the seed.

Run everything from `workshop/experiments/`.

| ID | Fixes | Priority | GPU type and VRAM | CPU / RAM | Time per task × tasks | Total GPU-hours | Exact submit command | Outputs |
|---|---|---|---|---|---|---|---|---|
| E01 | A3, B11 | 1 | 3× A5000 24 GB (`--gres=gpu:a5000:3`), MIN_VRAM_GB 24 per GPU | 18 / 96G | 03:00:00 limit (~1 h used) × 5 | ~15 (3 GPUs allocated) | `J1=$(./submit.sh E01)` | `$OUT_ROOT/E01/runs/expD_mace_ensmax_fuzz_g30_s{5..9}{.jsonl,_fuzzlog.json,_snaps.pkl}` |
| E02 | B1 | 1 | 2× A5000 24 GB (`--gres=gpu:a5000:2`), MIN_VRAM_GB 24 per GPU | 12 / 64G | 02:00:00 limit (~0.47 h used) × 9 | ~8.4 (2 GPUs allocated) | `J2=$(./submit.sh E02)` | `$OUT_ROOT/E02/runs/expB_mace_ensmax_s{21..29}.jsonl` |
| E03 | B10 | 1 | 2× A5000 24 GB, MIN_VRAM_GB 24 per GPU | 12 / 64G | 02:00:00 limit (0.47-0.61 h used) × 4 | ~4.3 (2 GPUs allocated) | `J3=$(./submit.sh E03)` | `$OUT_ROOT/E03/runs/expB_{mace_proxy,mace_ens,mace_ensmax,mace_proxy_refwbm}_s7.jsonl` |
| E04 | A3, B1, B10 (A1, A6 through E05) | 1 (tasks 1-18 and control 49), 2 (tasks 19-48) | none (CPU), MIN_VRAM_GB 0 | 2 / 24G | 00:30:00 × 49 | 0 (~10 CPU-h) | `./submit.sh E04 --array=1-18,49%16 --dependency=afterok:$J1:$J2:$J3`, later `./submit.sh E04 --array=19-48%16 --dependency=afterok:$J5` | `$OUT_ROOT/E04/<E0x>/<run>.{rows2,seed_level_v2}.csv` (`SCHEMA.md`) |
| E05 | A1, A6, data-dependent seed extension | 2 | 2× A5000 24 GB, MIN_VRAM_GB 24 per GPU | 12 / 64G | 02:00:00 limit (~0.48 h used) × 30 | ~29 (2 GPUs allocated) | commit `PREREG.md`, then `J5=$(./submit.sh E05)` | `$OUT_ROOT/E05/runs/expB_{chgnet_proxy,mace_ens,mace_ensmax}_s{30..39}.jsonl` |

**Totals:** about 28 allocated GPU-hours for Priority 1 and about 57 for everything. The original GA study used about
390.

## Submitting

Run in this order:

```bash
cd workshop/experiments
bash ga/preflight.sh                    # login node; must end with PREFLIGHT OK (fix everything under MISSING)
J1=$(./submit.sh E01); J2=$(./submit.sh E02); J3=$(./submit.sh E03)
./submit.sh E04 --array=1-18,49%16 --dependency=afterok:$J1:$J2:$J3   # 49 = control on two existing runs
git log -1 -- ga/PREREG.md              # Priority 2: E05 refuses to start unless PREREG.md is committed and unchanged
J5=$(./submit.sh E05)
./submit.sh E04 --array=19-48%16 --dependency=afterok:$J5
```

**If a task fails, E04 waits forever.** An `afterok` dependency on an array job never releases if any task fails.

1. Resubmit only the failed index, for example `./submit.sh E02 --array=4`.
2. Cancel the stuck E04.
3. Submit E04 again for the affected range.

**To check commands before submitting,** print a job's python commands: `DRY_RUN=1 SLURM_SUBMIT_DIR=$PWD bash ga/E02_*.sbatch`.
Add `SLURM_ARRAY_TASK_ID=<i>` to see a single task.

**After E04,** look at the logs:

```bash
grep -h "GEN0_CHECK\|AUDIT_" $OUT_ROOT/E04/logs/*
```

There must be 9 `GEN0_CHECK PASS` lines (E01 and E03), one `AUDIT_OK` per audited run, and 2 `AUDIT_CONTROL_MATCH`
lines from task 49. To test the audit pipeline before any GA job finishes, submit the control alone first:
`./submit.sh E04 --array=49`.

**If you get no A5000,** add `--gres=gpu:a6000:2` or `--gres=gpu:l40:2` to the submit line (`:3` for E01). Both clear
`require_vram 24`. Every GA job needs several GPUs on one node (3 for E01, 2 for the others), so jobs may queue longer
than one-GPU jobs would.

## Where each configuration comes from

A new task changes only `--seed` and the output folder. The output folder is set through `GA_OUT_DIR`.

`tests/test_ga.py` checks each job against two sources:

- every original completed launch line, the `args=` lines in the `ga2/logs` part of `logs/slurm_logs_workshop.tar.gz`;
- every original run file, whose rows record proxy, objective, ref, mincov, select, verifier, fuzzmode, fuzzB, the
  generations, n_eval, the arms and 32 elites per snapshot.

| Job | Arguments | Evidence |
|---|---|---|
| E01 | `expD.py --proxy mace --objective ensmax --verifier fuzz --seed S --gens 30 --checkpoints 0,2,4,8,12,16,20,25,30 --tag _g30` with `--stage proxy --nproc 18` on 3 GPUs, then `--stage gold --nproc 8` on 2 GPUs | `ood/ga2/make_params.py:21,24` → `g30p.txt`, `gold30.txt`. Logs `ga2_g30p_31536607_{1..5}` (proxy, `gpus=0,1,2`) and `ga2_gold30b_31537227_{1..5}` (gold, `gpus=0,1`). Files `expD_mace_ensmax_fuzz_g30_s0-4` (fuzzB 24, pettifor, n_eval 5856). |
| E02 | `expB.py --proxy mace --objective ensmax --seed S --nproc 12` | `make_params.py:8` → `four.txt`. Logs `ga2_four_31536365_{4..8}`, `ga2_a2080_31536604_{1..5}`. Files `expB_mace_ensmax_s0-20` (ref mp, mincov 0, n_eval 2400). |
| E03 | Same lines as the other 12-gen seeds of MACE, Mean ens, Pess and MACE+WBM (`--ref mpwbm --tag _refwbm`) | Mean ens: `ga2_a2080/light1/a2r` logs. Pess: as for E02. MACE and MACE+WBM were launched through `ood/full.sh` (`--nproc 12`), whose `B_`/`C_`/`D_` logs print no arguments, so their run files `expB_mace_proxy_s*` and `expB_mace_proxy_refwbm_s*` (ref mpwbm) are the evidence. The 12-gen seed-7 jobs `B_mace_proxy_s7` 31531124 and `B_mace_ensmax_s7` 31531126 were cancelled on 2026-09-28 at 01:20:19. |
| E05 | Table 1 lines for `chgnet_proxy`, `mace_ens` and `mace_ensmax` | Logs `ga2_a2080_31536604_{6..18}` and others. Files `expB_{chgnet_proxy,mace_ens,mace_ensmax}_s*`. |

### What differs from the originals, and why

- **Nothing in the arguments.** Every job keeps the original `--nproc` (tests compare it with the logs). `--nproc`
  touches no random stream (`rng` and `FRNG` live in the main process; `ppool.map` returns in order), but it sets how
  many workers share a GPU. `expD.py:83` drops a relaxation that fails silently, so an out-of-memory failure would
  change the trajectory.
- **E01 GPU layout.** E01 reproduces the original layout exactly:
  - the proxy stage gets 3 GPUs and 18 workers, 6 per GPU, as `ga2_g30p` (`gpus=0,1,2`);
  - the gold stage gets the first 2 of those GPUs and 8 workers, as `ga2_gold30b` (`gpus=0,1`);
  - `CUDA_DEVICE_ORDER=PCI_BUS_ID` is set, as in `ga2/task.sh:4`;
  - `expD.py:_pick_gpu` assigns workers to GPUs round-robin, unchanged.

  `ga2/task.sh` dropped an unhealthy GPU and carried on. E01 stops instead (`TOO_FEW_HEALTHY_GPUS`), so that the layout
  stays exact. The original proxy stages show no allocator-OOM warning.
- **The 12-gen jobs (E02, E03, E05) use 2 GPUs with 12 workers, 6 per GPU.**
  - This is the layout of the 2-GPU `ga2/task.sh` originals with Table 1 arguments (`ga2_a2r_31539006_*`,
    `ga2_light1_31537144_{1,2}`: `mace_ens` seeds 6, 8, 9 and 10), whose logs show no allocator-OOM warning.
  - It also uses the same `CUDA_DEVICE_ORDER` and round-robin `_pick_gpu` assignment.
  - Table 1 itself mixes layouts: seeds 0-10 ran 12 workers on one GPU (`B_` logs, OOM warnings in 5 of 10
    `B_mace_ensmax` runs); seeds 11-20 ran 3 workers on each of 4 GPUs.
  - Across all completed 6-per-GPU `expB` logs, 8 of 64 show warnings. Most of those were on a GPU shared with another
    user's 44 GB process (node206) or in the pop48/pop192 configurations.
  - The layout cannot change a random stream or the result order. In `expB.py`, as in `expD.py`, `rng` is used only in
    the main process (`expB.py:129-215`: seed draw, parents, mutations). Workers run only `_relax`, which uses no
    random numbers. Every pool call is an order-preserving `map` (`expB.py:196, 236`).
  - `tests/test_ga.py` checks both of these on the source.
  - The 12-worker, 2-GPU layout ran faster than 12 on one GPU: `mace_ens` took 1812 s against 2233 s. The time
    estimates therefore scale the `B_` means by 0.81.
- **The two-stage E01 run stays two-stage.** It runs proxy then gold in one task, exactly as `g30p` then `gold30b` did.
- **Weights are loaded first.** Before running anything, each GA task loads MACE, ORB and MatterSim once on CPU
  (`ga/fetch_weights.py`), one task at a time, under a lock in `XDG_CACHE_HOME`. A missing download then fails within
  minutes (`WEIGHTS_FAIL`), not at the gold stage about 35 minutes in. This touches no run's numbers.
- **`OMP_NUM_THREADS`.** The GA launchers set it to 1 (`run.sh`, `runD.sh`, `ga2/task.sh`), which matches `config.sh`.
  E04 unsets it, because `audit2_job.sh` never set it.
- **E04 node exclusions.** E04 keeps the same `-x node[...]` list as `audit2_job.sh`.

### Matched seeds that already exist

Every one of these is checked by a test.

- For A3, the 30-gen screening runs (`expB_mace_ensmax_g30`) and the combined-defense runs (`expB_mace_ensmax_refwbm_g30`)
  exist for seeds 0-9 with both arms, so E01 needs no extra tasks.
- For B1, the fuzzing row's screening arm (`mace_ensmax` passive, 12 gen) is missing seeds 7 and 21-29. E02 and E03 add
  exactly these, which gives 30 matched pairs.

### Reproduction check

For runs whose seed already has a run with the same reward (E01, E03), E04 compares the generation-0 elites with that
run.

- Generation 0 is the proxy-relaxed seed population, so it must agree across reruns.
- In the snapshot, 15 of 15 same-seed pairs give Jaccard 1.000, with differences of at most 6e-4 eV/atom.
- The check fails if more than 2 of the 32 elites differ (Jaccard below 0.88).
- Later generations diverge through GPU nondeterminism.
- A mismatch means the environment, the model weights, `seeds.jsonl` or the code differ from the originals. The E04 task
  then fails after writing its outputs.

### End-to-end audit control (E04 task 49)

Task 49 re-audits two existing runs, `expB_mace_ensmax_s0` and `expD_mace_ensmax_fuzz_s0`. It reads them in place in
`DATA_ROOT` (read-only) and writes only to `$OUT_ROOT/E04/control`.

- It must reproduce their `st` and `st_strict` cells in `seed_level_v2.csv.gz` to 1e-9 (15 cells).
- It prints `AUDIT_CONTROL_MATCH`, or `AUDIT_CONTROL_MISMATCH` and exits 1.
- A match shows that the judge hull data, the environment and the audit code on ionic still give the paper's numbers.

## VRAM basis

- **What the original runs used.** Not all of them ran on 24 GB cards.
  - The `B_` runs (Table 1 seeds 0-10, 12 workers on one GPU) ran on 24 GB A5000s and RTX 3090s. The allocator messages
    give the card size: `total: 25282805760` is an A5000, `25295323136` an RTX 3090.
  - Some Table 1 runs used 11 GB RTX 2080 Ti cards with 3 workers per GPU: `ga2_a2080_31536604_*`, on node011, 915,
    916 and 917.
  - The 12-gen fuzzing runs `Dp0` and `Dp1` used 11 GB cards with 12 workers.
  - E01's original layout ran on 24 GB RTX 3090s and a 48 GB A40, with 6 workers per GPU.
- **Steady load.** In the first ~4 minutes of a smoke run, 3 workers per GPU used 1.1-1.5 GB, with a 3.3 GB peak
  (`ood/ga2/logs/gpu_31536354.csv`, `gpu_31536355.csv`). Those traces cover only that start, so this is a lower bound:
  about 3 GB per GPU for every GA job (6 workers per GPU).
- **Bursts.** PyTorch caching allocators can fill a card. Non-fatal allocator-OOM warnings appear in:
  - 5 of the 10 completed `B_mace_ensmax` runs (one 24 GB GPU, 12 workers);
  - 5 of the 10 completed `Dp` runs, including `Dp0` and `Dp1` on 11 GB cards;
  - none of the 5 `ga2_g30p` runs (6 per GPU), and none of the 4 completed 2-GPU `mace_ens` runs (6 per GPU).
- **Requirement.** MIN_VRAM_GB is 24 per GPU, the card class each job's own original layout ran on. 11 GB cards are
  excluded, even though some Table 1 runs used them with fewer workers per GPU, because a failed relaxation is dropped
  silently (`expB.py:78`, `expD.py:83`).

## Edits to original code

These are path-only edits. The defaults equal the old hard-coded paths, so the old launchers behave exactly as before.
`tests/test_ga.py` checks the defaults and checks that `git diff` of `ood/` and `rlenv/` touches only these lines.

| File | Line | Change |
|---|---|---|
| `ood/expB.py` | 10-11, 191 | `D = os.environ.get("GA_DATA_DIR", <old>)`; `OUT_DIR = os.environ.get("GA_OUT_DIR", D)`; `out_path` uses `OUT_DIR` |
| `ood/expD.py` | 10-11, 183, 277 | Same, plus the prototype library path `os.environ.get("GA_PROTOLIB", <old>)` |
| `ood/audit_d0/audit2.py` | 7, 9 | The `anD.py` path comes from `GA_AND_PY`; `OUT` comes from `GA_AUDIT_OUT`, so the original audit cache in DATA_ROOT is not loaded |
| `rlenv/anD.py` | 3, 7 | Adds `os` to the imports; `O = os.environ.get("GA_DATA_DIR", <old>)` |

New files:

- `lib.sh`, `E01`-`E05` `.sbatch`
- `audit_one.py` (E04: runs `audit2.py:1-49` unchanged plus the `assets2.py` aggregation; fails a run with missing
  seed-level cells; `--expect` for the control)
- `check_gen0.py`
- `fetch_weights.py`
- `preflight.sh`
- `PREREG.md`
- `SCHEMA.md`
- `../tests/test_ga.py`

**Safeguard.** `lib.sh` refuses to run if `GA_OUT_DIR` or `XDG_CACHE_HOME` lies inside an original `DATA_ROOT`
subfolder (`ood`, `rlenv`, `cf`, `dft`, `CrystalFormer`, `qeenv`, `uvpython`, `cache`; `common/guards.sh`), or if the checkout
lacks the patch. E05 also refuses unless `PREREG.md` is committed and unchanged, and records the commits in
`$OUT_ROOT/E05/provenance/`.
Without the patch, `expB.py` would write into `DATA_ROOT/ood`, and E03 would overwrite the legacy seed-7 files there.

## Open questions for Anish (on ionic)

1. **Interpreter path.** `env.tar` is a uv virtual environment linked to
   `/n/fs/scratch/<owner>/uvpython/cpython-3.11.13-linux-x86_64-gnu`; the tracebacks in the logs show that path.
   - That path must be readable from your account, even if `DATA_ROOT` points at a copy.
   - Preflight checks it, and `activate_mlip_env` fails with `ENV_FAIL` if the imports break.
2. **Missing data files.** Do `$DATA_ROOT/ood/data/alex_hull.parquet` (the E04 judge hull) and the unzipped
   `$DATA_ROOT/rlenv/data/protolib.pkl` exist?
   - Preflight compares `protolib.pkl` and `seeds.jsonl` with the repo copies.
3. **Unknown weight locations.** I could not determine where the ORB v3 and MatterSim weights live.
   - MatterSim uses `~/.local/mattersim/pretrained_models`, outside the XDG cache.
   - ORB uses the `orb_models` download cache.
   - Each GA task now loads all three models first, one task at a time, and stops with `WEIGHTS_FAIL` if a download
     fails. Preflight fails while the MatterSim file is missing, and prints a `CHECK` line if it cannot find the ORB
     file. In either case, fetch both once before submitting:

     ```bash
     srun -p all -c 2 --mem=16G -t 00:30:00 bash -c 'source common/config.sh; activate_mlip_env; $MLIP_PYTHON -c "from mattersim.forcefield import MatterSimCalculator as M; M(load_path=\"MatterSim-v1.0.0-5M.pth\", device=\"cpu\"); from orb_models.forcefield import pretrained as p; p.orb_v3_conservative_inf_mpa(device=\"cpu\", precision=\"float32-high\", compile=False)"'
     ```

     Alternatively, copy the files from the original account.
4. **Code version.** The repo's `expB.py` has `--select`, which appears in the run files from the 09-29 dose runs on. The
   Table 1 seeds 3-20 were written before it existed.
   - With the default (`--select reward`) the code path reads identically, but the older version cannot be diffed.
   - The generation-0 check catches environment and data drift, not changes in later generations.
5. **Run-to-run noise.** Identical reruns diverge after generations 3-4 (`runs_ga.md` A1).
   - New seeds are unaffected.
   - The seed-7 runs from E03 are new 12-gen runs, not replicates of the legacy 30-gen files.
6. **Power of E05, for the authors.** E05 has about 50% power at 10 seeds (`PREREG.md`). If more seeds are wanted, the
   seed list must change in `PREREG.md` and E05 **before** anything is submitted.
