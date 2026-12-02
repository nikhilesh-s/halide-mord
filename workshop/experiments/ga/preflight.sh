#!/bin/bash
# GA family preflight for E01-E05. Run once on the ionic login node, from workshop/experiments:   bash ga/preflight.sh
# - checks every input the GA jobs read under $DATA_ROOT and says what each file is and where it came from;
# - seeds $XDG_CACHE_HOME from $DATA_ROOT/cache when it is empty, so no job downloads model weights;
# - prints a MISSING list and exits 1 if anything required is absent (CHECK lines are advisory).
# Reads DATA_ROOT only; writes only into XDG_CACHE_HOME (default $OUT_ROOT/cache).
set -o pipefail
cd "$(dirname "$0")/.." || exit 1
source common/config.sh
source common/guards.sh
missing=(); checks=()
need() {   # need <file> <what it is / where it came from>
  if [ -s "$1" ]; then echo "ok       $1"; else echo "MISSING  $1"; missing+=("$1"$'\n           '"$2"); fi
}
need_run() {   # an original run file, stored plain on the cluster or gzipped in the repo snapshot
  if [ -s "$1" ] || [ -s "$1.gz" ]; then echo "ok       $1"; else echo "MISSING  $1"; missing+=("$1"$'\n           '"$2"); fi
}
check() { echo "CHECK    $1"; checks+=("$1"); }

echo "DATA_ROOT=$DATA_ROOT  OUT_ROOT=$OUT_ROOT  MATSCI_SRC=$MATSCI_SRC  XDG_CACHE_HOME=$XDG_CACHE_HOME"
in_data_orig "$OUT_ROOT" && \
  missing+=("OUT_ROOT=$OUT_ROOT"$'\n           '"is inside an original DATA_ROOT subfolder (${DATA_ORIG_DIRS[*]}); new outputs must never be written there")
xdg_ok=1
in_data_orig "$XDG_CACHE_HOME" && { xdg_ok=0
  missing+=("XDG_CACHE_HOME=$XDG_CACHE_HOME"$'\n           '"is inside an original DATA_ROOT subfolder; model downloads would write there (unset it, config.sh puts it under OUT_ROOT)"); }

echo "== code (this checkout must carry the path patches, or runs would write into DATA_ROOT/ood)"
grep -q GA_OUT_DIR "$MATSCI_SRC/ood/expB.py" 2>/dev/null && grep -q GA_PROTOLIB "$MATSCI_SRC/ood/expD.py" 2>/dev/null \
  && grep -q GA_AND_PY "$MATSCI_SRC/ood/audit_d0/audit2.py" 2>/dev/null && grep -q GA_DATA_DIR "$MATSCI_SRC/rlenv/anD.py" 2>/dev/null \
  && echo "ok       $MATSCI_SRC (expB.py, expD.py, audit2.py, anD.py patched)" \
  || missing+=("$MATSCI_SRC/ood/{expB,expD}.py, ood/audit_d0/audit2.py, rlenv/anD.py"$'\n           '"without the GA_* path patches (ga/README.md); pull branch experiments-ionic")

echo "== environment"
need "$MLIP_ENV_TAR" "MLIP env (MACE-MP-0, CHGNet 0.3.0, ORB v3, MatterSim 1.0; Python 3.11 uv venv 'pilot'), built for the original runs; unpacked per node by activate_mlip_env"
need "$DATA_ROOT/uvpython/cpython-3.11.13-linux-x86_64-gnu/bin/python3.11" "base interpreter of that venv (tracebacks in the GA logs point here). The venv links to its ORIGINAL absolute path, so that path must stay readable even if DATA_ROOT is a copy"

echo "== GA inputs (E01-E03, E05)"
need "$DATA_ROOT/ood/seeds.jsonl" "15,098 WBM initial structures drawn by ood/mkseeds.py from Matbench Discovery wbm-init-structs (figshare 53161835); repo copy ood/seeds.jsonl.gz"
need "$DATA_ROOT/ood/data/ppd-mp.pkl.gz" "MP patched phase diagram, Matbench Discovery figshare file 48241624 (ood/dl.sh); reward hull of every run"
need "$DATA_ROOT/ood/data/wbm-summary.csv.gz" "WBM summary, Matbench Discovery figshare file 64706751 (ood/dl.sh); MACE+WBM reward (E03 task 4) and E04 judge hull"
need "$DATA_ROOT/rlenv/data/protolib.pkl" "MP prototype library (<=16 sites, E_hull<=0.1) from rlenv/prep.py; fuzzing verifier (E01); repo copy rlenv/data/protolib.pkl.gz"
if [ -s "$DATA_ROOT/ood/seeds.jsonl" ]; then
  n=$(wc -l < "$DATA_ROOT/ood/seeds.jsonl"); [ "$n" -eq 15098 ] || missing+=("$DATA_ROOT/ood/seeds.jsonl has $n lines; the original runs drew from 15098")
fi
same_as_repo() {   # same_as_repo <data file> <repo .gz copy>
  [ -s "$1" ] || return 0
  if [ ! -s "$2" ]; then check "cannot compare $1: repo copy $2 not found"
  else gunzip -c "$2" | cmp -s - "$1" || missing+=("$1 differs from the repo copy $2: starting populations or fuzzing competitors would differ from the originals"); fi
}
same_as_repo "$DATA_ROOT/ood/seeds.jsonl" "$MATSCI_SRC/ood/seeds.jsonl.gz"
same_as_repo "$DATA_ROOT/rlenv/data/protolib.pkl" "$MATSCI_SRC/rlenv/data/protolib.pkl.gz"

echo "== E04 judge reference and gen-0 reference runs"
need "$DATA_ROOT/ood/data/alex_hull.parquet" "Alexandria convex hull (formula, energy_corrected) read by rlenv/anD.py:12; part of the MP+WBM+Alexandria judge hull; not in the repo"
for s in 5 6 7 8 9; do need_run "$DATA_ROOT/ood/expD_mace_ensmax_fuzz_s$s.jsonl" "12-gen fuzzing run, seed $s (gen-0 check of E01)"; done
for r in mace_proxy mace_ens mace_ensmax mace_proxy_refwbm; do need_run "$DATA_ROOT/ood/expB_${r}_s7.jsonl" "legacy 30-gen seed-7 run (gen-0 check of E03)"; done
for f in expB_mace_ensmax_s0.jsonl expD_mace_ensmax_fuzz_s0.jsonl expD_mace_ensmax_fuzz_s0_fuzzlog.json; do
  need "$DATA_ROOT/ood/$f" "existing run re-audited by the E04 control (task 49); must be uncompressed, as audit2.py reads it"; done
need "$MATSCI_SRC/ood/paper2/gen/seed_level_v2.csv.gz" "Table 1 seed-level file the E04 control compares against (in the repo)"

echo "== model weights"
if [ "$xdg_ok" = 1 ] && [ -d "$DATA_ROOT/cache" ] && [ -z "$(ls -A "$XDG_CACHE_HOME" 2>/dev/null)" ]; then
  mkdir -p "$XDG_CACHE_HOME" && for d in mace torch; do [ -d "$DATA_ROOT/cache/$d" ] && cp -r "$DATA_ROOT/cache/$d" "$XDG_CACHE_HOME/"; done \
    && echo "seeded   $XDG_CACHE_HOME from $DATA_ROOT/cache ($(du -sh "$XDG_CACHE_HOME" | cut -f1))"
fi
need "$DATA_ROOT/cache/mace/20231203mace128L1_epoch199model" "MACE-MP-0 medium, downloaded by mace_mp(model='medium') into the original XDG cache (path printed in every GA log)"
need "$XDG_CACHE_HOME/mace/20231203mace128L1_epoch199model" "the same file in the jobs' cache (seeded from DATA_ROOT/cache by this script)"
orb=$(find "$XDG_CACHE_HOME" "$DATA_ROOT/cache" "$HOME/.cache" -maxdepth 4 -name 'orb-v3-conservative-inf-mpa*' 2>/dev/null | head -1)
[ -n "$orb" ] && echo "ok       $orb" || check "ORB v3 conservative-inf-mpa weights not found under XDG_CACHE_HOME, DATA_ROOT/cache or ~/.cache (orb_models may cache them under a hashed name). Each GA task loads all weights first (ga/fetch_weights.py, one task at a time) and stops within minutes with WEIGHTS_FAIL if a download fails"
need "$HOME/.local/mattersim/pretrained_models/mattersim-v1.0.0-5M.pth" "MatterSim weights (kept under ~/.local, not XDG); gold stage of every GA task. Fetch once as in ga/README.md, open question 3"

if command -v sinfo >/dev/null; then echo "== a5000 nodes: $(sinfo -h -N -o '%N %G' 2>/dev/null | grep -c a5000)"; fi

echo
for c in "${checks[@]}"; do echo "CHECK: $c"; done
if [ ${#missing[@]} -gt 0 ]; then
  echo "MISSING (${#missing[@]}):"; for m in "${missing[@]}"; do echo "  - $m"; done
  echo "PREFLIGHT FAILED: ${#missing[@]} missing"; exit 1
fi
echo "PREFLIGHT OK"
