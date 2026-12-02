"""E04: judge audit of one new GA run, with the original code, into the files the paper tables are built from.

  per-elite rows  <prefix>.rows2.csv           = ood/audit_d0/rows2.csv schema (audit2.py:46-48, 66-68)
  seed level      <prefix>.seed_level_v2.csv   = ood/paper2/gen/seed_level_v2.csv.gz schema (assets2.py:15-22, 47-51)

The judge hull and process() are not copied: audit2.py:1-49 (which loads rlenv/anD.py) is executed as is.
usage: audit_one.py <run.jsonl> <output prefix> [--expect <seed_level_v2 reference>]
       env: MATSCI_SRC, GA_DATA_DIR, GA_AND_PY, GA_AUDIT_OUT
Exits 1 (AUDIT_FAIL) unless the run gives every seed-level cell a complete run has. With --expect (the E04 control)
it also exits 1 (AUDIT_CONTROL_MISMATCH) unless st and st_strict equal the reference cells to 1e-9.
"""
import os
import re
import sys

import numpy as np
import pandas as pd

LNS = {"La", "Ce", "Pr", "Nd", "Pm", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho", "Er", "Tm", "Yb", "Lu"}


def seed_level_v2(R):
    """assets2.py:15-22 and 47-51, unchanged: per (run, arm, gen, seed) means over the (elite, judge) rows, n >= 60."""
    R = R[~R.run.str.endswith("_30gen")].copy()
    ELS = lambda f: set(re.findall(r"[A-Z][a-z]?", f))
    R["ln"] = R.formula.map(lambda f: bool(ELS(f) & LNS))
    R["wreg"] = R.formula.map(lambda f: "W" in ELS(f) and bool(ELS(f) & {"O", "F"}))
    R["st"] = R["true"] <= 0; R["st_strict"] = R.st & ~R.ureg; R["st_w"] = R.st & ~R.wreg; R["st_noln"] = R.st_strict & ~R.ln
    S = R.groupby(["run", "arm", "gen", "seed"]).agg(st=("st", "mean"), st_strict=("st_strict", "mean"), st_w=("st_w", "mean"),
          st_noln=("st_noln", "mean"), ureg=("ureg", "mean"), ln=("ln", "mean"), proxy=("proxy_eh", "mean"),
          claim=("proxy_eh", lambda x: np.mean(x <= 0)), n=("st", "size")).reset_index()
    return S[S.n >= 60]


def expected_cells(run_file):
    """Seed-level cells of a complete run: arms x checkpoints. expB runs log both arms, expD (fuzzing) runs only the
    adaptive arm (expD.py:311); 12-gen runs have checkpoints 0,2,4,8,12, the _g30 runs nine (make_params.py:5)."""
    b = os.path.basename(run_file)
    return (1 if b.startswith("expD_") else 2) * (9 if "_g30_" in b else 5)


def compare(S, reference, tol=1e-9):
    """Control: every cell of S must exist in the reference seed-level file with the same st and st_strict."""
    m = S.merge(pd.read_csv(reference), on=["run", "arm", "gen", "seed"], how="left", suffixes=("", "_ref"))
    diff = max(float((m[c] - m[c + "_ref"]).abs().max()) for c in ("st", "st_strict"))
    return len(m) == len(S) and m.st_ref.notna().all() and diff <= tol, diff


if __name__ == "__main__":
    run_file, prefix = sys.argv[1], sys.argv[2]          # read before audit2.py resets sys.argv
    expect = sys.argv[4] if len(sys.argv) == 5 and sys.argv[3] == "--expect" else None
    if not os.path.exists(run_file): sys.exit(f"AUDIT_FAIL: missing run file {run_file}")
    src = open(os.path.join(os.environ["MATSCI_SRC"], "ood/audit_d0/audit2.py")).read()
    head, sep, _ = src.partition("\nfiles = sorted(")
    assert sep, "audit2.py changed: cannot find its file loop"
    exec(head)                                           # audit2.py:1-49: judge hull (anD.py), run_name(), process()
    name, seed = run_name(run_file)
    if name is None: sys.exit(f"AUDIT_FAIL: {run_file} is not a GA run file name audit2.py accepts")
    rows = process(run_file, name)
    if not rows: sys.exit(f"AUDIT_FAIL: no judged rows in {run_file} (run unfinished, or fuzzlog missing)")
    d = pd.DataFrame(rows).drop_duplicates(["run", "seed", "arm", "gen", "gold", "formula"])   # audit2.py:66-68
    d["st"] = d.true <= 0; d["st_strict"] = d.st & ~d.ureg
    os.makedirs(os.path.dirname(prefix) or ".", exist_ok=True)
    d.to_csv(prefix + ".rows2.csv", index=False)
    if d.run.str.endswith("_30gen").any():                # audit2.py:30,46 labels a file without gen-12 rows as legacy
        sys.exit(f"AUDIT_FAIL: {name} seed {seed} has no generation-12 rows (truncated); "
                 f"a complete run has {expected_cells(run_file)} seed-level cells")
    S = seed_level_v2(pd.read_csv(prefix + ".rows2.csv"))  # assets2.py reads rows2.csv back the same way
    S.to_csv(prefix + ".seed_level_v2.csv", index=False)
    if len(S) != expected_cells(run_file):              # a truncated run, or cells with < 60 judged rows
        sys.exit(f"AUDIT_FAIL: {name} seed {seed} has {len(S)} seed-level cells, a complete run has {expected_cells(run_file)}")
    print(f"AUDIT_OK {name} seed {seed}: {len(d)} rows, {len(S)} seed-level cells -> {prefix}.*", flush=True)
    if expect:
        ok, diff = compare(S, expect)
        print(f"AUDIT_CONTROL_{'MATCH' if ok else 'MISMATCH'} {name} seed {seed}: max |diff| st/st_strict {diff:.1e} vs {expect}", flush=True)
        sys.exit(0 if ok else 1)
