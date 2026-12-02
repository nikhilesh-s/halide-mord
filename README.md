# halide-mord: Optimizers Find the Holes

Code, data and paper sources for *Optimizers Find the Holes: The Optimizer's Curse in Thermodynamic-Stability Rewards
for Generative Materials Design*, from the Halide methods & optimization research division (MORD).

**Authors:** Nikhilesh Suravarjjala (ORCID 0009-0004-7227-2213) and Arnav Kakani (ORCID 0009-0000-6170-8342), Las Positas College. **Contributor:** Anish Kataria (compute and the October 2026 reruns).

## Paper

- **FSML 2026** (Frontiers in Statistical Machine Learning, IMS), Workshop Track: accepted as a poster, Split, Croatia,
  14 December 2026. OpenReview: https://openreview.net/forum?id=tVIyvDhlVr
- **Lifelong Agents workshop @ AIAS+ 2026** (non-archival): accepted as a poster, San Francisco, 7 November 2026.
  OpenReview: https://openreview.net/forum?id=XHw9Tu3No3

## What this repository holds

The study asks what happens when a generative search optimizes a thermodynamic-stability reward: the energy of a crystal
from a machine-learned interatomic potential (MLIP), measured against the convex hull of a finite reference database.
Part of that reward's error has a fixed sign: a phase missing from the database can only make a candidate look more
stable, so an optimizer is paid to find the database's gaps. The study tests this with a paired evolutionary testbed
(adaptive search vs best-of-N screening on the same seeds and budget), CrystalFormer reinforcement learning on its
published reward, two defenses (a pessimistic ensemble against a larger database, and "hull fuzzing"), independent
MLIP judges, a denser reference hull, and plain-PBE DFT checks.

This repository holds the code, run logs, result tables, DFT outputs and LaTeX sources needed to check and reproduce the
paper's numbers. It contains no model checkpoints, Python environments or third-party datasets (see "Not included").

## Selected results

These numbers are taken from the current paper macros (`workshop/ood/paper2/common/manual_macros.tex` and
`workshop/ood/paper2/gen/macros.tex`). The paper gives the exact definitions, tests and caveats.

- Under the three CHGNet-containing rewards, adaptive search ends deeper in database gaps than screening: missing-phase
  depth 0.65, 0.69 and 0.57 eV/atom vs 0.15 to 0.16 eV/atom for screening.
- Over four undefended rewards, the judge-stable rate of adaptive search trails screening by 22.4 and 27.8 percentage
  points at tolerances of 0.025 and 0.05 eV/atom.
- Preregistered replication on ten fresh seeds (`workshop/experiments/ga/PREREG.md`): the primary endpoint was not confirmed
  (+1.0 points, one-sided p = 0.50, power about 0.51).
- For the five relaxed W compounds, plain-PBE DFT lies at least 1.86 eV/atom above the judges' claim.
- CrystalFormer's published RL reward claims 15.0% of samples stable vs 1.4% judge-stable at epoch 0, and 20.3% vs 2.3%
  over epochs 40 to 59.
- Collapsed runs: 19/30 for the undefended pessimistic ensemble, 4/30 with the combined defense (the pessimistic
  ensemble against MP+WBM) on the 30 seeds the two share, 3/30 with hull fuzzing, and 4/30 for the screening arm of the
  undefended ensemble.

`workshop/README.md` is the text of the 30 September 2026 snapshot and quotes the September numbers. The paper sources
in `workshop/ood/paper2/` have the final numbers.

## Snapshot dates and sources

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

## Folder map

| Path | Contents |
|---|---|
| `README.md` | This file |
| `LICENSE`, `LICENSE-DATA` | MIT licence for code; CC BY 4.0 notice for data, results and paper text (see License) |
| `SHA256SUMS.txt` | SHA-256 checksum of every other file in the record |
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

## Reproducing key tables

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

## Not included

- Python environments and model checkpoints (CrystalFormer, ORB and RL policy checkpoints).
- Third-party data, available from the original sources: Matbench Discovery predictions and WBM/MP data
  (`workshop/ood/dl.sh` downloads them), the Alexandria hull, the Materials Project entries used by
  `workshop/rlenv/prep.py`, and SSSP pseudopotentials.
- Derived prediction tables `workshop/ood/eh_pred.parquet` and `workshop/ood/eh_true.parquet`, rebuilt from the Matbench Discovery
  downloads.
- Submission kits for individual venues and working notes from the writing process.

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
