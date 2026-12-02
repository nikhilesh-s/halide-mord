# Rerun experiments for *Optimizers Find the Holes* (Princeton ionic)

These jobs answer the audit in anishesg/matsci-rl#1 (`workshop/paper/verification/REPORT.md`). Every job reproduces
an original September run configuration and changes only what the audit asks for, usually the seed. Each family's
README has the exact commands; tests check every command against the original launchers and logs.

Start with `FOR_ANISH.md`: setup and run order on one page.

## The jobs

GPU jobs ask for RTX A5000 cards (`--gres=gpu:a5000:N`, 24 GB each), with the same number of GPUs per task as the
original runs. The original RL runs used A5000s; the GA runs used a mix of A5000, 3090, A40 and 2080 Ti cards, and 24 GB
cards avoid the out-of-memory warnings seen on the 11 GB ones. Each job checks every GPU it received with `require_vram` and stops at once if a
card is too small. A trace of VRAM use is written next to the job's
outputs. CPU jobs request no GPU.

| ID | What it runs | Fixes | Priority | GPUs and VRAM | Tasks | Compute (allocated) |
|---|---|---|---|---|---|---|
| E01 | 30-gen fuzzing, seeds 5–9 | A3 | 1 | **3× A5000 24 GB** per task, each needs ≥ 24 GB (the original layout) | 5 | ~15 GPU-h |
| E02 | Screening seeds 21–29 for the fuzzing row | B1 | 1 | **2× A5000 24 GB** per task, each needs ≥ 24 GB | 9 | ~8.4 GPU-h |
| E03 | Seed 7 at 12 gens, 4 rewards | B10 | 1 | **2× A5000 24 GB** per task, each needs ≥ 24 GB | 4 | ~4.3 GPU-h |
| E04 | Judge audit of every new GA run, plus a control on 2 original runs | A3, B1, B10 | 1 (tasks 1–18, 49), 2 (19–48) | none (CPU) | 49 | ~10 CPU-h |
| E05 | Preregistered replication, seeds 30–39 | A1, A6 | 2 | **2× A5000 24 GB** per task, each needs ≥ 24 GB | 30 | ~29 GPU-h |
| E06 | CrystalFormer RL, masked arms, seed 44 | A5 | 1 | **1× A5000 24 GB**, needs ≥ 24 GB (fills the card) | 2 | ~3.5 GPU-h |
| E07 | CrystalFormer RL, all arms, seeds 45–46 | A5 | 2 | **1× A5000 24 GB**, needs ≥ 24 GB | 8 | ~14 GPU-h |
| E08 | Judge evaluation of every new RL run, plus a control on 1 original run | A5 | 1 (tasks 0–1, 10), 2 (2–9) | **1× A5000**, needs ≥ 8 GB | 11 | ~2.75 GPU-h |
| E09 | DFT: relax Sb₂Pt, recompute Pt₄Sb₈ | B19, B14 | 1 | none (16 CPU cores, 32 GB RAM) | 5 | ~80 core-h |
| E10 | DFT: finish 4 unrelaxed Table 8 rows | B19, B4 | 1 | none (16 CPU cores, 48 GB RAM) | 4 | ~3,100 core-h, up to 7 days |
| E11 | DFT: retry Mn₆O₂Te₂ | B3, B19 | 2 | none (16 CPU cores, 48 GB RAM) | 4 | ~1,200 core-h |
| E12 | Locality probe without the MP2020 correction | B20 | 2 | **1× A5000**, needs ≥ 8 GB | 1 | ~1 GPU-h |

**Totals.** Priority 1 is about 32 allocated A5000 GPU-hours, plus the DFT on CPUs. Everything together is about 78
GPU-hours. The original study used about 390.

**Controls.** E04 task 49 and E08 task 10 re-run the pipeline on original runs and must print `AUDIT_CONTROL_MATCH` and
`EVAL_CONTROL_MATCH`. DFT jobs write `SCF0_MATCH` when their first SCF equals the original. A mismatch means the
cluster setup differs from September; stop and tell the authors before using any results.

## Layout

| Folder | Contents |
|---|---|
| `common/` | `config.sh` (paths: `DATA_ROOT` = original inputs, read-only; `OUT_ROOT` = new outputs), `gpu.sh` (VRAM check, ionic GPU table) |
| `submit.sh` | `./submit.sh <ID> [sbatch args]`; `DRY_RUN=1` prints the command |
| `ga/` | E01–E05, `preflight.sh`, `PREREG.md` (fixed before E05 runs), `SCHEMA.md` |
| `cfrl/` | E06–E08, `preflight.sh` |
| `dft/` | E09–E11, `preflight.sh`, `reaction_energy.py` |
| `analysis/` | R1–R8 re-analyses (already run locally, results in `analysis/results/`), `merge_new.py` for the cluster outputs, E12 |
| `tests/` | Local tests, no GPU needed |

## Running in partition `all` (how the 7-8 Oct reruns ran)

On ionic, any job with a time limit above 60 min is sent to partition `cs` (6 nodes), whatever `-p` says. The reruns
therefore ran every GPU task as a chain of <= 60-min links in `all`:

```bash
cd workshop/experiments
bash ga/preflight.sh && bash cfrl/preflight.sh && bash dft/preflight.sh   # cfrl/preflight.sh also builds the patched CrystalFormer copy
python3 launch_all.py --dry-run          # GPU type per task from sinfo; then without --dry-run
sbatch common/watchdog.sbatch            # optional: moves pending tasks to free GPU types every 10 min
python3 launch_all.py --tasks E07:2,3    # (re)start single tasks; a chain resumes from the saved state
```

`common/chain.sh` queues each link's successor first and cancels it when the task is done; CF-RL saves its full training
state before the link deadline (`cfrl/make_cf_src.py`). Finished GA runs queue their E04 audit, finished RL runs their E08
evaluation. Results, checks and every deviation from the plan above: `RESULTS.md`.

## Local checks

```bash
cd ~/matsci-rl
uv run --no-project --with pandas --with numpy --with scipy --with pyarrow --with pytest pytest workshop/experiments/tests -q
bash workshop/experiments/analysis/run_all.sh
```

## After the cluster runs

Copy `$OUT_ROOT` back and fold it into the tables:

```bash
uv run --no-project --with pandas --with numpy --with scipy --with pyarrow python workshop/experiments/analysis/merge_new.py --incoming <copy of $OUT_ROOT>
```
