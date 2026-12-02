#!/bin/bash
# Shared driver for the DFT reruns E09-E11, sourced by dft/E*.sbatch after common/config.sh. The sbatch sets
#   ID         experiment ID
#   TASKS      one "plan_index job_id layer NSTEP passes" per array task (layer: results_k2 or results_k2_full)
#   REACTIONS  candidate ids whose reaction energy the post-step recomputes
#   post()     the post-step (dft/reaction_energy.py), run after every task under a lock, so the last task to finish
#              leaves the complete table; prep_task() optionally writes a start geometry for any attempt that has no
#              restart geometry.
#
# QE protocol, unchanged (dft/full_relax.sh + dft/run_qe.py): CALC=vc-relax, KSPACING=0.25, the cutoff tier stored with
# the job in dft_plan.json, NSTEP=150 (80 for <=4-atom cells, as in the k2 pass), PREVDIR=results_k2_relax:results.
# Added around it, without changing any QE input: outputs under $OUT_ROOT/$ID only, node-local scratch, a copy of the
# live pw.out every 5 min (a time-limit kill no longer loses the geometry), up to MAX_ATTEMPTS restarts from the last
# geometry with a converged SCF (the protocol's own PREVDIR chaining), and stricter acceptance than run_qe.py's flag.

source "$SLURM_SUBMIT_DIR/common/guards.sh"
DFT_SRC=$MATSCI_SRC/dft          # run_qe.py and the snapshot dft_plan.json, which the paper's results were computed with
DFT_DATA=$DATA_ROOT/dft          # original results/, results_k2*, sssp/ pseudopotentials: read-only
EXP_DIR=$SLURM_SUBMIT_DIR/dft
EXP_OUT=$OUT_ROOT/$ID
export DFT_DIR=$DFT_DATA DFT_PLAN=$DFT_SRC/dft_plan.json QE_BIN=${QE_BIN:-$(dirname "$QE_PYTHON")} KSPACING=0.25 CALC=vc-relax
PROTO_PREV=$DFT_DATA/results_k2_relax:$DFT_DATA/results
MAX_ATTEMPTS=${MAX_ATTEMPTS:-3}
NCPU=${SLURM_CPUS_PER_TASK:-16}
ALT_RANKS=10         # MPI layout of the k2 pass (run_local3-8.sh); used only after a run died in its first SCF
MAX_FINAL_JUMP=0.02  # eV/atom; final energy this far above the run's lowest is a broken run (Ni7W2: 0.89; others <= 0.004)

run() { if [ "${DRY_RUN:-0}" = 1 ]; then echo "CMD $*"; else "$@"; fi; }

orig_pwout() {  # <layer> <id>: an original pw.out; falls back to the repo's copy unpacked under $OUT_ROOT/qe_outputs
  local f=$DFT_DATA/$1/$2.pw.out
  [ -f "$f" ] || f=$OUT_ROOT/qe_outputs/dft/$1/$2.pw.out
  echo "$f"
}

ranks_of() { grep -a -m1 "Number of MPI processes" "$1" 2>/dev/null | awk '{print $NF}'; }
newest_pwout() { ls "$1/$id.pw.out" "$1/live.pw.out" 2>/dev/null | head -1; }   # <attempt dir>

qe_cmd() {  # <result dir> <start dir> <MPI ranks> -> QE_CMD
  QE_CMD=(env NSTEP="$nstep" RESDIR="$1" PREVDIR="$2:$PROTO_PREV" SLURM_CPUS_PER_TASK="$3" QE_WORKDIR="$QE_WORKDIR"
          "$QE_PYTHON" "$DFT_SRC/run_qe.py" "$idx")
}

seed() {  # <pw.out> <start dir>: restart geometry from an earlier run. RANKS changes only here, and only when that run
          # died in its first SCF (start_geom.py exit 3): then the other MPI layout is used from this attempt on
  [ -f "$1" ] || return 0
  "$QE_PYTHON" "$EXP_DIR/start_geom.py" from-pwout "$1" "$DFT_PLAN" "$idx" "$2"
  if [ $? = 3 ]; then
    local used; used=$(ranks_of "$1")
    RANKS=$([ "$used" = "$NCPU" ] && echo "$ALT_RANKS" || echo "$NCPU")
    echo "that run died in its first SCF with $used MPI ranks; retrying with $RANKS (parallel layout only, same input)"
  fi
}

accepted() {  # <result json>: energy, no SCF failure, QE's own "bfgs converged" and no "bfgs failed" (run_qe.py's
              # bfgs_converged is also True after "bfgs failed", e.g. Ni7W2), final energy near the run's minimum
  [ -f "$1" ] && "$QE_PYTHON" - "$1" "$MAX_FINAL_JUMP" <<'EOF'
import json, re, sys
r = json.load(open(sys.argv[1]))
txt = open(sys.argv[1][:-5] + ".pw.out", errors="replace").read()
if "energy_per_atom" not in r or not r["bfgs_converged"] or r["scf_failed"]:
    sys.exit(1)
if "bfgs converged" not in txt or "bfgs failed" in txt:
    print("rejected: pw.out lacks 'bfgs converged' or contains 'bfgs failed'")
    sys.exit(1)
e = [float(x) for x in re.findall(r"^!\s+total energy\s+=\s+(\S+) Ry", txt, re.M)]
jump = (e[-1] - min(e)) * 13.605693123 / r["natoms"]   # final energy above the lowest one seen along the run
print(f"final energy {jump:.4f} eV/atom above the run's minimum")
sys.exit(0 if jump < float(sys.argv[2]) else 1)
EOF
}

scf0_check() {  # <attempt pw.out>: an attempt that starts where the k2 single point did must reproduce its first SCF
  local ref; ref=$(orig_pwout results_k2 "$id")
  { [ -f "$1" ] && [ -f "$ref" ]; } || { echo "SCF0_UNCHECKED $id: no pw.out to compare" | tee -a "$EXP_OUT/scf0_check.txt"; return 0; }
  "$QE_PYTHON" - "$1" "$ref" "$id" <<'EOF' | tee -a "$EXP_OUT/scf0_check.txt"
import re, sys
first = lambda f: re.search(r"^!\s+total energy\s+=\s+(\S+) Ry", open(f, errors="replace").read(), re.M)
new, ref = first(sys.argv[1]), first(sys.argv[2])
if not (new and ref):
    print(f"SCF0_UNCHECKED {sys.argv[3]}: no converged first SCF")
    sys.exit()
d = float(new.group(1)) - float(ref.group(1))
tag = "MATCH" if abs(d) < 1e-5 else "MISMATCH (different electronic state: inspect before using this result)"
print(f"SCF0_{tag} {sys.argv[3]}: first SCF {new.group(1)} Ry, original k2 {ref.group(1)} Ry, diff {d:+.2e} Ry")
EOF
}

attempt() {  # <result dir>: one run_qe.py call, with the live pw.out copied out every 5 min
  mkdir -p "$1"
  local pw=$QE_WORKDIR/$id/pw.out sync
  (trap 'kill $! 2>/dev/null; exit 0' TERM
   while :; do sleep 300 & wait $!; [ -f "$pw" ] && cp -f "$pw" "$1/live.pw.out"; done) >/dev/null 2>&1 &
  sync=$!
  "${QE_CMD[@]}"
  kill "$sync" 2>/dev/null; wait "$sync" 2>/dev/null
  if [ -f "$1/$id.json" ]; then rm -f "$1/live.pw.out"; else cp -f "$pw" "$1/live.pw.out" 2>/dev/null; fi
  rm -rf "${QE_WORKDIR:?}/$id"
}

relax_task() {
  local done_json=$EXP_OUT/$layer/$id.json a res start prev
  [ -f "$done_json" ] && { echo "already accepted: $done_json"; return 0; }
  RANKS=$NCPU
  for a in $(seq 1 "$MAX_ATTEMPTS"); do
    res=$EXP_OUT/attempts/$id/a$a start=$EXP_OUT/attempts/$id/start$a
    if [ ! -f "$res/$id.json" ] && [ ! -f "$res/live.pw.out" ]; then   # this attempt has not run in an earlier job
      rm -rf "$start"
      if [ "$a" = 1 ]; then
        seed "$(orig_pwout results_k2_full "$id")" "$start"             # the original relaxation, if it ever ran
      else
        seed "$(newest_pwout "$EXP_OUT/attempts/$id/a$((a - 1))")" "$start"
      fi
      if [ ! -f "$start/$id.json" ] && declare -F prep_task >/dev/null; then prep_task "$idx" "$id" "$start"; fi
      qe_cmd "$res" "$start" "$RANKS"
      echo "[$(date +%F' '%T)] $id attempt $a: ${QE_CMD[*]}"
      attempt "$res"
      [ -f "$start/$id.json" ] || scf0_check "$(newest_pwout "$res")"     # same start as the k2 single point
    else                                                                   # ran in an earlier job: keep its MPI layout
      prev=$(ranks_of "$(newest_pwout "$res")"); RANKS=${prev:-$NCPU}
    fi
    if [ "$a" -ge "$passes" ] && accepted "$res/$id.json"; then
      mkdir -p "$EXP_OUT/$layer" && cp "$res/$id.json" "$res/$id.pw.out" "$EXP_OUT/$layer/"
      echo "accepted: $done_json (attempt $a)"; return 0
    fi
  done
  echo "NOT CONVERGED: $id after $MAX_ATTEMPTS attempts (see $EXP_OUT/attempts/$id). Resubmit with MAX_ATTEMPTS=$((MAX_ATTEMPTS + 2)) to continue from the last geometry."
  return 1
}

dry_run() {
  echo "ENV DATA_ROOT=$DATA_ROOT OUT_ROOT=$OUT_ROOT MATSCI_SRC=$MATSCI_SRC QE_PYTHON=$QE_PYTHON LOCAL_TMP=$LOCAL_TMP"
  echo "ENV DFT_DIR=$DFT_DIR DFT_PLAN=$DFT_PLAN QE_BIN=$QE_BIN KSPACING=$KSPACING CALC=$CALC OMP_NUM_THREADS=$OMP_NUM_THREADS"
  echo "ENV PROTO_PREV=$PROTO_PREV MAX_ATTEMPTS=$MAX_ATTEMPTS NCPU=$NCPU ALT_RANKS=$ALT_RANKS MAX_FINAL_JUMP=$MAX_FINAL_JUMP"
  local t
  for t in "${!TASKS[@]}"; do
    [ -n "${SLURM_ARRAY_TASK_ID:-}" ] && [ "$t" != "$SLURM_ARRAY_TASK_ID" ] && continue
    read -r idx id layer nstep passes <<< "${TASKS[$t]}"
    QE_WORKDIR="$LOCAL_TMP/qe_<jobid>_$t"
    local start=$EXP_OUT/attempts/$id/start1
    echo "JOB task=$t index=$idx id=$id layer=$layer NSTEP=$nstep passes=$passes"
    echo "CMD [if the file exists] $QE_PYTHON $EXP_DIR/start_geom.py from-pwout $(orig_pwout results_k2_full "$id") $DFT_PLAN $idx $start"
    declare -F prep_task >/dev/null && prep_task "$idx" "$id" "$start"   # [only if no restart geometry was written]
    qe_cmd "$EXP_OUT/attempts/$id/a1" "$start" "$NCPU"
    echo "CMD ${QE_CMD[*]}"
    echo "THEN [if no restart geometry] first SCF vs $(orig_pwout results_k2 "$id") to 1e-5 Ry -> SCF0_MATCH/MISMATCH in $EXP_OUT/scf0_check.txt"
    echo "THEN accept if energy + no SCF failure + 'bfgs converged' and no 'bfgs failed' in pw.out + final energy < $MAX_FINAL_JUMP eV/atom" \
         "above the run minimum (and attempt >= $passes): copy to $EXP_OUT/$layer/; else restart attempts 2..$MAX_ATTEMPTS from" \
         "start_geom.py from-pwout <previous pw.out> (MPI layout flips only after a first-SCF death)"
  done
  local c
  for c in "${REACTIONS[@]}"; do echo "REACTION $c"; done
  post
}

main() {
  if in_data_orig "$EXP_OUT"; then echo "refusing: OUT_ROOT ($OUT_ROOT) is inside an original DATA_ROOT subfolder (${DATA_ORIG_DIRS[*]})"; exit 2; fi
  if [ "${DRY_RUN:-0}" = 1 ]; then dry_run; exit 0; fi
  local t=${SLURM_ARRAY_TASK_ID:?submit with ./submit.sh $ID (array job)} rc
  read -r idx id layer nstep passes <<< "${TASKS[$t]}"
  QE_WORKDIR=$LOCAL_TMP/qe_${SLURM_JOB_ID}_$t
  mkdir -p "$EXP_OUT" "$QE_WORKDIR"
  trap 'rm -rf "$QE_WORKDIR"' EXIT
  echo "$ID task $t on $(hostname): plan job $idx ($id), $NCPU CPUs, layer $layer, NSTEP $nstep, passes $passes"
  env | grep -E '^(DFT_DIR|DFT_PLAN|QE_BIN|QE_PYTHON|KSPACING|CALC|DATA_ROOT|OUT_ROOT|OMP_NUM_THREADS)=' | sort
  "$QE_PYTHON" -c 'import json, sys; j = json.load(open(sys.argv[1]))["jobs"][int(sys.argv[2])]; sys.exit(0 if j["id"] == sys.argv[3] else "plan mismatch: index %s is %s" % (sys.argv[2], j["id"]))' \
    "$DFT_PLAN" "$idx" "$id" || exit 2
  relax_task; rc=$?
  (flock 9; post) 9>"$EXP_OUT/.post.lock"
  exit $rc
}
