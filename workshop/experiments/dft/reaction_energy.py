"""Reaction energy dE (eV/atom) of dft_plan.json candidates against their decomposition products, computed exactly as
dft/analyze_dft.py does:
  dft_dE     = E(cand) - sum_i x_i E(product_i), per-atom energies from results_k2 only ("pre-relaxed" column of Table 8)
  dE_relaxed = the same, but any results_k2_full JSON that has an energy overrides the k2 energy of that job id
Rerun folders are layered on top of the original ones (later folder wins, and only if its JSON has an energy), so the
original data are read, never written. dE_anion (MP2020 anion term, needs pymatgen) is not computed.

Report-only check (--flag-above, default 0.01 eV/atom): a relaxed energy that lies more than this above the same job's
k2 single point cannot be a relaxation of it, and is named in the "flags" column. Nothing is substituted, so the numbers
stay analyze_dft.py's; exclude a known-bad record explicitly with --drop-full. In the original data the flag fires only
for Ni7W2 (alex_agm014504527, +0.881 eV/atom; QE printed "bfgs failed", run_qe.py still set bfgs_converged=True), which
E10's post-step drops (README, deviation D1).

  python reaction_energy.py --plan dft_plan.json --k2 DATA/results_k2 [more...] --full DATA/results_k2_full [more...]
                            [--candidates ID ...] [--drop-full JOB_ID ...] [--flag-above EV] [--out table.csv]
"""
import argparse, csv, glob, json, os, sys


def layered(dirs, first_any):
    """id -> result JSON (+ _src). The first folder is taken as is (as analyze_dft does); later folders override only
    with JSONs that carry an energy, so a failed rerun never hides an original value."""
    out = {}
    for n, d in enumerate(dirs):
        for f in sorted(glob.glob(os.path.join(d, "*.json"))):
            r = json.load(open(f))
            if (n == 0 and first_any) or "energy_per_atom" in r:
                out[r["id"]] = dict(r, _src="/".join(os.path.normpath(d).split(os.sep)[-2:]))
    return out


def reaction_energies(plan, k2_dirs, full_dirs, candidates=None, drop_full=(), flag_above=0.01):
    res = layered(k2_dirs, first_any=True)
    full = {i: r for i, r in layered(full_dirs, first_any=False).items() if i not in set(drop_full)}
    flags = {i: f"{i}: relaxed {r['energy_per_atom'] - res[i]['energy_per_atom']:+.3f} eV/atom above its k2 SCF"
             for i, r in full.items()
             if i in res and "energy_per_atom" in res[i] and r["energy_per_atom"] > res[i]["energy_per_atom"] + flag_above}
    jobs = {j["id"]: j for j in plan["jobs"]}
    rows = []
    for c in plan["candidates"]:
        if candidates and c["id"] not in candidates:
            continue
        need = [c["id"]] + [p for p, _ in c["products"]]
        ok = all(i in res and "energy_per_atom" in res[i] for i in need)
        row = dict(id=c["id"], cat=c["cat"], formula=c["formula"], proxy_eh=c["proxy_eh"], gold_eh=c["gold_vs_alex"], complete=ok,
                   products=" + ".join(f"{a:.2f} {jobs[p]['formula']}" for p, a in c["products"]))
        if ok:
            best = lambda i: full[i] if i in full else res[i]
            row.update(
                dft_dE=res[c["id"]]["energy_per_atom"] - sum(a * res[p]["energy_per_atom"] for p, a in c["products"]),
                dE_relaxed=best(c["id"])["energy_per_atom"] - sum(a * best(p)["energy_per_atom"] for p, a in c["products"]),
                n_relaxed=f"{sum(i in full for i in need)}/{len(need)}",
                converged=all(res[i]["bfgs_converged"] for i in need),           # analyze_dft's flag (k2 runs)
                relaxed_converged=all(best(i)["bfgs_converged"] for i in need),  # same flag for the energies in dE_relaxed
                sources=" ".join(f"{i}={best(i)['_src']}" for i in need),
                flags="; ".join(flags[i] for i in need if i in flags))
        rows.append(row)
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--k2", nargs="+", required=True, help="results_k2 folders, original first")
    ap.add_argument("--full", nargs="*", default=[], help="results_k2_full folders, original first")
    ap.add_argument("--candidates", nargs="*", help="candidate ids (default: all)")
    ap.add_argument("--drop-full", nargs="*", default=[], help="job ids whose results_k2_full energy must not be used")
    ap.add_argument("--flag-above", type=float, default=0.01, help="eV/atom; report-only, nothing is substituted")
    ap.add_argument("--out", help="CSV to write")
    a = ap.parse_args()
    rows = reaction_energies(json.load(open(a.plan)), a.k2, a.full, a.candidates, a.drop_full, a.flag_above)
    if a.candidates and len(rows) != len(a.candidates):
        sys.exit(f"unknown candidate ids: {set(a.candidates) - {r['id'] for r in rows}}")
    for r in rows:
        f = lambda k: f"{r[k]:+.3f}" if k in r else "   n/a"
        print(f"{r['formula']:>10} {r['id']:<44} dE_pre {f('dft_dE')}  dE_relaxed {f('dE_relaxed')}  "
              f"relaxed {r.get('n_relaxed', '-')}  converged {r.get('relaxed_converged', '-')}  {r.get('flags', '')}")
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        keys = ["id", "cat", "formula", "proxy_eh", "gold_eh", "complete", "dft_dE", "dE_relaxed", "n_relaxed", "converged",
                "relaxed_converged", "flags", "products", "sources"]
        with open(a.out, "w", newline="") as fh:
            w = csv.DictWriter(fh, keys)
            w.writeheader()
            w.writerows(rows)
        print("wrote", a.out)


if __name__ == "__main__":
    main()
