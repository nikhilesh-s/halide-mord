#!/bin/bash
# EXPERIMENT: E09 | Full vc-relax of the Sb2Pt product and of the Pt4Sb8/Pt3Sb6 candidates, then their reaction energies | fixes: B19 (Sb2Pt single point, Pt4Sb8 dE = -0.17), B14 (Pt4Sb8 shared confirmation)
# PRIORITY: 1 (Table 9 and the 1-of-4 vs 7-of-9 precision claim; papers due Oct 18-19)
# GPU: none (CPU-only Quantum ESPRESSO) | MIN_VRAM_GB: 0 | PEAK_VRAM_EST: n/a
# CPU: 16 | RAM: 32G | TIME: 24:00:00 per task | ARRAY: 0-4 (5 tasks) | CPU-HOURS: ~80 expected (5 x ~1 h x 16), 1920 max
# INPUTS: $MATSCI_SRC/dft/{run_qe.py,dft_plan.json}; $DATA_ROOT/dft/{sssp/,sssp.json,results/,results_k2/,results_k2_full/}; $DATA_ROOT/qeenv (QE 7.5)
# OUTPUTS: $OUT_ROOT/E09/{results_k2_full/,attempts/,reaction_energies.csv,reaction_energies_product_only.csv}
# DEPENDS ON: none
#
# Protocol = dft/full_relax.sh: vc-relax, 60/480 Ry (global tier; no job in these reactions has its own "ecut"), k-spacing
# 0.25, NSTEP 150, PREVDIR results_k2_relax:results. Sb2Pt therefore starts from its coarse-k geometry, the one its
# k2 single point used (3.1 eV/A residual force); the candidates start from the plan (MLIP) geometry, as their k2 SCF did.
# The one change against the paper: these five structures are relaxed at converged k instead of single points.
#SBATCH -J E09_sb2pt
#SBATCH -p all
#SBATCH -c 16
#SBATCH --mem=32G
#SBATCH -t 24:00:00
#SBATCH --array=0-4

SLURM_SUBMIT_DIR=${SLURM_SUBMIT_DIR:-$(cd "$(dirname "$0")/.." && pwd)}   # lets DRY_RUN=1 bash dft/E09_*.sbatch work outside Slurm
source "$SLURM_SUBMIT_DIR/common/config.sh"
ID=E09
source "$SLURM_SUBMIT_DIR/dft/lib.sh"

#      plan index  job id                             layer            NSTEP passes
TASKS=("38  alex_agm003212182                   results_k2_full  150   1"   # Sb2Pt, 12 atoms: product of all four reactions
       "79  cand_D_passive_stable_Pt4Sb8        results_k2_full  150   1"   # screening (artifact-test set)
       "80  cand_C2_defense_stable_Pt4Sb8       results_k2_full  150   1"   # combined defense's only deep confirmation
       "98  cand_D2_passive_stable_Pt4Sb8       results_k2_full  150   1"   # screening, Table 9 (same atoms as 79)
       "104 cand_D3_passive_stable_Pt3Sb6       results_k2_full  150   1")  # screening, Table 9 (PtSb2 polymorph)
REACTIONS=(cand_D_passive_stable_Pt4Sb8 cand_C2_defense_stable_Pt4Sb8 cand_D2_passive_stable_Pt4Sb8 cand_D3_passive_stable_Pt3Sb6)

post() {
  # analyze_dft.py's dE (results_k2) and dE_relaxed (results_k2_full overrides, now including this run)
  run "$QE_PYTHON" "$EXP_DIR/reaction_energy.py" --plan "$DFT_PLAN" --k2 "$DFT_DATA/results_k2" \
      --full "$DFT_DATA/results_k2_full" "$EXP_OUT/results_k2_full" --candidates "${REACTIONS[@]}" --out "$EXP_OUT/reaction_energies.csv"
  # Table 9's own protocol (candidate single point at its MLIP geometry) with only the Sb2Pt product relaxed
  run "$QE_PYTHON" "$EXP_DIR/reaction_energy.py" --plan "$DFT_PLAN" --k2 "$DFT_DATA/results_k2" \
      --full "$DFT_DATA/results_k2_full" "$EXP_OUT/results_k2_full" --candidates "${REACTIONS[@]}" --drop-full "${REACTIONS[@]}" \
      --out "$EXP_OUT/reaction_energies_product_only.csv"
}

main
