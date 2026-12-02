# E04 output schema

E04 writes two files per new run, under `$OUT_ROOT/E04/<E01|E02|E03|E05>/<run file stem>`:

| File | Matches | One row per |
|---|---|---|
| `<stem>.rows2.csv` | `ood/audit_d0/rows2.csv`, written by `audit2.py:68`. It is not in the snapshot; its columns are the first 17 columns of key `R` in `ood/paper2/gen/figstate.pkl.gz`. | (run, seed, arm, gen, judge, elite) |
| `<stem>.seed_level_v2.csv` | `ood/paper2/gen/seed_level_v2.csv.gz`, the Table 1 input written by `assets2.py:52`. | (run, arm, gen, seed), keeping only cells with `n >= 60` |

## Columns

- **rows2:** run, seed, arm, gen, gold, formula, proxy_eh, gold_eh, ref, n_eval, n_fuzz, true, ureg, hasF, hasCl, st, st_strict
- **seed_level_v2:** run, arm, gen, seed, st, st_strict, st_w, st_noln, ureg, ln, proxy, claim, n

## What the paper does not use

These are older, partial snapshots. Do not append to them:

- `audit_d0/rows.csv.gz` (v1 audit);
- `audit_d0/seed_level.csv`;
- `ood/stats_seed_level.csv`.

## How the files are produced

The rows come from `audit2.py:1-49`, run unchanged. That code loads the judge hull from `rlenv/anD.py` and applies `process()`.

The seed-level file is the aggregation in `assets2.py:15-22, 47-51`, copied into `ga/audit_one.py`. `tests/test_ga.py` checks the copy two ways:

- It rebuilds all 1,080 overlapping cells of `seed_level_v2.csv.gz` from `rows.csv.gz` to 1e-12.
- It runs `audit_one.py` end to end with a stub judge hull, so the column order is checked against the real code.

## Concatenating

- **Run names** are the existing ones: `fuzz_g30`, `mace_ensmax`, `mace_proxy`, `mace_ens`, `mace_proxy_refwbm`, `chgnet_proxy`. They come from `audit2.py:run_name`.
- **Keys:** every new (run, seed) key is absent from `seed_level_v2.csv.gz`, so appending adds rows and never replaces one. A test checks this.
- **Provenance:** the folder name (`E01`…`E05`) is the only record of which experiment a row came from. Keep it if you need it, for example as an extra column added after loading. Do not write it into these files.
- **E05 (seeds 30-39)** is the preregistered replication. Analyse it on its own first (`ga/PREREG.md`); pooling it with seeds 0-20 is exploratory.
- **Pairing:** a fuzzing run has no screening arm of its own. As in `assets2.py:56-61`, it pairs with `mace_ensmax` passive for the same seed. That is why E02 and E03 add `mace_ensmax` seeds 21-29 and 7.
