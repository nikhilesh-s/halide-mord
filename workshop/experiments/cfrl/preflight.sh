#!/bin/bash
# Login-node check for cfrl/E06-E08. Run from workshop/experiments:  bash cfrl/preflight.sh
# Prints a MISSING list and exits 1 if any input is absent. Reads only; the one write is seeding $XDG_CACHE_HOME
# (under $OUT_ROOT) from $DATA_ROOT/cache, as common/config.sh expects.
cd "$(dirname "$0")/.." || exit 1
source common/config.sh
source common/guards.sh
CF=$DATA_ROOT/CrystalFormer/crystalformer
missing=()
warn=()
need() { [ -r "$1" ] || missing+=("$1   <- $2"); }                                           # need <path> <what/why>
has() { grep -qE -e "$2" "$1" 2>/dev/null || missing+=("$1 has no /$2/   <- $3"); }         # has <file> <regex> <what>
same() { if [ -r "$1" ] && ! cmp -s "$1" "$2"; then warn+=("$1 differs from repo copy $2"); fi; }

# Training (E06, E07): what cf/rl.sh and cf/rl_def2.sh read
need "$DATA_ROOT/CrystalFormer"                                 "patched CrystalFormer checkout, PYTHONPATH (cf/rl.sh:6)"
need "$CF/cli/train_ppo.py"                                     "train_ppo entry point (cf/rl.sh:8)"
has  "$CF/cli/train_ppo.py" "ehull_def"                          "defended reward option (cf/patch_train_ppo.py)"
has  "$CF/cli/train_ppo.py" "['\"]--seed['\"]"                   "--seed flag patch; NOT in repo (cf/paper_section.md:8; logs print seed:)"
has  "$CF/reinforce/reward.py" "def make_defended_ehull_reward_fn" "defended ORB/CHGNet reward; NOT in repo (cf/patch_train_ppo.py:7)"
has  "$CF/reinforce/reward.py" "CF_BLOCK_RAD"                     "radioactive mask (cf/patch_mask.py)"
n=$(grep -c '_mask_radioactive(' "$CF/reinforce/reward.py" 2>/dev/null); [ "${n:-0}" -ge 3 ] \
  || missing+=("$CF/reinforce/reward.py: mask not wired into both rewards (cf/patch_mask.py expects 3 '_mask_radioactive(')")
need "$CF/reinforce/ehull.py.orig"                              "pre-cache ehull.py kept by the hull-cache patch; NOT in repo (cf/test_patch.py:4)"
if [ -r "$CF/reinforce/ehull.py.orig" ] && cmp -s "$CF/reinforce/ehull.py" "$CF/reinforce/ehull.py.orig"; then
  missing+=("$CF/reinforce/ehull.py equals ehull.py.orig   <- hull-cache patch not applied")
fi
need "$DATA_ROOT/cf/ckpt_conv/epoch_044000.pkl"                 "converted CrystalFormer checkpoint (cf/rl.sh:8)"
need "$DATA_ROOT/cf/orb-v3-conservative-inf-mpa-20250404.ckpt"  "ORB-v3 reward model (cf/rl.sh:10)"
need "$DATA_ROOT/cf/cfenv.tar"                                  "CrystalFormer env, 11 GB (cf/rl.sh:5, cf/build_env.sh:16)"
need "$DATA_ROOT/uvpython/cpython-3.11.13-linux-x86_64-gnu/bin/python3.11" "interpreter the env tars link to (tar: logs/cf/build_31533392.out; path: traceback in build_31533357.out)"
need "$DATA_ROOT/ood/data/alex_hull.json.bz2"                   "published reward hull (cf/rl.sh:9)"
need "$DATA_ROOT/cf/combined_ref_aligned.json.bz2"              "defended reward hull (cf/rl_def2.sh:9)"
same "$DATA_ROOT/cf/combined_ref_aligned.json.bz2" "$MATSCI_SRC/cf/combined_ref_aligned.json.bz2"
for t in orb_s44 def2_s44; do                                   # E06 epoch-0 check references
  ls "$MATSCI_SRC/cf/rl_$t"/*/relaxed_structures_ehull_44001.csv.gz >/dev/null 2>&1 \
    || missing+=("$MATSCI_SRC/cf/rl_$t/*/relaxed_structures_ehull_44001.csv.gz   <- E06 epoch-0 check")
done

# Evaluation (E08): what cf/eval_rl.sh and cf/eval_rl.py read
need "$MLIP_ENV_TAR"                                            "MLIP env with MatterSim + CHGNet (cf/eval_rl.sh:3)"
for f in ppd-mp.pkl.gz wbm-summary.csv.gz alex_hull.parquet; do need "$DATA_ROOT/ood/data/$f" "eval hull input (cf/eval_rl.py:23-25)"; done
need "$DATA_ROOT/cf/alex_mp_elem_offsets.json"                  "Alexandria->MP offsets (cf/eval_rl.py:26)"
same "$DATA_ROOT/cf/alex_mp_elem_offsets.json" "$MATSCI_SRC/cf/alex_mp_elem_offsets.json"
has  "$MATSCI_SRC/cf/eval_rl.py" 'environ.get\("DATA_ROOT"'      "repo eval_rl.py with the DATA_ROOT path edit (pull this branch on ionic)"
need "$HOME/.local/mattersim/pretrained_models/mattersim-v1.0.0-5M.pth" "MatterSim judge weights for E08; fetch or copy them as in cfrl/README.md, open question 4"

# E08 control (task 10): the original run, re-judged read-only, and its stored eval in the repo
[ "$(ls "$DATA_ROOT"/cf/rl_orb_s44/*/relaxed_structures_ehull_440[0-6][0-9].csv 2>/dev/null | wc -l)" -eq 60 ] \
  || missing+=("$DATA_ROOT/cf/rl_orb_s44/*/relaxed_structures_ehull_44001..44060.csv   <- original run for the E08 control (task 10)")
need "$MATSCI_SRC/cf/rl_orb_s44/eval_rl.csv.gz"                  "stored eval the E08 control is compared with"

# Outputs
for p in OUT_ROOT XDG_CACHE_HOME; do
  in_data_orig "${!p}" && missing+=("$p=${!p} is inside an original DATA_ROOT subfolder (${DATA_ORIG_DIRS[*]}); outputs must go elsewhere")
done
mkdir -p "$OUT_ROOT" 2>/dev/null && [ -w "$OUT_ROOT" ] || missing+=("$OUT_ROOT   <- not writable")
# Seed only the model-weight subfolders (mace, torch) and only when the cache is empty: DATA_ROOT/cache also holds
# ~30 GB of hf/uv/pip caches that no job reads, and copying them is heavy shared-filesystem I/O.
if [ -d "$DATA_ROOT/cache" ] && [ -w "$OUT_ROOT" ] && ! in_data_orig "$XDG_CACHE_HOME" && [ -z "$(ls -A "$XDG_CACHE_HOME" 2>/dev/null)" ]; then
  mkdir -p "$XDG_CACHE_HOME" && for d in mace torch; do [ -d "$DATA_ROOT/cache/$d" ] && cp -r "$DATA_ROOT/cache/$d" "$XDG_CACHE_HOME/"; done
fi

# The jobs import a patched copy of the checkout (cfrl/make_cf_src.py: September reward.py, exact freeze/resume,
# degenerate-cell guards). Build it once here; rebuild by deleting it.
CF_SRC=${CF_SRC:-$OUT_ROOT/src/CrystalFormer}
if [ ! -d "$CF_SRC/crystalformer" ] && [ -r "$DATA_ROOT/CrystalFormer/crystalformer/reinforce/reward.py.pre_sp" ]; then
  python3 cfrl/make_cf_src.py "$DATA_ROOT/CrystalFormer" "$CF_SRC" || missing+=("$CF_SRC   <- cfrl/make_cf_src.py failed")
fi
need "$CF_SRC/crystalformer/reinforce/ppo.py"                   "patched copy the jobs import (cfrl/make_cf_src.py)"
echo "DATA_ROOT=$DATA_ROOT  OUT_ROOT=$OUT_ROOT  MATSCI_SRC=$MATSCI_SRC  XDG_CACHE_HOME=$XDG_CACHE_HOME  CF_SRC=$CF_SRC"
git -c safe.directory='*' -C "$DATA_ROOT/CrystalFormer" log -1 --format='CrystalFormer checkout: commit %H (%cd)' 2>/dev/null
git -c safe.directory='*' -C "$DATA_ROOT/CrystalFormer" status --short 2>/dev/null | sed 's/^/  locally changed: /'
command -v sinfo >/dev/null && echo "a5000 nodes: $(sinfo -h -N -o '%N %G' | grep -c a5000)"
for w in "${warn[@]}"; do echo "WARN: $w"; done
if [ ${#missing[@]} -gt 0 ]; then
  echo "MISSING (${#missing[@]}):"; for m in "${missing[@]}"; do echo "  - $m"; done
  echo "See cfrl/README.md, 'If preflight reports MISSING'."
  echo "PREFLIGHT FAILED: ${#missing[@]} missing"; exit 1
fi
echo "PREFLIGHT OK"
