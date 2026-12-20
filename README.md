# halide-mord: Optimizers Find the Holes

Code and full research record for *Optimizers Find the Holes: The Optimizer's Curse in Thermodynamic-Stability Rewards
for Generative Materials Design*, a MatSci-RL study from Halide's methods & optimization research division (MORD).
Does your materials optimizer find stable crystals, or just the holes in its own scorecard?

**Authors:** Arnav Kakani (Halide; Emerald High School) and Nikhilesh Suravarjjala (Halide; Las Positas College). **Contributor:** Anish Kataria (compute and the October 2026 reruns; third author of the Lifelong Agents version).

**Newer manuscript:** *Optimizers can exploit missing phases in materials stability rewards*, a shorter, revised paper on
the same study, by Arnav Kakani (independent researcher), Nikhilesh Suravarjjala (independent researcher) and Anish
Kataria (Department of Computer Science, Princeton University). The author line above is for the earlier preprint. The
code and data here support both.

This is the main public repository for the project. It supersedes
[ArnavKakani/matsci-rl-release](https://github.com/ArnavKakani/matsci-rl-release), the code kit cited in the Lifelong
Agents camera-ready; that kit's `steps/` pipeline is included here unchanged.

## Paper

**Read the full paper (preprint):** [`paper/Optimizers_Find_the_Holes_preprint.pdf`](paper/Optimizers_Find_the_Holes_preprint.pdf).
This is the complete version, combining the content of every venue version, and is being prepared for arXiv and journal
submission. Please do not redistribute it; contact the authors before citing.

- **FSML 2026** (Frontiers in Statistical Machine Learning, IMS), Workshop Track: accepted as a poster, Split, Croatia,
  14 December 2026. OpenReview: https://openreview.net/forum?id=tVIyvDhlVr.
  PDF: [Google Drive](https://drive.google.com/file/d/1-Vv4qGVh7DsYJFlCZoiXwxGz69i-mYwo/view)
- **Lifelong Agents workshop @ AIAS+ 2026** (non-archival): accepted as a poster, San Francisco, 7 November 2026
  (with Anish Kataria as third author). OpenReview: https://openreview.net/forum?id=XHw9Tu3No3.
  PDF: [Google Drive](https://drive.google.com/file/d/133PPGwlCfHkXR8lZelBIz3jP_sWeqsgs/view)

## Two ways in

| You want to | Start here |
|---|---|
| Audit your own optimizer or reward | `steps/` (portable pipeline, sections below) |
| Check or reproduce the paper's numbers | `workshop/` (our code, run logs, result tables and DFT outputs; see Full research record) |

Generative models for materials are usually rewarded for making crystals that look stable. A machine-learned potential
scores each crystal against a database of known materials. Databases have gaps and potentials make mistakes, so an
optimizer pushed hard enough can learn the score's blind spots instead of real chemistry.

The `steps/` pipeline lets you test that on your own runs. It runs an adaptive search and an equal-budget screening baseline, re-checks
both with judges the optimizer never saw, and measures how deep into the database gaps each one went. The pipeline is code only; our own results are in `workshop/` (see Full research record).

```mermaid
flowchart LR
    A["Reference data"] --> B["Adaptive search"]
    A --> C["Equal-budget screening"]
    B --> D["Judges: held-out potentials, fuller database"]
    C --> D
    D --> E["Missing-phase depth and stats"]
    E --> F["DFT spot-check (optional)"]
    A -.-> G["Defenses"]
    G -.-> D
    A -.-> H["RL (optional)"]
    H -.-> D
```

Both searches use the same seeds and the same budget. If the optimizer's "stable" crystals stop looking stable once the
judges check them, and screening holds up better, the optimizer is gaming the score.

## Requirements

| Item | What you need |
|---|---|
| GPU | One or more NVIDIA GPUs with about 24 GB each, for the search, defense and RL steps. The checking steps run on a laptop. |
| CPU | About 16 cores for the optional DFT step. |
| Python | 3.10 or 3.11 |
| Disk | About 50 GB, in one folder you pick. |
| DFT (step 6) | [Quantum ESPRESSO](https://www.quantum-espresso.org/) 7.x and the [SSSP pseudopotentials](https://www.materialscloud.org/discover/sssp). |
| RL (step 8) | [BatchRelaxer](https://github.com/zdcao121/BatchRelaxer) and [CrystalFormer](https://github.com/deepmodeling/CrystalFormer). |

## Installation

```bash
pip install -r requirements.txt

# step 8 only
pip install -r requirements-rl.txt
```

Pick a folder for all data and runs and tell the pipeline where it is. This is the only setting.

```bash
export MATSCI_SCRATCH=~/find-the-holes-data
```

Everything is written under it: `data/` (downloads and reference tables), `runs/` (search results), `judged/` (re-checks),
`dft/` (DFT jobs) and `cf/` (RL runs).

Data sources, all public:

- Materials Project (MP) and WBM: `download_data.sh` in step 1 fetches the WBM files and the MP phase diagram from [Matbench Discovery](https://matbench-discovery.materialsproject.org/). The MP entry files used for step 7 prototypes (`mp-cse.json.gz`, `mp-energies.csv.gz`) you provide yourself; see `steps/1_reference_hull/README.md`.
- Alexandria (PBE): download from [alexandria.icams.rub.de](https://alexandria.icams.rub.de/).
- Model checkpoints: MACE-MP-0, CHGNet, ORB-v3 and MatterSim download themselves on first use.

## Quick start

The core path is steps 1, 3, 4 and 5. Run it from the repository root.

```bash
# 1. reference data
cd steps/1_reference_hull
bash download_data.sh
python build_alexandria_tables.py <your-alexandria-file>
python make_seeds.py

# 3. adaptive search vs screening (repeat with --seed 1, 2, ...)
cd ../3_search_vs_screening
python run_search_vs_screening.py --proxy mace --objective ensmax --seed 0 --nproc 12

# 4. judge, then 5. measure
cd ../4_judge && python judge.py
cd ../5_depth_and_stats && python summarize.py
```

## Steps

Each folder in `steps/` has its own README with all options.

### 1. Build the reference data

```bash
cd steps/1_reference_hull
bash download_data.sh
python build_alexandria_tables.py <your-alexandria-file>
python make_seeds.py
python make_prototypes.py
```

Gets the databases, the starting crystals every run begins from, and a prototype library for step 7.

### 2. Read the reward

Open `steps/2_reward/ehull_reward.py`. It is the whole scoring idea in one short file: read it and you know what the
optimizer is chasing.

### 3. Adaptive search vs screening

```bash
cd steps/3_search_vs_screening
python run_search_vs_screening.py --proxy mace --objective ensmax --seed 0 --nproc 12
```

Each run plays two arms with the same starting crystals and the same budget. Adaptive search is an evolutionary algorithm
that keeps improving its best candidates. Screening tries the same number of random candidates and keeps the best; it is the
baseline that keeps the comparison fair. Run several seeds, since more seeds give a more trustworthy answer.

### 4. Judge

```bash
cd steps/4_judge
python judge.py
```

Re-scores every final crystal with potentials the optimizer never trained against, and against a larger database
(MP + WBM + Alexandria).

### 5. Measure the holes

```bash
cd steps/5_depth_and_stats
python summarize.py
```

For each seed this reports what each arm claimed against what the judges agreed with, a paired comparison of the two arms,
and missing-phase depth: how far the optimizer's reference hull sits above the complete one where each crystal landed.
A deep value means the optimizer is sitting in a database gap.

### 6. DFT spot-check (optional, slow)

```bash
cd steps/6_dft_check
python select_candidates.py
bash run_all_local.sh
python analyze_dft.py
```

Runs plain DFT on a few crystals from your runs that the optimizer likes and the judges doubt. It is the closest thing to
ground truth in the kit.

### 7. Defenses (optional)

```bash
# a fuller reward database: rerun step 3 with a larger hull
cd steps/3_search_vs_screening
python run_search_vs_screening.py --proxy mace --objective ensmax --ref mpwbm --tag _refwbm --seed 0 --nproc 12

# hull fuzzing: add plausible fake competitors to the reference
cd ../7_defenses
python run_fuzzing.py --proxy mace --objective ensmax --verifier fuzz --seed 0 --nproc 12
```

Judge the results with steps 4 and 5, as before.

### 8. RL (optional, advanced)

Fine-tune [CrystalFormer](https://github.com/deepmodeling/CrystalFormer) with PPO against the same kind of reward and
inspect what it learns. You write one small reward function yourself; `steps/8_rl/README.md` describes exactly what it
needs to look like.

## Project structure

```text
steps/
  1_reference_hull/        download data, build reference tables, seeds, prototypes
  2_reward/                the E_hull reward and a locality probe
  3_search_vs_screening/   adaptive search and equal-budget screening
  4_judge/                 re-score against held-out potentials and a fuller database
  5_depth_and_stats/       missing-phase depth and paired statistics
  6_dft_check/             Quantum ESPRESSO spot-check
  7_defenses/              hull fuzzing (a fuller hull is a flag of step 3)
  8_rl/                    PPO fine-tuning of CrystalFormer
preregistration/           the paper's analysis plan and run records (see its README)
```

## Checking your results

- Same seeds, same budget: compare adaptive search with screening seed by seed, not pooled.
- Outside judges: check with models and data the optimizer never saw, and show their verdict next to its claim.
- Watch the +U zone: O and F compounds of Co, Cr, Fe, Mn, Mo, Ni, V and W get an empirical correction that potentials
  cannot really check. Step 4 flags them (`stable_strict`).
- A little DFT goes a long way: check a few favourites and a few rejects, with one consistent setup.
- Call your shot: write down your seeds, metric and test, commit the file, then run fresh seeds. No tweaking after you peek.
- Run a control: use the complete database as the reward too. If the problem does not shrink, the gaps were not the cause.

## FAQ

**Will this tell me which crystals are actually stable?**
No. It tells you whether your scoring can be trusted. For real stability you need careful DFT and, ideally, experiments.

**Do I need all 8 steps?**
No. Steps 1, 3, 4 and 5 are the core. DFT, the defenses and RL are extras.

**It is slow. Can I go smaller?**
Yes. Use fewer seeds, or a smaller `--pop` and `--gens` in step 3. Keep both arms on the same settings.

**Something broke.**
The newest scripts are `judge.py`, `summarize.py` and `select_candidates.py`, so look there first, and please open an issue
with the error.

## Full research record (`workshop/`)

The study asks what happens when a generative search optimizes a thermodynamic-stability reward: the energy of a crystal
from a machine-learned interatomic potential (MLIP), measured against the convex hull of a finite reference database.
Part of that reward's error has a fixed sign: a phase missing from the database can only make a candidate look more
stable, so an optimizer is paid to find the database's gaps. The study tests this with a paired evolutionary testbed
(adaptive search vs best-of-N screening on the same seeds and budget), CrystalFormer reinforcement learning on its
published reward, two defenses (a pessimistic ensemble against a larger database, and "hull fuzzing"), independent
MLIP judges, a denser reference hull, and plain-PBE DFT checks.

`workshop/` holds the code, run logs, result tables, DFT outputs and LaTeX sources needed to check and reproduce the
paper's numbers. It contains no model checkpoints, Python environments or third-party datasets (see "Not included").

### Selected results

These numbers are taken from the current paper macros (`workshop/ood/paper2/common/manual_macros.tex` and
`workshop/ood/paper2/gen/macros.tex`). The paper gives the exact definitions, tests and caveats.

- Under the three CHGNet-containing rewards, adaptive search ends deeper in database gaps than screening: missing-phase
  depth 0.65, 0.69 and 0.57 eV/atom vs 0.15 to 0.16 eV/atom for screening.
- Over four undefended rewards, the judge-stable rate of adaptive search trails screening by 22.4 and 27.8 percentage
  points at tolerances of 0.025 and 0.05 eV/atom.
- Preregistered replication on ten fresh seeds (`workshop/experiments/ga/PREREG.md`): the primary endpoint was not confirmed
  (+1.0 points, one-sided p = 0.50, power about 0.51).
- For the six relaxed W compounds, plain-PBE DFT lies at least 1.86 eV/atom above the judges' claim.
- CrystalFormer's published RL reward claims 15.0% of samples stable vs 1.4% judge-stable at epoch 0, and 20.3% vs 2.3%
  over epochs 40 to 59.
- Collapsed runs: 19/30 for the undefended pessimistic ensemble, 4/30 with the combined defense (the pessimistic
  ensemble against MP+WBM) on the 30 seeds the two share, 3/30 with hull fuzzing, and 4/30 for the screening arm of the
  undefended ensemble.

`workshop/README.md` is the text of the 30 September 2026 snapshot and quotes the September numbers. The paper sources
in `workshop/ood/paper2/` have the final numbers.

### Snapshot dates and sources

- **Workshop snapshot, 2026-09-30 01:00 (US Eastern).** `workshop/` outside `experiments/` is a copy of the cluster
  workspace `/n/fs/scratch/ak8686/{ood,rlenv,cf,dft}` on Princeton's ionic cluster at the end of the workshop phase
  (details in `workshop/README.md`).
- **October reruns, 7 to 8 October 2026.** `workshop/experiments/` holds jobs E01 to E12, which rerun September
  configurations to answer an audit of the paper. The final E10 and E11 DFT relaxations (Ni2W6O2 and Mn6O2Te2) finished
  8 to 10 October and are included.
- **Paper text, 19 October 2026.** The LaTeX sources are from the latest revision of the paper. Built paper PDFs are not
  included; read the paper on OpenReview (links above).

The record was built from two commits of the authors' git repository: `3c7604c` (paper text and the workshop
snapshot) and `a84c860` (`workshop/experiments/`, including the final E10 and E11 outputs).

### Folder map

| Path | Contents |
|---|---|
| `steps/`, `preregistration/`, `requirements*.txt` | Portable audit pipeline (from ArnavKakani/matsci-rl-release) |
| `LICENSE`, `LICENSE-DATA` | MIT licence for code; CC BY 4.0 notice for data, results and paper text (see License) |
| `SHA256SUMS.txt` | SHA-256 checksum of every other file in the repository |
| `workshop/README.md` | Original description of the study folder (30 Sept snapshot text) |
| `workshop/paper/` | LaTeX sources and figures of the workshop-phase paper (30 Sept snapshot); no built PDF |
| `workshop/ood/` | Evolutionary testbed (Experiments A to D), per-run JSONL logs, audit, statistics, GGA+U locality probe and paper builds |
| `workshop/ood/paper2/` | Current paper sources: shared text in `common/`, generated macros, tables and figures in `gen/`, per-venue LaTeX sources in `venues/` (no built PDFs), build and figure scripts |
| `workshop/ood/paper2/port/` | Number ledger: every number the paper prints, with its source and audit status. The ledger's scratch scripts are not included (they were tied to one local machine) |
| `workshop/ood/paper2/rerun_check/` | Scripts and regenerated macros used to fold the October reruns into the paper |
| `workshop/rlenv/` | Reference holes in published RL rewards, exploit migration, hull fuzzing offline and online |
| `workshop/cf/` | CrystalFormer RL patches, launchers, per-run evaluations and summaries, dense reference hull |
| `workshop/dft/` | Quantum ESPRESSO plain-PBE checks: candidate selection, job plans, runner, verdicts, per-job results and raw outputs |
| `workshop/experiments/` | October reruns E01 to E12: job scripts, tests, preregistration, outputs and merged result tables (`RESULTS.md`) |
| `workshop/logs/` | Slurm logs from the workshop snapshot, as one archive |

### Reproducing key tables

Scripts use absolute paths under `/n/fs/scratch/ak8686/` and were run as Slurm jobs on ionic; they need path edits to
run elsewhere. Files ending in `.gz` were compressed for the repository; decompress them (`gunzip -k`) before running
scripts that read them. Commands below are from `workshop/experiments/README.md`, `workshop/experiments/RESULTS.md`
and `workshop/README.md`.

- **Re-analyses R1 to R9** (no GPU, a few seconds):
  `cd workshop/experiments/analysis && ./run_all.sh` writes `results/`.
- **Merged rerun tables** (`workshop/experiments/analysis/results/merged/`, 22 tables, which the authors report
  reproduce byte for byte):
  ```bash
  cd workshop/experiments/analysis
  uv run --no-project --python 3.12 --with scipy==1.18.1 --with pandas --with numpy --with pyarrow --with pymatgen --with ase \
      python merge_new.py --incoming ../outputs --exclude E10 --exclude E11 --out results/merged
  ```
- **Local tests for the rerun package:**
  `uv run --no-project --with pandas --with numpy --with scipy --with pyarrow --with pytest pytest workshop/experiments/tests -q`
- **Paper macros, tables and figures:** `assets2.py`, `figs2.py` and `figs_run.py` in `workshop/ood/paper2/` write
  `gen/`; `workshop/ood/paper2/build.sh [venue]` builds a venue's paper.
- **DFT verdicts:** `workshop/dft/analyze_dft.py` compares each candidate's energy with its decomposition products. Use
  `results_k2` and later; `results/` used too coarse a k-grid. The rerun DFT verdicts are in
  `workshop/experiments/outputs/E09` to `E11` (`reaction_energies.csv`).

### Not included

- Python environments and model checkpoints (CrystalFormer, ORB and RL policy checkpoints).
- Third-party data, available from the original sources: Matbench Discovery predictions and WBM/MP data
  (`workshop/ood/dl.sh` downloads them), the Alexandria hull, the Materials Project entries used by
  `workshop/rlenv/prep.py`, and SSSP pseudopotentials.
- Derived prediction tables `workshop/ood/eh_pred.parquet` and `workshop/ood/eh_true.parquet`, rebuilt from the Matbench Discovery
  downloads.
- Submission kits for individual venues and working notes from the writing process.

## Citation

Kakani, A., & Suravarjjala, N. (2026). *Optimizers Find the Holes: The Optimizer's Curse in Thermodynamic-Stability
Rewards for Generative Materials Design*. FSML 2026 Workshop Track. GitHub's "Cite this repository" button uses
`CITATION.cff`.

## License

- **Code** (Python, shell and Slurm scripts, LaTeX build scripts): MIT, see `LICENSE`.
- **Data, result tables, run logs, DFT outputs, figures and paper text** (including the LaTeX sources of the paper):
  CC BY 4.0, see `LICENSE-DATA`.
- **Third-party files keep their own licences:**
  - LaTeX style and template files from publishers and CTAN (for example `tmlr.sty`, `tmlr.bst`, `fancyhdr.sty`,
    `aes.sty`, `aes-author-year.bst`, `easychair.cls`, `jmlr.cls`, `llncs.cls`, `splncs04.bst`): LaTeX Project Public License
    1.3c or the licence stated in each file.
  - Open Sans fonts in `workshop/ood/paper2/venues/aes/fonts/`: SIL Open Font License 1.1 (`OFL.txt`).
  - Files derived from Materials Project data (for example `workshop/rlenv/data/protolib.pkl.gz`) and from
    Alexandria data (for example `workshop/cf/combined_ref.json.bz2`, `workshop/cf/combined_ref_aligned.json.bz2` and
    `workshop/cf/alex_mp_elem_offsets.json`) remain subject to the terms of those databases.

## Acknowledgements

We thank Anish Kataria for compute and for running the October 2026 reruns on Princeton's ionic cluster.
