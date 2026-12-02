#!/bin/bash
# EXPERIMENT: E11 | Retry Mn6O2Te2: relax MnO from an exactly cubic rock-salt start, relax the candidate (two passes) and its Mn3Te2O and Mn products | fixes: B3 (Mn6O2Te2 omission reason), B19 (Mn6O2Te2 887 kbar geometry)
# PRIORITY: 2 (adds the seventh GGA+U metal to Table 8; the paper can stand without it)
# GPU: none (CPU-only Quantum ESPRESSO) | MIN_VRAM_GB: 0 | PEAK_VRAM_EST: n/a
# CPU: 16 | RAM: 48G | TIME: 4-00:00:00 per task | ARRAY: 0-3 (4 tasks) | CPU-HOURS: ~1200 expected (~75 task-hours x 16), 6144 max
# INPUTS: $MATSCI_SRC/dft/{run_qe.py,dft_plan.json}; $DATA_ROOT/dft/{sssp/,sssp.json,results/,results_k2/,results_k2_full/}; $DATA_ROOT/qeenv (QE 7.5)
# OUTPUTS: $OUT_ROOT/E11/{results_k2/,results_k2_full/,attempts/,reaction_energies.csv}
# DEPENDS ON: none
#
# Protocol: all four jobs keep the reaction's ORIGINAL 65/780 Ry tier ("_e65" jobs in the plan), k-spacing 0.25, FM start,
# vc-relax; MnO (2 atoms) as in the k2 pass (NSTEP 80, results_k2 layer), the others as in dft/full_relax.sh (NSTEP 150).
# DEVIATIONS (relaxation start only; no QE input parameter changes):
#   1. MnO: the original vc-relax crashed after one BFGS step in QE's checkallsym ("not orthogonal operation"). The
#      Alexandria cell is rock salt with 0.05% noise (edges 3.1942/3.1926/3.1926 A), so QE found 4 instead of 48
#      symmetry operations and the first cell update broke them. Start = the same cell made exactly cubic at the same
#      volume (a = 4.5168 A); start_geom.py rocksalt asserts it is rock salt first.
#   2. Mn6O2Te2: the MLIP geometry sits at 887 kbar, so a vc-relax changes the volume a lot while QE keeps the plane-wave
#      basis of the starting cell. The candidate gets a second vc-relax restarted from the first one's final geometry
#      (passes = 2), which rebuilds the basis at the relaxed cell.
#   Mn3Te2O and Mn are the protocol's own full relaxations (full_relax array tasks 35-36, which never ran).
#SBATCH -J E11_mn
#SBATCH -p all
#SBATCH -c 16
#SBATCH --mem=48G
#SBATCH -t 4-00:00:00
#SBATCH --array=0-3

SLURM_SUBMIT_DIR=${SLURM_SUBMIT_DIR:-$(cd "$(dirname "$0")/.." && pwd)}   # lets DRY_RUN=1 bash dft/E11_*.sbatch work outside Slurm
source "$SLURM_SUBMIT_DIR/common/config.sh"
ID=E11
source "$SLURM_SUBMIT_DIR/dft/lib.sh"

#      plan index  job id                          layer            NSTEP passes
TASKS=("176 alex_agm002176638_e65            results_k2       80    1"   # MnO, 2 atoms (deviation 1)
       "177 cand_U2_tier2_Mn6O2Te2_e65       results_k2_full  150   2"   # candidate, 10 atoms (deviation 2)
       "174 alex_agm005728272_e65            results_k2_full  150   1"   # Mn3Te2O, 24 atoms
       "175 alex_agm003238379_e65            results_k2_full  150   1")  # alpha-Mn, 29 atoms
REACTIONS=(cand_U2_tier2_Mn6O2Te2_e65)

prep_task() {  # <plan index> <job id> <start dir>
  [ "$1" = 176 ] && run "$QE_PYTHON" "$EXP_DIR/start_geom.py" rocksalt "$DFT_PLAN" 176 "$3"
  return 0
}

post() {
  # MnO is a <=4-atom cell, so (as in the original k2 pass) its relaxed energy lives in the results_k2 layer
  run "$QE_PYTHON" "$EXP_DIR/reaction_energy.py" --plan "$DFT_PLAN" --k2 "$DFT_DATA/results_k2" "$EXP_OUT/results_k2" \
      --full "$DFT_DATA/results_k2_full" "$EXP_OUT/results_k2_full" --candidates "${REACTIONS[@]}" --out "$EXP_OUT/reaction_energies.csv"
}

main
