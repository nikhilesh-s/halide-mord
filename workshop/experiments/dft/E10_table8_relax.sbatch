#!/bin/bash
# EXPERIMENT: E10 | Complete the four unfinished Table 8 candidate vc-relaxations (Ni2W6O2, Ni4V6O, Cr8Fe2F, Fe4Mo3F4) and recompute their dE | fixes: B19 (four rows with no completed relaxation), B4 ("running" and "--" in Table 8; mixed relaxed/pre-relaxed ranges)
# PRIORITY: 1 (Table 8, the 0.28-0.54 and 0.09-0.84 eV/atom ranges in Sec. 4.2 and App. I; papers due Oct 18-19)
# GPU: none (CPU-only Quantum ESPRESSO) | MIN_VRAM_GB: 0 | PEAK_VRAM_EST: n/a
# CPU: 16 | RAM: 48G | TIME: 7-00:00:00 per task | ARRAY: 0-3 (4 tasks) | CPU-HOURS: ~3100 expected (~195 task-hours x 16), 10752 max
# INPUTS: $MATSCI_SRC/dft/{run_qe.py,dft_plan.json}; $DATA_ROOT/dft/{sssp/,sssp.json,results/,results_k2/,results_k2_full/ (incl. the failed runs' .pw.out)}; $DATA_ROOT/qeenv (QE 7.5)
# OUTPUTS: $OUT_ROOT/E10/{results_k2_full/,attempts/,reaction_energies.csv}
# DEPENDS ON: none
#
# Protocol = dft/full_relax.sh, each row at its ORIGINAL tier (read from the plan job, never set here): Ni2W6O2 and Ni4V6O
# 60/480 Ry; Cr8Fe2F and Fe4Mo3F4 90/1080 Ry (their "_e90" jobs). vc-relax, k-spacing 0.25, NSTEP 150, PREVDIR
# results_k2_relax:results. Every product already has a finished relaxation (or is a <=4-atom k2 vc-relax), so only the
# candidates run. The change against the paper: walltime 24 h -> 7 days, and restarts from the last converged geometry:
#   Ni4V6O    starts from geometry 13 of its crashed run (results_k2_full/*.pw.out: 13 converged steps in 9.1 h, then SCF failure)
#   Fe4Mo3F4  its run died in the first SCF (200 iterations, 16 ranks, 2.95 h); same start, retried on the 10-rank layout
#             under which the identical k2 SCF converged in 60 iterations
#   Ni2W6O2   cancelled at 24 h with no geometry saved; same start as the original (plan geometry)
#   Cr8Fe2F   never ran (full_relax array task 31 has no log); plan geometry
# Memory: QE estimates 1.10 GB/rank for Cr8Fe2F (k2 pw.out), x 16 ranks + Python/MPI overhead -> 48G.
#SBATCH -J E10_tab8
#SBATCH -p all
#SBATCH -c 16
#SBATCH --mem=48G
#SBATCH -t 7-00:00:00
#SBATCH --array=0-3

SLURM_SUBMIT_DIR=${SLURM_SUBMIT_DIR:-$(cd "$(dirname "$0")/.." && pwd)}   # lets DRY_RUN=1 bash dft/E10_*.sbatch work outside Slurm
source "$SLURM_SUBMIT_DIR/common/config.sh"
ID=E10
source "$SLURM_SUBMIT_DIR/dft/lib.sh"

#      plan index  job id                          layer            NSTEP passes
TASKS=("66  cand_A_Uhole_Ni2W6O2             results_k2_full  150   1"
       "161 cand_U2_tier1_Ni4V6O             results_k2_full  150   1"
       "169 cand_U2_tier2_Cr8Fe2F_e90        results_k2_full  150   1"
       "173 cand_U2_tier2_Fe4Mo3F4_e90       results_k2_full  150   1")
REACTIONS=(cand_A_Uhole_Ni2W6O2 cand_U2_tier1_Ni4V6O cand_U2_tier2_Cr8Fe2F_e90 cand_U2_tier2_Fe4Mo3F4_e90)

post() {
  # analyze_dft.py's dE and dE_relaxed, with this run's relaxed candidates layered over the original results_k2_full.
  # Deviation D1 (README): Ni2W6O2's product Ni7W2 (alex_agm014504527) enters at its k2 energy, because its original
  # vc-relax ended in "bfgs failed" at +0.881 eV/atom above that k2 single point.
  run "$QE_PYTHON" "$EXP_DIR/reaction_energy.py" --plan "$DFT_PLAN" --k2 "$DFT_DATA/results_k2" \
      --full "$DFT_DATA/results_k2_full" "$EXP_OUT/results_k2_full" --candidates "${REACTIONS[@]}" \
      --drop-full alex_agm014504527 --out "$EXP_OUT/reaction_energies.csv"
}

main
