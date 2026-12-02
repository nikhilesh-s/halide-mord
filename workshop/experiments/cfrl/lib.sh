#!/bin/bash
# Shared by cfrl/E06-E08 (sourced after common/config.sh). Defines how each original CrystalFormer-RL arm was launched
# and which (arm, seed) each array task runs. Sources of truth:
#   cf/rl.sh:3-11 (published) and cf/rl_def2.sh:3-11 (defended), submitted through cf/rl_prod.sh / cf/rl_prod_def2.sh
#   as `<launcher> <tag> 60 100 --seed <s>`; cf/patch_mask.py:7 (mask = env CF_BLOCK_RAD=1);
#   parameter dumps in logs/cf/rl_{orb,def2,orbm,def2m}_s4*_*.out (identical within an arm except seed and folder).
# tests/test_cfrl.py checks every command built here against those files.

# Nothing may write into $DATA_ROOT: training imports crystalformer from $DATA_ROOT/CrystalFormer (PYTHONPATH).
export PYTHONDONTWRITEBYTECODE=1
# Training imports this copy of $DATA_ROOT/CrystalFormer, built by cfrl/make_cf_src.py: reward.py as in September
# (reward.py.pre_sp) and ppo.py with exact freeze/resume, so a run can be split into <= 60-min links in partition "all".
: "${CF_SRC:=$OUT_ROOT/src/CrystalFormer}"
export CF_SRC

ARMS=(published defended published+mask defended+mask)
E06_TASKS=("published+mask 44" "defended+mask 44")
E07_TASKS=()
for _s in 45 46; do for _a in "${ARMS[@]}"; do E07_TASKS+=("$_a $_s"); done; done
# E08: "<source> <arm> <seed>". 0-1 = E06 runs, 2-9 = E07 runs, 10 = control: the ORIGINAL rl_orb_s44, re-judged read-only.
E08_TASKS=()
for _t in "${E06_TASKS[@]}"; do E08_TASKS+=("E06 $_t"); done
for _t in "${E07_TASKS[@]}"; do E08_TASKS+=("E07 $_t"); done
E08_TASKS+=("control published 44")

# Run-folder prefix the originals used: cf/rl_<prefix>_s<seed>/
cf_prefix() {
  case $1 in
    published) echo orb ;; defended) echo def2 ;; published+mask) echo orbm ;; defended+mask) echo def2m ;;
    *) echo "unknown arm: $1" >&2; return 2 ;;
  esac
}

# cf_train_cmd <arm> <seed>: sets TAG and CMD (the exact training command, run from $OUT_ROOT/<ID>).
# Identical to the original launcher line except: seed, the cwd that --folder is relative to, XDG_CACHE_HOME (config.sh
# puts the cache under $OUT_ROOT), and two explicit unsets. OMP_NUM_THREADS: cf/rl.sh never set it but config.sh forces 1.
# CF_BLOCK_RAD: an unmasked arm must not inherit it from the submitting shell.
cf_train_cmd() {
  local arm=$1 seed=$2 reward convex
  TAG=$(cf_prefix "$arm")_s$seed || return 2
  case $arm in
    published*) reward=ehull;     convex=$DATA_ROOT/ood/data/alex_hull.json.bz2 ;;       # cf/rl.sh:9
    defended*)  reward=ehull_def; convex=$DATA_ROOT/cf/combined_ref_aligned.json.bz2 ;;  # cf/rl_def2.sh:9
  esac
  CMD=(env -u OMP_NUM_THREADS -u CF_BLOCK_RAD
       PYTHONPATH="$CF_SRC" XLA_PYTHON_CLIENT_PREALLOCATE=false XDG_CACHE_HOME="$XDG_CACHE_HOME"
       PYTHONUNBUFFERED=1)
  case $arm in *+mask) CMD+=(CF_BLOCK_RAD=1) ;; esac
  CMD+=("$LOCAL_TMP/cfenv/bin/python" -m crystalformer.cli.train_ppo --folder "./rl_$TAG/"
        --restore_path "$DATA_ROOT/cf/ckpt_conv/epoch_044000.pkl"
        --reward "$reward" --convex_path "$convex"
        --mlff_model orb-v3-conservative-inf-mpa --mlff_path "$DATA_ROOT/cf/orb-v3-conservative-inf-mpa-20250404.ckpt"
        --lr 1e-05 --dropout_rate 0.0 --K 40 --batchsize 100 --epochs 60 --num_io_process 16 --seed "$seed")
}

cf_print_cmd() { printf '%q ' "${CMD[@]}"; echo; }

# 60 epochs finished = 60 per-epoch CSVs 44001..44060 (restore_path is epoch 44000).
cf_complete() { [ "$(ls "$1"/*/relaxed_structures_ehull_440[0-6][0-9].csv 2>/dev/null | wc -l)" -eq 60 ]; }

# Unpack the CrystalFormer env to node-local disk once per node (cf/rl.sh:4-5, plus a lock for array tasks sharing a node).
# The tar was written by logs/cf/build_31533392.out. Its python links to the uv interpreter under $DATA_ROOT/uvpython,
# visible in the traceback of the earlier, failed build (logs/cf/build_31533357.out); both builds made the same venv.
activate_cf_env() {
  mkdir -p "$LOCAL_TMP"
  exec 8>"$LOCAL_TMP/.cfenv.lock"
  flock 8
  if ! "$LOCAL_TMP/cfenv/bin/python" -c "import jax, crystalformer" 2>/dev/null; then
    rm -rf "$LOCAL_TMP/cfenv"
    local avail
    avail=$(df --output=avail -k "$LOCAL_TMP" | tail -1)
    if [ "$avail" -lt 14000000 ]; then echo "ENV_FAIL: $LOCAL_TMP on $(hostname) has only ${avail}KB free (cfenv is 11 GB)"; exit 3; fi
    tar -xf "$DATA_ROOT/cf/cfenv.tar" -C "$LOCAL_TMP"
    "$LOCAL_TMP/cfenv/bin/python" -c "import jax, crystalformer" \
      || { echo "ENV_FAIL: cfenv broken on $(hostname); does \$DATA_ROOT/uvpython exist and is it readable?"; exit 3; }
  fi
  flock -u 8
}

# What exactly ran: the mask flag is not in train_ppo's parameter dump (audit runs_cf.md 1.5), so record it here.
# safe.directory: the checkout belongs to another user, which git otherwise refuses to read.
cf_provenance() {
  local git=(git -c safe.directory='*' -C "$DATA_ROOT/CrystalFormer")
  echo "date: $(date -Is)  host: $(hostname)  job: ${SLURM_JOB_ID:-}  task: ${SLURM_ARRAY_TASK_ID:-}"
  echo "cwd: $PWD"
  printf 'command: '; cf_print_cmd
  "${git[@]}" log -1 --format='CrystalFormer commit: %H' 2>/dev/null || echo "CrystalFormer: not a git checkout"
  "${git[@]}" status --short --untracked-files=no 2>/dev/null | sed 's/^/  changed: /' || true   # tracked files only
  echo "imported copy: $CF_SRC (link ${CHAIN_N:-1}); differences from the checkout:"
  diff -rq "$DATA_ROOT/CrystalFormer/crystalformer" "$CF_SRC/crystalformer" 2>/dev/null | grep -v -e __pycache__ -e '\.orig' -e '\.pre_' | sed 's/^/  /' || true
  sha256sum "$CF_SRC"/crystalformer/cli/train_ppo.py "$CF_SRC"/crystalformer/reinforce/{ppo.py,reward.py,ehull.py} || true
  sha256sum "$DATA_ROOT"/CrystalFormer/crystalformer/cli/train_ppo.py \
            "$DATA_ROOT"/CrystalFormer/crystalformer/reinforce/{reward.py,ehull.py} || true
}

# cf_check <run> <ref run or ""> <mask 0|1>: post-training checks, run with the cfenv python (has pymatgen).
#  EPOCH0_MATCH: same seed => same epoch-0 batch in every arm (audit runs_cf.md 5.0: agreement 1.00 at s42/43/44), so the
#    run's epoch-0 formulas must equal those of the original same-seed run shipped in the repo. Informational.
#  MASK_CHECK: in a +mask run every sample with a radioactive element (Z >= 84, Tc, Pm; cf/patch_mask.py:10) must carry
#    the clipped worst reward, relaxed_ehull == 20 (ehull_clip), in all 60 epochs. Exits 7 on FAIL.
cf_check() {
  "$LOCAL_TMP/cfenv/bin/python" - "$@" <<'EOF'
import glob, sys, pandas as pd
from pymatgen.core import Element, Structure
run, ref, mask = sys.argv[1], sys.argv[2], sys.argv[3] == "1"
comp = lambda s: Structure.from_dict(eval(s)).composition
if ref:
    new = [comp(s).reduced_formula for s in pd.read_csv(glob.glob(f"{run}/*/relaxed_structures_ehull_44001.csv")[0]).relaxed_cif]
    old = [comp(s).reduced_formula for s in pd.read_csv(glob.glob(f"{ref}/*/relaxed_structures_ehull_44001.csv.gz")[0]).relaxed_cif]
    k = sum(a == b for a, b in zip(new, old))
    print(f"EPOCH0_MATCH {k}/{len(old)} formulas identical to {ref}" + ("" if k == len(old) == len(new) else "  <-- WARNING: expected all"))
if mask:
    rad = lambda c: any(Element(str(e)).Z >= 84 or str(e) in ("Tc", "Pm") for e in c.elements)
    n = bad = 0
    for f in glob.glob(f"{run}/*/relaxed_structures_ehull_*.csv"):
        df = pd.read_csv(f)
        for s, eh in zip(df.relaxed_cif, df.relaxed_ehull):
            if rad(comp(s)):
                n += 1; bad += eh != 20
    print(f"MASK_CHECK {'OK' if bad == 0 else 'FAIL'}: {n - bad}/{n} radioactive samples have relaxed_ehull == 20")
    sys.exit(7 if bad else 0)
EOF
}

# cf_eval_compare <new eval_rl.csv> <stored eval_rl.csv[.gz]>: the E08 control. Same rows in the same order (the eval's
# sampling is seeded) and every numeric column within 1e-3 eV/atom => EVAL_CONTROL_MATCH, else MISMATCH (exit 6).
cf_eval_compare() {
  "$MLIP_PYTHON" - "$@" <<'EOF'
import sys, numpy as np, pandas as pd
a, b = pd.read_csv(sys.argv[1]), pd.read_csv(sys.argv[2])
num = [c for c in b.columns if b[c].dtype.kind == "f"]
other = [c for c in b.columns if c not in num]
aligned = list(a.columns) == list(b.columns) and a.shape == b.shape and a[other].equals(b[other]) \
    and a[num].isna().equals(b[num].isna())
d = float(np.nanmax(np.abs(a[num].to_numpy(float) - b[num].to_numpy(float)))) if aligned else float("inf")
js = lambda r: int(((r.ms_eh_full <= 0) & (r.cg_eh_full <= 0.05) & ~r.ureg).sum())
ok = aligned and d <= 1e-3
print(f"EVAL_CONTROL_{'MATCH' if ok else 'MISMATCH'}: rows {len(a)} vs {len(b)}, same rows and order: {aligned}, "
      f"max |diff| {d:.2e} eV/atom, judge-stable {js(a)} vs {js(b)}")
sys.exit(0 if ok else 6)
EOF
}

# cf_run_chained <run dir> <epoch-0 reference or ""> <mask 0|1> <E08 task>: one chain link of a training run.
# Trains until CHAIN_DEADLINE; ppo.py then saves the full state to <run>/resume_state.pkl and exits 85 (FROZEN), and the
# queued successor continues. A folder without resume_state.pkl and without 60 epochs cannot be resumed: moved aside.
# When all 60 epochs exist: post-training checks, cancel the successor, queue this run's E08 evaluation.
cf_run_chained() {
  local run=$1 ref=$2 mask=$3 e08=$4 rc
  if cf_complete "$run" && [ ! -e "$run/resume_state.pkl" ]; then
    echo "$run already has 60 epochs"
  else
    [ -d "$CF_SRC/crystalformer" ] || { echo "CF_SRC_MISSING: $CF_SRC (run cfrl/preflight.sh, which builds it)"; exit 2; }
    if [ -e "$run" ] && [ ! -e "$run/resume_state.pkl" ]; then mv "$run" "$run.partial.$(date +%Y%m%d-%H%M%S)"; fi
    mkdir -p "$run"
    start_vram_trace "$run/vram/link${CHAIN_N:-1}"
    activate_cf_env
    cd "$(dirname "$run")"
    cf_provenance >> "$run/provenance.txt"
    set +e
    env CF_RESUME_STATE="$run/resume_state.pkl" CF_DEADLINE="${CHAIN_DEADLINE:-inf}" "${CMD[@]}" & local tp=$!
    cf_stall_guard "$run" "$tp" & local gp=$!
    wait "$tp"; rc=$?
    kill "$gp" 2>/dev/null; wait "$gp" 2>/dev/null
    set -e
    if [ -e "$run/.stalled" ]; then rm -f "$run/.stalled"; echo "TRAIN_FAIL rc=$rc: stalled on $(hostname -s); the next link resumes elsewhere"; exit 4; fi
    if [ "$rc" = 85 ]; then CHAIN_FROZEN=1; echo "FROZEN: link $((${CHAIN_N:-1} + 1)) resumes $run"; exit 0; fi
    [ "$rc" = 0 ] || { echo "TRAIN_FAIL rc=$rc (the next link resumes from the last saved state)"; exit "$rc"; }
    cf_complete "$run" || { echo "RUN_FAIL: $run has fewer than 60 epoch CSVs"; exit 5; }
    rm -f "$run/resume_state.pkl"
  fi
  if [ "$mask" = 1 ] && [ ! -s "$run/checks.txt" ]; then
    activate_cf_env
    set +e; cf_check "$run" "$ref" 1 | tee "$run/checks.txt"; rc=${PIPESTATUS[0]}; set -e
    if [ "$rc" = 7 ]; then CHAIN_DONE=1; chain_finish; echo "MASK_CHECK failed: $run is not a masked run; do not evaluate it"; exit 7; fi
    if [ "$rc" != 0 ]; then echo "CHECK_ERROR rc=$rc (non-fatal; rerun cf_check by hand)"; fi
  fi
  chain_finish
  [ "${CHAIN:-0}" = 1 ] && chain_trigger E08 "$e08" -t 00:30:00 --mem=32G --gres=gpu:"$(pick_gpu_type 1 a6000 a5000 rtx_3090 a40 l40 a100)":1 -x node805,node007
  return 0
}

# cf_stall_guard <run dir> <pid>: training that writes nothing under <run> (vram traces excluded) for CF_STALL_MIN minutes
# is killed. On 2026-10-07 two runs (RTX 3090, L40) went silent after their first reward step until the time limit.
# The link then exits 4, so the successor (which resumes from the last saved state) avoids this node.
cf_stall_guard() {
  local run=$1 pid=$2 lim=${CF_STALL_MIN:-15} s=
  trap '[ -n "$s" ] && kill "$s" 2>/dev/null; exit 0' TERM   # killed when training ends: take the sleep along
  sleep $((lim * 60)) & s=$!; wait "$s"
  while kill -0 "$pid" 2>/dev/null; do
    if [ -z "$(find "$run" -path "$run/vram" -prune -o -type f -mmin -"$lim" -print -quit 2>/dev/null)" ]; then
      echo "STALL: nothing written under $run for $lim min; stopping training pid $pid"
      touch "$run/.stalled"; kill -TERM "$pid" 2>/dev/null; sleep 30; kill -KILL "$pid" 2>/dev/null; return
    fi
    sleep 60 & s=$!; wait "$s"
  done
}
