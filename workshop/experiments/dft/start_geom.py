"""Write a start-geometry JSON that dft/run_qe.py picks up through PREVDIR (it reads "final_atoms" from <dir>/<id>.json).

  start_geom.py from-pwout <pw.out> <plan.json> <job index> <out dir>
      Last geometry whose SCF converged in a (possibly crashed, cancelled or unconverged) pw.x relax/vc-relax output.
      This is how the original protocol chained relaxations (PREVDIR), extended to runs that died without a JSON.
      Writes nothing if no ionic step after the input converged (run_qe.py then falls back to the protocol start);
      exits 3 if not even the first SCF converged, so the caller can retry with a different MPI layout.
  start_geom.py rocksalt <plan.json> <job index> <out dir>
      E11 only: the same two-atom rock-salt cell with its lattice made exactly cubic at the original volume (removes
      the 0.05% noise in the Alexandria MnO cell that broke QE's symmetry check in the original vc-relax).
"""
import json, os, re, sys
import numpy as np


def last_converged_geometry(text):
    """(cell, positions) in Angstrom of the last ionic step with a converged SCF, or None if that is the input geometry."""
    last_e = text.rfind("\n!    total energy")
    if last_e < 0:
        return None
    blocks = list(re.finditer(r"^CELL_PARAMETERS \((\w+)\)\n((?:.*\n){3})\s*\nATOMIC_POSITIONS \((\w+)\)\n((?:[A-Z][a-z]?\w*\s+\S+\s+\S+\s+\S+.*\n)+)",
                              text[:last_e], re.M))
    if not blocks:
        return None          # only the input geometry converged: nothing newer than the protocol start
    b = blocks[-1]
    assert b.group(1) == "angstrom" and b.group(3) == "angstrom", "run_qe.py inputs are written in Angstrom"
    cell = [[float(x) for x in line.split()] for line in b.group(2).splitlines()]
    labels, pos = zip(*[(l.split()[0], [float(x) for x in l.split()[1:4]]) for l in b.group(4).splitlines()])
    return cell, list(pos), [re.sub(r"\d+$", "", s) for s in labels]


def write(out_dir, job, cell, positions, note):
    os.makedirs(out_dir, exist_ok=True)
    rec = {"id": job["id"], "start_note": note,
           "final_atoms": {"numbers": job["atoms"]["numbers"], "positions": positions, "cell": cell, "pbc": [True] * 3}}
    json.dump(rec, open(os.path.join(out_dir, job["id"] + ".json"), "w"))
    print(f"start geometry for {job['id']}: {note} -> {out_dir}")


def main(argv):
    mode = argv[0]
    if mode == "from-pwout":
        pwout, plan, idx, out_dir = argv[1:5]
        job = json.load(open(plan))["jobs"][int(idx)]
        text = open(pwout, errors="replace").read()
        g = last_converged_geometry(text)
        if g is None:
            print(f"no converged ionic step after the input geometry in {pwout}; protocol start is kept")
            sys.exit(0 if "\n!    total energy" in text else 3)
        cell, pos, labels = g
        nums = job["atoms"]["numbers"]
        # run_qe.py keeps the plan's atom order (niggli_reduce only re-wraps), so species must pair up one-to-one
        assert len(labels) == len(nums) and all((labels[i] == labels[j]) == (nums[i] == nums[j])
                                                for i in range(len(nums)) for j in range(len(nums))), "atom order mismatch"
        write(out_dir, job, cell, pos, f"last converged geometry of {pwout}")
    elif mode == "rocksalt":
        plan, idx, out_dir = argv[1:4]
        job = json.load(open(plan))["jobs"][int(idx)]
        at = job["atoms"]
        c = np.array(at["cell"]["array"] if isinstance(at["cell"], dict) else at["cell"], dtype=float)
        p = np.array(at["positions"], dtype=float)
        lens = np.linalg.norm(c, axis=1)
        assert len(at["numbers"]) == 2 and np.ptp(lens) / lens.mean() < 0.01, "expects a 2-atom near-fcc cell"
        a = (4 * abs(np.linalg.det(c))) ** (1 / 3)              # conventional cubic edge at the same volume
        d = p[1] - p[0]                                           # nearest cation-anion distance must be a/2 (rock salt)
        dmin = min(np.linalg.norm(d + np.array([i, j, k]) @ c) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1))
        assert abs(dmin / (a / 2) - 1) < 0.02, f"not rock salt: cation-anion {dmin:.3f} vs a/2 {a / 2:.3f}"
        cell = (a / 2 * np.array([[0, 1, 1], [1, 0, 1], [1, 1, 0]])).tolist()
        write(out_dir, job, cell, [[0.0, 0.0, 0.0], [a / 2, a / 2, a / 2]],
              f"ideal rock salt, a = {a:.5f} A (same volume as the plan structure)")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
