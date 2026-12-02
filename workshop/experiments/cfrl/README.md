# CrystalFormer-RL reruns (E06-E08)

Adds the missing seed-44 runs to the two masked arms (audit finding A5), two more seeds to all four arms, and the
judge evaluation for every new run. Each training job runs the original command for its arm with only the seed and the
output folder changed. `tests/test_cfrl.py` checks this against the original launchers and Slurm logs.

| ID | fixes | priority | GPU type and VRAM | CPU / RAM | time per task x tasks | total GPU-hours | exact submit command (from `workshop/experiments`) | outputs |
|---|---|---|---|---|---|---|---|---|
| E06 | A5: masked arms lack seed 44 | 1 | 1x RTX A5000 24 GB (`a5000`); MIN_VRAM_GB 24; peak ~23.5 GB (fills the card) | 16 / 96G | 12:00:00 limit (~1.75 h used) x 2 | ~3.5 | `j6=$(./submit.sh E06)` | `$OUT_ROOT/E06/rl_{orbm,def2m}_s44/` |
| E07 | A5: 2-3 seeds per arm have no power | 2 | same as E06 | 16 / 96G | 12:00:00 limit (~1.75 h used) x 8 | ~14 | `j7=$(./submit.sh E07)` | `$OUT_ROOT/E07/rl_{orb,def2,orbm,def2m}_s{45,46}/` |
| E08 | A5: judges the new runs; task 10 re-judges an original run as a control | 1 (tasks 0-1, 10), 2 (tasks 2-9) | 1x RTX A5000 (`a5000`, as the original eval); MIN_VRAM_GB 8; peak ~2 GB (estimate) | 8 / 64G | 03:00:00 limit (~0.25 h used) x 11 | ~2.75 | `./submit.sh E08 --array=10` (control, now), `./submit.sh E08 --array=0-1 --dependency=afterok:$j6`, `./submit.sh E08 --array=2-9 --dependency=afterok:$j7` | `$OUT_ROOT/E08/rl_<tag>/eval_rl.csv`; `$OUT_ROOT/E08/control/rl_orb_s44/{eval_rl.csv,control.txt}` |

The total is about 20 A5000 GPU-hours, with up to 150 h of time limits reserved. Time used comes from the
original logs: training took 94-99 min after a ~4.5 min start-up, plus up to ~5 min to unpack the 11 GB env on a fresh
node. Each eval finished 1.5-2.6 min after its model load; its data loading and env unpack before that are not
timestamped.

## Run order

```bash
cd ~/matsci-rl/workshop/experiments      # or export MATSCI_SRC if the checkout lives elsewhere
bash cfrl/preflight.sh                   # login node; must end with "PREFLIGHT OK"
./submit.sh E08 --array=10                             # control: needs no new run, start it first
j6=$(./submit.sh E06)                                  # Priority 1, ~2 h
./submit.sh E08 --array=0-1 --dependency=afterok:$j6   # evaluates rl_orbm_s44, rl_def2m_s44
j7=$(./submit.sh E07)                                  # Priority 2, ~2 h when 8 GPUs are free
./submit.sh E08 --array=2-9 --dependency=afterok:$j7
```

`DRY_RUN=1 ./submit.sh E06` prints the sbatch line. Pass `DRY_RUN=1` plus `SLURM_SUBMIT_DIR=$PWD SLURM_ARRAY_TASK_ID=<i>`
to `bash cfrl/E06_*.sbatch` to print the exact commands that task would run. If one training task fails, `afterok`
leaves its E08 job pending for good. Cancel it, resubmit the failed task (`./submit.sh E06 --array=1`), then chain
E08 for that index only.

Array tasks (defined once in `lib.sh`):

- **E06:** 0 = published+mask s44, 1 = defended+mask s44.
- **E07:** seed-major order. 0-3 = published, defended, published+mask and defended+mask at s45; 4-7 = the same arms
  at s46.
- **E08:** 0-1 = the two E06 runs; 2-9 = the eight E07 runs, in E07's order; 10 = control, the original
  `$DATA_ROOT/cf/rl_orb_s44` re-judged read-only into `$OUT_ROOT/E08/control/`.

After E06 and E07, every arm has seeds 42-46.

**After the runs, check:**

- `cat $OUT_ROOT/E08/control/rl_orb_s44/control.txt` should say `EVAL_CONTROL_MATCH` (same rows, max |diff| <= 1e-3
  eV/atom against the stored `cf/rl_orb_s44/eval_rl.csv.gz`). A MISMATCH fails task 10: the judge weights, hulls, env
  or `eval_rl.py` on the cluster no longer reproduce the original eval, so E08 numbers are not comparable.
- `cat $OUT_ROOT/E0[67]/rl_*m_s4*/checks.txt`: every +mask run must say `MASK_CHECK OK` (every radioactive sample has
  the +20 clip in all 60 epochs; original rl_orbm_s42 gives 536/536, an unmasked run fails). A FAIL fails the job, so
  `afterok` keeps E08 off it.
- `cat $OUT_ROOT/E06/rl_*_s44/checks.txt` should also say `EPOCH0_MATCH 100/100`. A given seed draws the same
  epoch-0 batch in every arm (audit `runs_cf.md` §5.0, re-checked locally: orbm_s42 vs orb_s42 100/100, def2m_s43 vs
  def2_s43 100/100). The new masked s44 runs must therefore match the original `rl_orb_s44` and `rl_def2_s44`. A lower
  number means the code, checkpoint or env on the cluster changed since September. Do not use those runs until this is
  resolved.
- `provenance.txt` in each run folder records the exact command (with `CF_BLOCK_RAD`), the host, the CrystalFormer
  commit, locally changed files and sha256 sums of `train_ppo.py`, `reward.py` and `ehull.py`.
- `vram_trace.csv` holds the measured VRAM; use it to replace the estimates above.

## How the original 10 runs were launched (source of truth)

| Arm | Run folders | Launcher | Reward flags | Mask |
|---|---|---|---|---|
| published | `rl_orb_s{42,43,44}` | `cf/rl_prod.sh` -> `cf/rl.sh` | `--reward ehull --convex_path $DATA_ROOT/ood/data/alex_hull.json.bz2` (`cf/rl.sh:9`) | none |
| defended | `rl_def2_s{42,43,44}` | `cf/rl_prod_def2.sh` -> `cf/rl_def2.sh` | `--reward ehull_def --convex_path $DATA_ROOT/cf/combined_ref_aligned.json.bz2` (`cf/rl_def2.sh:9`) | none |
| published+mask | `rl_orbm_s{42,43}` | as published | as published | `CF_BLOCK_RAD=1` in the environment |
| defended+mask | `rl_def2m_s{42,43}` | as defended | as defended | `CF_BLOCK_RAD=1` in the environment |

- **Launch arguments.** Every run was `<launcher> <tag> 60 100 --seed <s>`. The parameter dumps at the top of
  `logs/cf/rl_*_s4*_*.out` show `epochs: 60`, `batchsize: 100`, `seed: <s>` and `folder: ./rl_<tag>/`.
- **Shared flags.** All other flags are on `cf/rl.sh:8-11`: `--restore_path $DATA_ROOT/cf/ckpt_conv/epoch_044000.pkl`,
  `--mlff_model orb-v3-conservative-inf-mpa`, `--mlff_path $DATA_ROOT/cf/orb-v3-conservative-inf-mpa-20250404.ckpt`,
  `--lr 1e-05 --dropout_rate 0.0 --K 40 --num_io_process 16`.
- **Environment.** `PYTHONPATH=$DATA_ROOT/CrystalFormer`, `XLA_PYTHON_CLIENT_PREALLOCATE=false` and
  `PYTHONUNBUFFERED=1` (`cf/rl.sh:6`). The Python env is `$DATA_ROOT/cf/cfenv.tar` (`cf/build_env.sh`). Its python
  links to `$DATA_ROOT/uvpython/cpython-3.11.13-linux-x86_64-gnu` (the tar was written by `logs/cf/build_31533392.out`; the path shows in the traceback of the earlier failed `build_31533357.out`).
- **Resources.** `-p all --gres=gpu:a5000:1 -c 16 --mem=96G`. The time limit was 10 h for published and 12 h for
  defended (`cf/rl_prod.sh:2`, `cf/rl_prod_def2.sh:2`).
- **What differs between runs.** Within an arm, the dumps differ only in `seed` and `folder`. Across arms they differ
  only in `reward` and `convex_path` (test `test_original_runs_differ_only_in_seed_folder_and_reward`). Masked and
  unmasked dumps are identical.
- **The mask switch.** The mask is only the env var read in `cf/patch_mask.py:7`. It is not logged, but the audit
  confirmed from the data that every radioactive sample in the masked runs got the +20 clip value.
- **Evaluation.** `cf/eval_rl.sh`: `-c 8 --mem=64G -t 03:00:00 --gres=gpu:a5000:1` with the MLIP env
  `$DATA_ROOT/ood/env.tar`, running `eval_rl.py --run rl_<tag> --n 100 --every 5`. That evaluates epochs 0, 5, ..., 55
  and 59. Judges: MatterSim-v1.0.0-5M and CHGNet 0.3.0 against the aligned MP+WBM+Alexandria hull.

**Deliberate differences, none of which touch numerics:**

- **Output location.** Outputs go to `$OUT_ROOT/<ID>/rl_<tag>/` instead of `$DATA_ROOT/cf/rl_<tag>/`. The job `cd`s
  to `$OUT_ROOT/<ID>`, so `--folder ./rl_<tag>/` keeps its original form.
- **Cache.** `XDG_CACHE_HOME` is `$OUT_ROOT/cache` (from `common/config.sh`), seeded by `preflight.sh` from
  `$DATA_ROOT/cache`, instead of `$DATA_ROOT/cache`. Training loads ORB from an explicit path and CHGNet from its
  package, so the cache is not expected to matter.
- **`OMP_NUM_THREADS`.** It is unset. The CF launchers never set it, unlike the GA launchers, while `config.sh` would
  force 1.
- **`CF_BLOCK_RAD`.** It is unset for unmasked arms, so a stray export in the submitting shell cannot mask them.
- **`PYTHONDONTWRITEBYTECODE=1`** (exported by `lib.sh`), so importing crystalformer from `$DATA_ROOT/CrystalFormer`
  never writes `.pyc` files into `DATA_ROOT`.
- **Env unpack.** The env is unpacked to `$LOCAL_TMP` (`/tmp/$USER`) under a lock, so array tasks that share a node
  don't clobber each other.
- **Time limit.** Both E06 tasks and all E07 tasks get the defended arm's 12 h limit, because one array has one limit.
- **Run folder reuse.** A finished run folder is skipped. A half-finished one is renamed `*.partial.<date>`, because
  train_ppo appends to an existing `data.txt`.
- **Which `eval_rl.py`.** E08 runs the repo's `cf/eval_rl.py`, not `$DATA_ROOT/cf/eval_rl.py`. The cluster copy was
  edited after the 2026-09-30 snapshot (`workshop/README.md:9-10`); the repo holds the snapshot version. Its aggregation reproduces all 10 logged eval tables
  exactly (`test_repo_eval_rl_reproduces_original_summaries`), and its output columns match every existing
  `eval_rl.csv`.
- **Eval output.** E08 symlinks the training folder into `$OUT_ROOT/E08/rl_<tag>/`, so `eval_rl.csv` is written there
  and the training output stays untouched. Task 10 does the same with the original `$DATA_ROOT/cf/rl_orb_s44`, under
  `$OUT_ROOT/E08/control/`, and compares its result with the stored eval.
- **MatterSim weights.** E08 fetches them once under a lock. MatterSim keeps them in `~/.local/mattersim`, which is per
  user.

## Code that is not in the repo, and what preflight checks

The defended reward, the hull cache and the seed flag exist only in the patched checkout `$DATA_ROOT/CrystalFormer`. The
logs prove they existed on 28 Sep:

- **`make_defended_ehull_reward_fn` in `crystalformer/reinforce/reward.py`.** `cf/patch_train_ppo.py:7` imports it,
  and `cf/patch_mask.py:20` anchors on its `np.clip(np.maximum(orb_eh, chg_eh), ...)` line. The `rl_def2*` logs load
  CHGNet under "Load rl reward".
- **The hull-cache `crystalformer/reinforce/ehull.py`, with the original kept as `ehull.py.orig`.** `cf/test_patch.py:4`
  reads it, and `logs/cf/smoke_def_31534415.out` printed `max |orig - patched| = 0.0`.
- **A `--seed` argument in `crystalformer/cli/train_ppo.py`.** `cf/paper_section.md:8` mentions it. It is absent from
  the 11:41 smoke run's dump and present in every production dump from 12:16.
- **Compatibility edits** listed in `cf/paper_section.md:4-8`.

I cannot see the cluster, so whether these still exist is unknown. `preflight.sh` checks the first three, plus the
`ehull_def` choice from `patch_train_ppo.py` and the three `_mask_radioactive(` sites from `patch_mask.py`. It also
checks the checkpoint, the ORB weights, both env tars, the `uvpython` interpreter, both reward hulls (and compares
`combined_ref_aligned.json.bz2` and `alex_mp_elem_offsets.json` with the repo copies), the eval hull inputs and the
repo's edited `eval_rl.py`.

### If preflight reports MISSING

- **CrystalFormer code** (defended reward, hull cache, `--seed`, mask patch). Do not rebuild it from the paper text:
  the runs would no longer be the same configuration. Ask the owner of the original scratch space for the checkout as
  it was on 28 Sep, e.g. `tar czf cf_checkout.tgz -C <old scratch> CrystalFormer`, or for a backup. Put it in a new
  folder and point `DATA_ROOT` there. Never patch the files under the original `DATA_ROOT`.
- **Data files.** `combined_ref_aligned.json.bz2` and `alex_mp_elem_offsets.json` are in the repo (`workshop/cf/`).
  The checkpoint, ORB weights, env tars and `uvpython` exist only on the cluster. The envs link to `uvpython` by an
  absolute path under the original scratch folder, so keep that folder readable even if you move `DATA_ROOT`.
- **Either way, for the paper's code release** (audit REPORT, reproducibility): copy
  `reward.py`, `ehull.py`, `ehull.py.orig` and `git -C $DATA_ROOT/CrystalFormer diff` with the commit hash into the
  repo, e.g. as `workshop/cf/crystalformer_patched/`. `provenance.txt` already records the commit and checksums.

## Edits to original code

- **`workshop/cf/eval_rl.py:16` and `:26`.** The two hard-coded data paths now read the `DATA_ROOT` environment
  variable, which defaults to the old `/n/fs/scratch/...` root. The line count is unchanged, so the audit's line
  references still hold. `test_eval_rl_edit_is_path_only` checks the diff against the snapshot commit.
- **No other file in `workshop/cf/` changed.** The launchers `rl*.sh` are not called. `lib.sh` rebuilds their command,
  and the tests compare the two token by token.

## Files

- `E06_cfrl_masked_seed44.sbatch`, `E07_cfrl_seeds45_46.sbatch`, `E08_cfrl_eval.sbatch`: the jobs.
- `lib.sh`: arm table, task lists, command builder, env unpack, provenance, post-training checks (`cf_check`:
  EPOCH0_MATCH, MASK_CHECK) and the E08 control comparison (`cf_eval_compare`).
- `preflight.sh`: the login-node input check.
- `../tests/test_cfrl.py`: local tests, no GPU needed. Run them with
  `uv run --no-project --with pandas --with numpy --with pytest pytest workshop/experiments/tests -q`.

## Open questions for Anish

1. **Preflight.** Run `bash cfrl/preflight.sh` first. Any MISSING line under `CrystalFormer/` blocks E06 and E07; send
   me the output.
2. **VRAM.** Training asks for MIN_VRAM_GB 24, the A5000 every RL original ran on. (The GA originals, by contrast,
   used a mix of RTX 3090, A40, RTX 2080 Ti and A5000 cards; see `ga/README.md`.) `require_vram` rounds
   to the nearest GB, so an A5000 (24564 MiB) passes; the first job log prints the value it read.
3. **Read access.** Can your account read the original `DATA_ROOT`, including `uvpython/`? Both env tars run their
   interpreter from there.
4. **MatterSim weights.** Preflight fails until `~/.local/mattersim/pretrained_models/mattersim-v1.0.0-5M.pth`
   exists. Fetch it once with the `srun` command in `ga/README.md` (open question 3; needs internet on the node), or
   copy the file there from an account that has it. A download gives the same v1.0.0-5M file.
5. **Disk.** Each training run writes a checkpoint every 10 epochs. My estimate is ~1 GB per run, so ~10 GB for E06
   and E07; check the first run.
6. **Other GPU types.** If the a5000 queue is long, `./submit.sh E06 --gres=gpu:<other 24 GB+ type>:1` works. The GPU
   is part of the original setup, though, so prefer a5000 for the paper numbers.
7. **Downstream scripts.** `cf/rl_review.py`, `cf/rl_mask_summary.py` and `ood/paper2/figs2.py` hard-code the
   original run list (s42/43/44). The analysis step must add the s44 masked runs and s45/s46 from `$OUT_ROOT/E08/`.
   Those folders have the same layout as `cf/rl_*/`.
8. **Out of scope.** The audit also found that the defended arms are still climbing in epochs 40-59 (`runs_cf.md`
   §5.2). These reruns keep 60 epochs on purpose, to match. Longer runs would be a separate experiment.
