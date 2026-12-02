#!/bin/bash
# EXPERIMENT: E12 | Uncorrected-MLIP control for the GGA+U locality probe (W_nO, 8 metals, W3O) | fixes: B20
# GPU: 1x RTX A5000 24 GB (gres a5000) or larger | MIN_VRAM_GB: 8 | PEAK_VRAM_EST: ~3.5 GB (3.3 GB peak of the same 4 MLIPs in GA job 31536355, +<1 GB for 129-atom cells; see below)
# CPU: 8 | RAM: 32G | TIME: 03:00:00 per task | ARRAY: none (1 task) | GPU-HOURS: ~1 expected, 3 max
# INPUTS: $DATA_ROOT/ood/data/ppd-mp.pkl.gz (MP hull, same file the original probes used); $MLIP_ENV_TAR;
#         model weights in $XDG_CACHE_HOME (MACE-MP medium, CHGNet 0.3.0, ORB v3 conservative-inf-mpa) and MatterSim's
#         own cache (MatterSim-v1.0.0-5M.pth); $MATSCI_SRC/ood/locality.csv + locality_multi.csv (reproduction check);
#         script $SLURM_SUBMIT_DIR/analysis/e12_locality_uncorrected.py
# OUTPUTS: $OUT_ROOT/E12/{locality_uncorrected.csv, locality_inverted_from_original.csv, element_refs.csv,
#          raw_hull_source.txt, summary.md, vram_trace.csv}
# DEPENDS ON: none
#
# PEAK_VRAM_EST basis: the original GPU probe (ood/locality_multi.py, job 31545547, node208) held all four MLIPs in one
# process on cuda:0 with cells of at most 129 atoms; it logged no VRAM trace. The closest traces are GA jobs in the same
# environment and models: ood/ga2/logs/gpu_31536355.csv peaks at 3,282 MiB per GPU, and the CUDA OOM reports in
# ga2_light1_31537144_{7,12}.out show single MLIP worker processes at 0.26-0.55 GB. Four models' weights are < 0.5 GB;
# 129-atom float64 MACE activations add well under 1 GB. MIN_VRAM_GB 8 leaves > 2x headroom. common/gpu.sh rounds the
# card's memory to whole GB (A5000: 24564 MiB -> 24), so 8 passes on the requested A5000 and on any larger card.
# ood/locality.py and ood/w3o.py ran on CPU; here every probe runs on the GPU (numerics differ at the 1e-3 eV level,
# reported in summary.md as the reproduction check).
# Runtime basis: 63 probe cells + 36 elemental references x 4 models, each <= 300 FIRE steps on <= 129 atoms (~25 min
# of MLIP time on an A5000), plus loading ppd-mp (~2 min) and unpacking the env (~5 min); 3 h is a safe ceiling.
#
# Submit:   ./submit.sh E12            Dry run:   DRY_RUN=1 bash analysis/E12_locality_uncorrected.sbatch
#SBATCH -J E12_locality_uncorrected
#SBATCH -p all
#SBATCH --gres=gpu:a5000:1
#SBATCH -c 8
#SBATCH --mem=32G
#SBATCH -t 03:00:00
set -eo pipefail     # no -u: common/gpu.sh reads CUDA_VISIBLE_DEVICES, which only exists inside the allocation
: "${SLURM_SUBMIT_DIR:=$(cd "$(dirname "$0")/.." && pwd)}"     # Slurm sets it; the fallback is for local dry runs
source "$SLURM_SUBMIT_DIR/common/config.sh"
source "$SLURM_SUBMIT_DIR/common/gpu.sh"
source "$SLURM_SUBMIT_DIR/common/chain.sh"

OUT="$OUT_ROOT/E12"
SCRIPT="$SLURM_SUBMIT_DIR/analysis/e12_locality_uncorrected.py"
PPD="$DATA_ROOT/ood/data/ppd-mp.pkl.gz"
CMD=("$MLIP_PYTHON" "$SCRIPT" --ppd "$PPD" --orig "$MATSCI_SRC/ood" --out "$OUT")

if [ "${DRY_RUN:-0}" = 1 ]; then
  echo "DRY_RUN: would write to $OUT"
  for f in "$PPD" "$MLIP_ENV_TAR" "$SCRIPT" "$MATSCI_SRC/ood/locality.csv" "$MATSCI_SRC/ood/locality_multi.csv"; do
    [ -e "$f" ] && echo "  ok      $f" || echo "  MISSING $f"
  done
  echo "DRY_RUN: would run: require_vram 8; start_vram_trace $OUT; activate_mlip_env; ${CMD[*]}"
  exit 0
fi

chain_start   # chained runs submit it as --array=0 (one link; a failed or timed-out link is retried)
mkdir -p "$OUT"
require_vram 8
start_vram_trace "$OUT/vram/link${CHAIN_N:-1}"
activate_mlip_env
echo "E12 on $(hostname), $(date -Is); outputs in $OUT"
"${CMD[@]}"
echo "E12 done $(date -Is)"
chain_finish
