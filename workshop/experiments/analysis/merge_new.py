"""Fold cluster outputs into the analyses, in memory, and re-run R1-R9.

  uv run --no-project --with pandas --with numpy --with scipy --with pyarrow \
      python merge_new.py --incoming /path/to/incoming [--out results/merged] [--exclude NAME ...] [--pool-e05]

--incoming may be a copy of the whole $OUT_ROOT. Files are found anywhere under it by name (E04 writes
$OUT_ROOT/E04/<E01|E02|E03|E05>/<stem>.<kind>.csv):
  GA  (E04)      *seed_level*.csv[.gz]  exact column set of ood/paper2/gen/seed_level_v2.csv.gz, the file Table 1 is built
                                        from (NOT ood/audit_d0/seed_level.csv, an older partial audit).
                 *rows2*.csv[.gz]       per-elite rows, column set of audit2.py's rows2.csv (= the first 17 columns of key R
                                        of ood/paper2/gen/figstate.pkl.gz). Only these feed the tolerance / judge-rule
                                        variants of R1-R2 for new seeds. Where both files cover a key they must agree.
  RL  (E08)      rl_<orb|orbm|def2|def2m>_s<seed>/eval_rl.csv[.gz]   exact column set of cf/rl_*/eval_rl.csv.gz
  DFT (E09/E10)  results_k2/*.json, results_k2_full/*.json           keys as in dft/results_k2*/ (pre-relaxed / relaxed)
                 dft_plan*.json                                       {"jobs": [...], "candidates": [...]} to add
Always skipped: any path with a folder named "control" (re-evaluations of original runs, e.g. E08/control, E04/control)
and, unless --pool-e05, any path with a folder named "E05". E05 is the preregistered replication (ga/PREREG.md): its GA
files are always loaded separately for R9; --pool-e05 also pools them into R1-R8, which PREREG.md calls exploratory.
--exclude adds folder names to skip. The repo's files are never written. A column-set mismatch, a non-numeric value or
non-boolean flag, a value outside its domain (arm, judge, run name, missing `true`), an unknown RL run folder or a key
that already exists raises SchemaError. The one allowed overlap: a DFT result may replace an existing record of the same
id that has no energy (a failed relaxation being re-run)."""
import argparse
import fnmatch
import glob
import json
from pathlib import Path

import pandas as pd

import lib

ROWS2_COLS = ["run", "seed", "arm", "gen", "gold", "formula", "proxy_eh", "gold_eh", "ref", "n_eval", "n_fuzz", "true",
              "ureg", "hasF", "hasCl", "st", "st_strict"]                       # audit2.py:46-48, 67-68
ALWAYS_EXCLUDE = ["control"]
ARMS, JUDGES = {"adaptive", "passive"}, {"orb", "mattersim"}


class SchemaError(ValueError):
    pass


def _find(root, pattern, exclude=()):
    root = Path(root)
    hits = sorted(Path(p) for p in glob.glob(str(root / "**" / pattern), recursive=True))
    return [p for p in hits if p.is_file() and not _under(p, root, exclude)]


def _under(p, root, names):
    return any(fnmatch.fnmatch(part, e) for part in p.relative_to(root).parts[:-1] for e in names)


def read_checked(path, cols, what, numeric=(), booleans=()):
    d = pd.read_csv(path)
    if set(d.columns) != set(cols):
        raise SchemaError(f"{path}: {what} columns differ from the existing file. missing {sorted(set(cols) - set(d.columns))}, "
                          f"unexpected {sorted(set(d.columns) - set(cols))}")
    if d.empty: raise SchemaError(f"{path}: no rows")
    for c in numeric:
        try: d[c] = pd.to_numeric(d[c], errors="raise")
        except (ValueError, TypeError) as e: raise SchemaError(f"{path}: column {c!r} is not numeric ({e})")
    for c in booleans:
        m = d[c].map({True: True, False: False, "True": True, "False": False})
        if m.isna().any(): raise SchemaError(f"{path}: column {c!r} must hold True/False, got {sorted(set(d[c][m.isna()].astype(str)))[:3]}")
        d[c] = m.astype(bool)
    return d[list(cols)]


def check_domain(d, path, known_runs, nonnull=(), judge=False):
    bad = []
    for col, allowed in [("arm", ARMS), ("run", known_runs)] + ([("gold", JUDGES)] if judge else []):
        off = sorted(set(d[col][~d[col].isin(allowed)].astype(str)))
        if off: bad.append(f"{col} outside {sorted(allowed) if len(allowed) < 6 else 'the known run names'}: {off[:3]}")
    for col in nonnull:
        if d[col].isna().any(): bad.append(f"{int(d[col].isna().sum())} missing values in {col!r}")
    if bad: raise SchemaError(f"{path}: " + "; ".join(bad))


def _key_clash(new, old, key, what):
    clash = set(map(tuple, new[key].values)) & set(map(tuple, old[key].values))
    if clash: raise SchemaError(f"{what}: {len(clash)} incoming keys already exist, e.g. {sorted(clash)[:3]}")
    dup = new.duplicated(key)
    if dup.any(): raise SchemaError(f"{what}: duplicate keys within incoming files, e.g. {new[dup][key].values.tolist()[:3]}")


def _json_schema(records):
    keys = [set(r) for r in records]
    return set.intersection(*keys), set.union(*keys)


def read_ga(seed_paths, row_paths, base_S, base_R):
    """Validated GA seed-level and per-elite frames (or None), with no key overlap with the base data."""
    known = set(base_R.run) | set(base_S.run)
    S = R = None
    if seed_paths:
        num = [c for c in lib.SEED_COLS if c not in ("run", "arm")]
        parts = [read_checked(x, lib.SEED_COLS, "GA seed-level", num) for x in seed_paths]
        for x, d in zip(seed_paths, parts): check_domain(d, x, known, nonnull=num)
        S = pd.concat(parts, ignore_index=True)
        _key_clash(S, base_S, lib.KEY, "GA seed-level")
    if row_paths:
        parts = [read_checked(x, ROWS2_COLS, "GA per-elite (rows2)", ["seed", "gen", "proxy_eh", "gold_eh", "true"],
                              ["ureg", "hasF", "hasCl", "st", "st_strict"]) for x in row_paths]
        for x, d in zip(row_paths, parts): check_domain(d, x, known, nonnull=["seed", "gen", "formula", "true"], judge=True)
        R = pd.concat(parts, ignore_index=True)
        _key_clash(R, base_R, ["run", "seed", "arm", "gen", "gold", "formula"], "GA per-elite")
    return S, R


def collect(incoming, exclude=(), pool_e05=False):
    """Read and validate everything under `incoming`; return keyword arguments for lib.Data.load and the files used."""
    root = Path(incoming)
    skip = list(ALWAYS_EXCLUDE) + list(exclude) + ([] if pool_e05 else ["E05"])
    find = lambda pattern: _find(root, pattern, skip)
    out, files = {}, []
    control = [p for p in _find(root, "*") if _under(p, root, ALWAYS_EXCLUDE)]
    if control: print(f"skipped {len(control)} control output file(s): " + ", ".join(str(p.relative_to(root)) for p in control[:5])
                      + (" ..." if len(control) > 5 else ""), flush=True)
    base_S, base_R = pd.read_csv(lib.SEED_LEVEL), lib._read_figstate_rows()
    # ---- GA (pooled into R1-R8)
    sp, rp = find("*seed_level*.csv*"), find("*rows2*.csv*")
    S, R = read_ga(sp, rp, base_S, base_R)
    if S is not None: out["extra_seed_level"] = S
    if R is not None: out["extra_elites"] = R
    files += sp + rp
    # ---- E05, always loaded on its own for R9 (seeds 30-39 never overlap the base data)
    e05 = lambda pattern: [p for p in _find(root, pattern, list(ALWAYS_EXCLUDE) + list(exclude)) if _under(p, root, ["E05"])]
    S5, R5 = read_ga(e05("*seed_level*.csv*"), e05("*rows2*.csv*"), base_S, base_R)
    if S5 is not None: out["e05_seed_level"] = S5
    if R5 is not None: out["e05_elites"] = R5
    # ---- RL
    p = find("eval_rl.csv*")
    if p:
        existing = sorted(glob.glob(str(lib.CF / "rl_*_s*" / "eval_rl.csv.gz")))
        heads = {tuple(pd.read_csv(x, nrows=0).columns) for x in existing}
        if len(heads) != 1: raise SchemaError(f"existing eval_rl.csv files disagree on columns: {heads}")
        cols = list(heads.pop())
        runs_old, frames = {Path(x).parent.name for x in existing}, []
        flags = [c for c in ("ureg", "hasF", "hasCl", "hasN") if c in cols]
        for x in p:
            run = x.parent.name
            m = lib.RL_RUN.match(run)
            if not m: raise SchemaError(f"{x}: parent folder {run!r} must be rl_<orb|orbm|def2|def2m>_s<seed>")
            if run in runs_old: raise SchemaError(f"{x}: run {run} already exists in cf/")
            d = read_checked(x, cols, "RL eval_rl", [c for c in cols if c not in ["formula"] + flags], flags)
            d.insert(0, "run", run); d.insert(1, "arm", lib.RL_ARMS[m.group(1)]); d.insert(2, "seed", int(m.group(2)))
            frames.append(d)
        if len({f.run.iloc[0] for f in frames}) != len(frames): raise SchemaError("two incoming eval_rl.csv files for the same run")
        out["extra_rl"] = pd.concat(frames, ignore_index=True); files += p
    # ---- DFT results
    for tier, kw in [("results_k2", "extra_pre"), ("results_k2_full", "extra_full")]:
        p = [x for x in find("*.json") if x.parent.name == tier]
        if not p: continue
        base = lib._load_json_dir(lib.DFT / tier)
        req, allowed = _json_schema(base.values())
        new = {}
        for x in p:
            r = json.load(open(x))
            if not (req <= set(r) <= allowed):
                raise SchemaError(f"{x}: keys differ from dft/{tier}/*.json. missing {sorted(req - set(r))}, unexpected {sorted(set(r) - allowed)}")
            if r["id"] in base and "energy_per_atom" in base[r["id"]]:
                raise SchemaError(f"{x}: {r['id']} already has an energy in dft/{tier}/")
            if r["id"] in new: raise SchemaError(f"{x}: {r['id']} appears twice in incoming {tier}")
            new[r["id"]] = r
        out[kw] = new; files += p
    # ---- DFT plan additions
    p = find("dft_plan*.json")
    if p:
        plan = json.load(open(lib.DFT / "dft_plan.json"))
        extra = {"jobs": [], "candidates": []}
        for x in p:
            add = json.load(open(x))
            for k in ("jobs", "candidates"):
                req, allowed = _json_schema(plan[k])
                ids = {r["id"] for r in plan[k]} | {r["id"] for r in extra[k]}
                for r in add.get(k, []):
                    if not (req <= set(r) <= allowed): raise SchemaError(f"{x}: a {k[:-1]} entry has keys {sorted(r)}; expected {sorted(req)}")
                    if r["id"] in ids: raise SchemaError(f"{x}: {k[:-1]} {r['id']} already exists")
                    extra[k].append(r)
        out["extra_plan"] = extra; files += p
    e05_files = e05("*seed_level*.csv*") + e05("*rows2*.csv*")
    if not files and not e05_files: raise SchemaError(f"nothing recognised under {incoming} (skipping folders {skip})")
    return out, files, e05_files, control


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--incoming", required=True, help="folder holding cluster outputs, e.g. a copy of $OUT_ROOT (searched recursively)")
    ap.add_argument("--out", default=str(lib.RESULTS / "merged"), help="where merged R1-R9 results go")
    ap.add_argument("--exclude", nargs="*", default=[], help="extra folder names to skip (control/ is always skipped)")
    ap.add_argument("--pool-e05", action="store_true", help="also pool E05 into R1-R8 (exploratory per ga/PREREG.md)")
    a = ap.parse_args(argv)
    extras, files, e05_files, control = collect(a.incoming, a.exclude, a.pool_e05)
    prov = (f"repo snapshot + {len(files)} incoming files from {a.incoming}; "
            + ("E05 POOLED into R1-R8 (exploratory, ga/PREREG.md)" if a.pool_e05 else "E05 not pooled (R9 only)")
            + f"; {len(e05_files)} E05 files for R9; {len(control)} control files skipped")
    print(prov, flush=True)
    data = lib.Data.load(**extras, provenance=prov)
    listing = ([str(f) for f in files] + [f"(E05, R9{' and pooled' if a.pool_e05 else ' only'}) {f}" for f in e05_files]
               + [f"(skipped, control) {f}" for f in control])
    lib.run_all(data, a.out, inputs=listing)
    return data


if __name__ == "__main__":
    main()
