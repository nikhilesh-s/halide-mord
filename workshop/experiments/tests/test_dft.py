"""DFT reruns E09-E11: the jobs target the intended plan entries, keep each reaction's original cutoff tier and k-spacing,
and the post-step reproduces the paper's DFT numbers from the repo's result JSON.

Run locally (no cluster, no ASE needed):
  uv run --no-project --with pandas --with numpy --with scipy --with pytest pytest workshop/experiments/tests -q
"""

import functools
import json
import os
import re
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

EXP = Path(__file__).resolve().parents[1]
WS = EXP.parent
DFT = WS / "dft"
PLAN = json.loads((DFT / "dft_plan.json").read_text())
JOBS = {j["id"]: (i, j) for i, j in enumerate(PLAN["jobs"])}
CANDS = {c["id"]: c for c in PLAN["candidates"]}
SB2PT = "alex_agm003212182"

# experiment -> {plan index: formula}, and the cutoff tier each reaction ran at in the paper (B3)
TARGETS = {
    "E09": {38: "Sb2Pt", 79: "Pt4Sb8", 80: "Pt4Sb8", 98: "Pt4Sb8", 104: "Pt3Sb6"},
    "E10": {66: "Ni2W6O2", 161: "Ni4V6O", 169: "Cr8Fe2F", 173: "Fe4Mo3F4"},
    "E11": {176: "MnO", 177: "Mn6O2Te2", 174: "Mn3Te2O", 175: "Mn"},
}
TIER = {38: [60, 480], 79: [60, 480], 80: [60, 480], 98: [60, 480], 104: [60, 480], 66: [60, 480], 161: [60, 480],
        169: [90, 1080], 173: [90, 1080], 176: [65, 780], 177: [65, 780], 174: [65, 780], 175: [65, 780]}
REACTIONS = {
    "E09": {c["id"] for c in PLAN["candidates"] if SB2PT in dict(c["products"])},   # every reaction that uses Sb2Pt
    "E10": {"cand_A_Uhole_Ni2W6O2", "cand_U2_tier1_Ni4V6O", "cand_U2_tier2_Cr8Fe2F_e90", "cand_U2_tier2_Fe4Mo3F4_e90"},
    "E11": {"cand_U2_tier2_Mn6O2Te2_e65"},
}


@functools.lru_cache(maxsize=None)
def dry_run(eid, out_root="/scratch/out"):
    script = next((EXP / "dft").glob(f"{eid}_*.sbatch"))
    env = dict(os.environ, DRY_RUN="1", SLURM_SUBMIT_DIR=str(EXP), MATSCI_SRC=str(WS), DATA_ROOT="/data/root",
               OUT_ROOT=out_root, QE_PYTHON="/data/root/qeenv/bin/python", LOCAL_TMP="/node/tmp")
    env.pop("SLURM_ARRAY_TASK_ID", None)
    r = subprocess.run(["bash", str(script)], env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    jobs = [dict(kv.split("=", 1) for kv in l.split()[1:]) for l in r.stdout.splitlines() if l.startswith("JOB ")]
    envs = dict(kv.split("=", 1) for l in r.stdout.splitlines() if l.startswith("ENV ") for kv in l.split()[1:])
    reactions = {l.split()[1] for l in r.stdout.splitlines() if l.startswith("REACTION ")}
    return script, r.stdout, jobs, envs, reactions


@functools.lru_cache(maxsize=None)
def original_pwout_cutoffs():
    """{job id: (ecutwfc, ecutrho)} as actually run, from the k2 pw.out files in the repo's QE output archive."""
    out = {}
    with tarfile.open(DFT / "qe_outputs_workshop.tar.gz") as tf:
        for m in tf:
            if m.name.startswith("dft/results_k2/") and m.name.endswith(".pw.out"):
                head = tf.extractfile(m).read(20000).decode(errors="replace")
                w = re.search(r"kinetic-energy cutoff\s+=\s+([\d.]+)", head)
                r = re.search(r"charge density cutoff\s+=\s+([\d.]+)", head)
                out[Path(m.name).name[:-7]] = (float(w.group(1)), float(r.group(1)))
    return out


def k2(jid):
    return json.loads((DFT / "results_k2" / f"{jid}.json").read_text())


def reaction_members(cid):
    return [cid] + [p for p, _ in CANDS[cid]["products"]]


@pytest.mark.parametrize("eid", TARGETS)
def test_dry_run_targets_exactly_the_intended_plan_jobs(eid):
    script, _, jobs, _, reactions = dry_run(eid)
    got = {int(j["index"]): j["id"] for j in jobs}
    assert set(got) == set(TARGETS[eid]), got
    for i, jid in got.items():
        assert PLAN["jobs"][i]["id"] == jid and PLAN["jobs"][i]["formula"] == TARGETS[eid][i]
    assert [int(j["task"]) for j in jobs] == list(range(len(jobs)))
    array = re.search(r"^#SBATCH --array=0-(\d+)$", script.read_text(), re.M)
    assert array and int(array.group(1)) == len(jobs) - 1
    assert reactions == REACTIONS[eid]
    # completeness: every structure of these reactions without a usable original relaxation is (re)run here
    rerun = set(got.values())
    for cid in reactions:
        for jid in reaction_members(cid):
            n = len(JOBS[jid][1]["atoms"]["numbers"])
            full = DFT / "results_k2_full" / f"{jid}.json"
            relaxed = (full.exists() and "energy_per_atom" in json.loads(full.read_text())) if n > 4 else k2(jid)["bfgs_converged"]
            assert relaxed or jid in rerun, f"{eid}: {jid} ({JOBS[jid][1]['formula']}) has no relaxation and is not rerun"
    assert rerun <= {m for cid in reactions for m in reaction_members(cid)}, "job outside the target reactions"


@pytest.mark.parametrize("eid", TARGETS)
def test_jobs_keep_the_original_cutoff_tier_and_kspacing(eid):
    _, _, jobs, envs, reactions = dry_run(eid)
    assert envs["KSPACING"] == "0.25" and envs["CALC"] == "vc-relax"
    cut = original_pwout_cutoffs()
    tier = lambda jid: [float(x) for x in JOBS[jid][1].get("ecut", PLAN["ecut"])]   # exactly run_qe.py's rule
    for j in jobs:
        i, jid = int(j["index"]), j["id"]
        assert tier(jid) == TIER[i]
        assert list(cut[jid]) == TIER[i], f"{jid}: original k2 run used {cut[jid]}"
        assert k2(jid)["kspacing"] == 0.25
        natoms = len(JOBS[jid][1]["atoms"]["numbers"])
        assert j["NSTEP"] == ("80" if natoms <= 4 else "150")   # k2 small-cell pass / dft/full_relax.sh
        assert j["layer"] == ("results_k2" if natoms <= 4 else "results_k2_full")
    for cid in reactions:   # one tier per reaction, in the plan and in what was actually run
        assert len({tuple(tier(m)) for m in reaction_members(cid)} | {cut[m] for m in reaction_members(cid)}) == 1, cid


@pytest.mark.parametrize("eid", TARGETS)
def test_outputs_only_under_out_root(eid, tmp_path):
    _, out, _, envs, _ = dry_run(eid, str(tmp_path))
    written = re.findall(r"RESDIR=(\S+)", out) + re.findall(r"--out (\S+)", out) + re.findall(r"^CMD .*start_geom.py .* (\S+)$", out, re.M)
    assert written and all(p.startswith(f"{tmp_path}/{eid}/") for p in written), written
    assert "ak8686" not in out.replace(envs["DFT_PLAN"], "")
    assert envs["DFT_DIR"] == "/data/root/dft" and envs["DFT_PLAN"] == f"{WS}/dft/dft_plan.json"


@pytest.mark.parametrize("out_root,refused", [(None, False), ("/n/fs/scratch/ak8686/ood/x", True),
                                              ("/n/fs/scratch/ak8686/dft/", True)])
def test_out_root_guard_as_anish(out_root, refused):
    """Run as ak8686, whose scratch IS the original DATA_ROOT: the default OUT_ROOT (.../ak8686/matsci-rerun) must pass,
    an OUT_ROOT inside an original subfolder must be refused."""
    script = next((EXP / "dft").glob("E09_*.sbatch"))
    env = {k: v for k, v in os.environ.items() if k not in ("DATA_ROOT", "OUT_ROOT", "QE_PYTHON", "SLURM_ARRAY_TASK_ID")}
    env.update(DRY_RUN="1", SLURM_SUBMIT_DIR=str(EXP), MATSCI_SRC=str(WS), USER="ak8686", **({"OUT_ROOT": out_root} if out_root else {}))
    r = subprocess.run(["bash", str(script)], env=env, capture_output=True, text=True)
    assert (r.returncode, "refusing" in r.stdout) == ((2, True) if refused else (0, False)), r.stdout + r.stderr
    if not refused:
        assert "OUT_ROOT=/n/fs/scratch/ak8686/matsci-rerun " in r.stdout


# Table 8 as printed (main.tex:621-635): formula -> (dE pre-relaxed, dE relaxed or None for "running"/"--"), compared at
# the printed 2-decimal precision. Li3W8F pre-relaxed is the exception: printed +1.44 but the value is +1.4347 (double
# rounding via 1.435), so that cell is checked against the true value at 0.001 (TABLE8_EXACT).
TABLE8_EXACT = {"Li3W8F": 1.4347}
TABLE8 = {"Ni2W6O2": (0.54, None), "Li3W8F": (None, 0.52), "Cr2W6O2": (0.93, 0.47), "Sn2W6O2": (0.40, 0.29),
          "Tl2W6O2": (0.46, 0.36), "W6As2O2": (0.47, 0.28), "Ni6Sr4O": (0.17, 0.09), "Ni4V6O": (0.82, None),
          "Bi2Mo2F": (0.28, 0.20), "Fe4Mo3F4": (0.55, None), "Cr8Fe2F": (0.84, None), "NbSr2TiH6": (0.29, 0.29),
          "Mg2Pt4F4": (0.84, 0.75), "Na2Pt4F4": (0.64, 0.26), "AgF3N": (1.09, 1.05)}


def reaction_energy(*extra):
    out = subprocess.run([sys.executable, str(EXP / "dft" / "reaction_energy.py"), "--plan", str(DFT / "dft_plan.json"),
                          "--k2", str(DFT / "results_k2"), "--full", str(DFT / "results_k2_full"), *extra],
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    return out.stdout


@pytest.fixture(scope="module")
def rows(tmp_path_factory):
    csv_path = tmp_path_factory.mktemp("re") / "all.csv"
    reaction_energy("--out", str(csv_path))
    import csv
    return {r["id"]: r for r in csv.DictReader(open(csv_path))}


def test_reaction_energy_reproduces_table8(rows):
    t8 = {r["formula"]: r for r in rows.values() if r["cat"].startswith(("A_", "B_", "U2_tier"))}
    for formula, value in TABLE8_EXACT.items():
        assert abs(float(t8[formula]["dft_dE"]) - value) < 1e-3, (formula, t8[formula]["dft_dE"])
    for formula, (pre, rel) in TABLE8.items():
        r = t8[formula]
        if pre is not None:
            assert abs(float(r["dft_dE"]) - pre) <= 0.005 + 1e-9, (formula, r["dft_dE"])
        if rel is not None:
            assert abs(float(r["dE_relaxed"]) - rel) <= 0.005 + 1e-9, (formula, r["dE_relaxed"])
        else:   # "running"/"--": the candidate itself has no finished relaxation in the repo
            assert f"{r['id']}=dft/results_k2" in r["sources"]


def test_reaction_energy_matches_hand_values_and_table9_inputs(rows):
    # hand recomputations from the audit (final/code_dft.md) and the Sb2Pt reactions E09 revisits (details/dft.md)
    expect = {"cand_A_Uhole_Tl2W6O2": (0.457, 0.355), "cand_U2_tier1_Ni6Sr4O": (0.166, 0.093),
              "cand_C2_defense_stable_Pt4Sb8": (-0.171, -0.171), "cand_D3_passive_stable_Pt3Sb6": (-0.084, -0.084),
              "cand_A_Uhole_Ni2W6O2": (0.544, 0.318)}   # 0.318 = analyze_dft.py's spurious Ni7W2 pairing (audit D5)
    for cid, (pre, rel) in expect.items():
        assert abs(float(rows[cid]["dft_dE"]) - pre) < 1e-3 and abs(float(rows[cid]["dE_relaxed"]) - rel) < 1e-3, cid


def test_flag_is_report_only_and_fires_only_on_the_broken_ni7w2_relaxation(rows):
    flagged = {cid: r["flags"] for cid, r in rows.items() if r["flags"]}
    assert set(flagged) == {"cand_A_Uhole_Ni2W6O2"} and "alex_agm014504527: relaxed +0.881" in flagged["cand_A_Uhole_Ni2W6O2"]
    assert abs(float(rows["cand_A_Uhole_Ni2W6O2"]["dE_relaxed"]) - 0.318) < 1e-3   # flagged, not substituted
    # the substitution happens only where a post-step asks for it: E10 drops exactly this record
    _, out, _, _, _ = dry_run("E10")
    assert all("--drop-full alex_agm014504527 " in l for l in out.splitlines() if "reaction_energy.py" in l)
    assert not any("--drop-full" in l for eid in ("E11",) for l in dry_run(eid)[1].splitlines())


def test_drop_full_and_layering(tmp_path):
    out = reaction_energy("--candidates", "cand_A_Uhole_Ni2W6O2", "--drop-full", "alex_agm014504527")
    assert "dE_pre +0.544  dE_relaxed +0.544" in out
    # a rerun folder layered on top overrides by job id; one without an energy does not hide the original
    (tmp_path / "E09" / "results_k2_full").mkdir(parents=True)
    sb2pt = dict(k2(SB2PT), energy_per_atom=k2(SB2PT)["energy_per_atom"] - 0.2, calc="vc-relax")
    (tmp_path / "E09" / "results_k2_full" / f"{SB2PT}.json").write_text(json.dumps(sb2pt))
    (tmp_path / "E09" / "results_k2_full" / "cand_C2_defense_stable_Pt4Sb8.json").write_text(
        json.dumps({"id": "cand_C2_defense_stable_Pt4Sb8", "bfgs_converged": False}))
    out = reaction_energy(str(tmp_path / "E09" / "results_k2_full"), "--candidates", "cand_C2_defense_stable_Pt4Sb8")
    assert "dE_pre -0.171  dE_relaxed +0.029  relaxed 1/2" in out


def start_geom(*args):
    return subprocess.run([sys.executable, str(EXP / "dft" / "start_geom.py"), *args], capture_output=True, text=True)


@pytest.fixture(scope="module")
def pwouts(tmp_path_factory):
    d = tmp_path_factory.mktemp("pw")
    with tarfile.open(DFT / "qe_outputs_workshop.tar.gz") as tf:
        for m in tf:
            if m.name in ("dft/results_k2_full/cand_U2_tier1_Ni4V6O.pw.out", "dft/results_k2_full/cand_U2_tier2_Fe4Mo3F4_e90.pw.out"):
                (d / Path(m.name).name).write_bytes(tf.extractfile(m).read())
    return d


def test_restart_geometry_is_last_converged_step(pwouts, tmp_path):
    import numpy as np
    r = start_geom("from-pwout", str(pwouts / "cand_U2_tier1_Ni4V6O.pw.out"), str(DFT / "dft_plan.json"), "161", str(tmp_path))
    assert r.returncode == 0, r.stderr
    fa = json.loads((tmp_path / "cand_U2_tier1_Ni4V6O.json").read_text())["final_atoms"]
    assert abs(abs(np.linalg.det(fa["cell"])) - 242.71258) < 1e-4   # ionic step 13, the last one whose SCF converged
    assert fa["numbers"] == JOBS["cand_U2_tier1_Ni4V6O"][1]["atoms"]["numbers"]
    # Fe4Mo3F4 never converged an SCF: nothing written, exit 3 (retry with the other MPI layout)
    r = start_geom("from-pwout", str(pwouts / "cand_U2_tier2_Fe4Mo3F4_e90.pw.out"), str(DFT / "dft_plan.json"), "173", str(tmp_path))
    assert r.returncode == 3 and not (tmp_path / "cand_U2_tier2_Fe4Mo3F4_e90.json").exists()


def test_rocksalt_start_is_exact_and_volume_preserving(tmp_path):
    import numpy as np
    assert start_geom("rocksalt", str(DFT / "dft_plan.json"), "176", str(tmp_path)).returncode == 0
    fa = json.loads((tmp_path / "alex_agm002176638_e65.json").read_text())["final_atoms"]
    old = JOBS["alex_agm002176638_e65"][1]["atoms"]
    c, c0 = np.array(fa["cell"]), np.array(old["cell"]["array"] if isinstance(old["cell"], dict) else old["cell"])
    assert abs(abs(np.linalg.det(c)) - abs(np.linalg.det(c0))) < 1e-9
    lens = np.linalg.norm(c, axis=1)
    assert np.ptp(lens) < 1e-12 and np.allclose(c @ c.T / lens[0] ** 2, [[1, .5, .5], [.5, 1, .5], [.5, .5, 1]])   # fcc, 60 deg
    assert fa["numbers"] == old["numbers"] and np.allclose(fa["positions"][1], c.sum(0) / 2)   # anion at (a/2, a/2, a/2)


def test_run_qe_edits_are_path_overrides_only():
    old = subprocess.run(["git", "-C", str(WS), "show", "8064a8f:workshop/dft/run_qe.py"], capture_output=True, text=True)
    if old.returncode:
        pytest.skip("git history not available")
    new = (DFT / "run_qe.py").read_text().splitlines()
    changed = [l for l in new if l not in old.stdout.splitlines()]
    assert len(changed) == 4, changed
    for line in changed:   # each one reads an env var whose default is the original hard-coded path
        assert re.search(r'os\.environ\.get\("?\'?(DFT_DIR|QE_BIN|DFT_PLAN|QE_WORKDIR)', line), line
    for default in ['"/n/fs/scratch/ak8686/dft"', '"/n/fs/scratch/ak8686/qeenv/bin"', 'f"{DFT}/dft_plan.json"', "'/tmp/ak8686/qe'"]:
        assert any(default in l for l in changed), default


# ---------------------------------------------------------------------------------------------------------------------
# lib.sh driven end to end with a fake run_qe.py: it writes pw.out and the result JSON with run_qe.py's own flag logic
# (bfgs_converged = "bfgs converged" or "End final coordinates" in pw.out), following a per-job script of outcomes.
FAKE_RUN_QE = r'''
import json, os, sys
F = os.environ["FAKE_DIR"]
plan = json.load(open(os.environ["DFT_PLAN"])); job = plan["jobs"][int(sys.argv[-1])]; jid = job["id"]
RES, work, n = os.environ["RESDIR"], os.path.join(os.environ["QE_WORKDIR"], jid), int(os.environ["SLURM_CPUS_PER_TASK"])
os.makedirs(RES, exist_ok=True); os.makedirs(work, exist_ok=True)
cnt = f"{F}/cnt_{jid}"; k = int(open(cnt).read()) if os.path.exists(cnt) else 0; open(cnt, "w").write(str(k + 1))
beh = json.load(open(f"{F}/scenario.json"))[jid][k]
start = next((d for d in os.environ["PREVDIR"].split(":") if os.path.exists(f"{d}/{jid}.json")
              and "final_atoms" in json.load(open(f"{d}/{jid}.json"))), "plan")
open(f"{F}/calls.jsonl", "a").write(json.dumps({"id": jid, "ranks": n, "start": os.path.basename(start), "beh": beh}) + "\n")
sym = "X H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi".split()
nat = len(job["atoms"]["numbers"])
block = lambda i: ("CELL_PARAMETERS (angstrom)\n" + f"  {4 + 0.01 * i:.9f} 0.0 0.0\n  0.0 4.0 0.0\n  0.0 0.0 4.0\n\n"
                   "ATOMIC_POSITIONS (angstrom)\n" + "".join(f"{sym[z]}  {0.1 * j:.6f} {0.2 * j:.6f} {0.3 * j:.6f}\n"
                                                             for j, z in enumerate(job["atoms"]["numbers"])) + "\n")
bang = lambda e: f"!    total energy              =   {e:.8f} Ry\n"
e0 = -1000.0
out = f"     Program PWSCF v.7.5 starts\n     Number of MPI processes:                {n}\n"
if beh == "die_first_scf":
    out += "     convergence NOT achieved after 200 iterations: stopping\n"
else:
    steps = 2 if beh == "scf_fails_later" else 3
    for i in range(steps):
        out += bang(e0 - 0.001 * i) + block(i + 1)
    if beh == "scf_fails_later":
        out += "     convergence NOT achieved after 200 iterations: stopping\n"
    else:
        last = e0 - 0.001 * (steps - 1)
        out += ("     bfgs converged in  3 scf cycles and   2 bfgs steps\n" if beh == "converged" else
                "     bfgs failed after  3 scf cycles and   2 bfgs steps, convergence not achieved\n")
        out += "     End of BFGS Geometry Optimization\nBegin final coordinates\n" + block(steps) + "End final coordinates\n"
        out += bang(last + (0.003 * nat / 13.605693123 if beh == "bfgs_failed" else 0.0))   # 3 meV/atom: under MAX_FINAL_JUMP
open(f"{work}/pw.out", "w").write(out)
res = {"id": jid, "formula": job["formula"], "natoms": nat, "calc": "vc-relax", "returncode": 0,
       "bfgs_converged": "bfgs converged" in out or "End final coordinates" in out, "scf_failed": "convergence NOT achieved" in out}
if "!" in out and not res["scf_failed"]:
    e = float(out.rsplit("total energy", 1)[1].split()[1]) * 13.605693123
    res.update(energy=e, energy_per_atom=e / nat)
json.dump(res, open(f"{RES}/{jid}.json", "w")); os.system(f"cp {work}/pw.out {RES}/{jid}.pw.out")
'''


def run_task(tmp_path, script, task, scenario, k2_ref=None, orig_full=None, pre=None):
    """Run one array task of a real sbatch through lib.sh with the fake run_qe.py. Returns (stdout, calls, out dir)."""
    data, out, fake, node = tmp_path / "data" / "dft", tmp_path / "out", tmp_path / "fake", tmp_path / "node"
    for d in (data / "results_k2", data / "results_k2_full", data / "results", fake):
        d.mkdir(parents=True, exist_ok=True)
    (fake / "run_qe.py").write_text(FAKE_RUN_QE)
    (fake / "scenario.json").write_text(json.dumps(scenario))
    qepy = fake / "python"
    qepy.write_text(f'#!/bin/bash\ncase "$1" in */run_qe.py) shift; exec "{sys.executable}" "{fake}/run_qe.py" "$@";; '
                    f'*) exec "{sys.executable}" "$@";; esac\n')
    qepy.chmod(0o755)
    for jid, e in (k2_ref or {}).items():   # the original k2 single point the first-SCF check compares with
        (data / "results_k2" / f"{jid}.pw.out").write_text(f"!    total energy              =   {e:.8f} Ry\n")
    for jid, text in (orig_full or {}).items():
        (data / "results_k2_full" / f"{jid}.pw.out").write_text(text)
    if pre:
        pre(out)
    env = dict(os.environ, SLURM_SUBMIT_DIR=str(EXP), SLURM_ARRAY_TASK_ID=str(task), SLURM_JOB_ID="4242",
               SLURM_CPUS_PER_TASK="16", DATA_ROOT=str(tmp_path / "data"), OUT_ROOT=str(out), MATSCI_SRC=str(WS),
               QE_PYTHON=str(qepy), LOCAL_TMP=str(node), FAKE_DIR=str(fake))
    env.pop("DRY_RUN", None)
    r = subprocess.run(["bash", str(next((EXP / "dft").glob(f"{script}_*.sbatch")))], env=env, capture_output=True, text=True)
    calls = [json.loads(l) for l in (fake / "calls.jsonl").read_text().splitlines()] if (fake / "calls.jsonl").exists() else []
    assert not list(node.glob("qe_*")), "node-local scratch was not cleaned up"
    return r.stdout + r.stderr, calls, out / script


@functools.lru_cache(maxsize=None)
def original_full_pwout(jid):
    with tarfile.open(DFT / "qe_outputs_workshop.tar.gz") as tf:
        return tf.extractfile(f"dft/results_k2_full/{jid}.pw.out").read().decode(errors="replace")


def test_lib_rejects_bfgs_failed_and_restarts(tmp_path):
    jid = "cand_A_Uhole_Ni2W6O2"
    log, calls, out = run_task(tmp_path, "E10", 0, {jid: ["bfgs_failed", "converged"]}, k2_ref={jid: -1000.0})
    a1 = json.loads((out / "attempts" / jid / "a1" / f"{jid}.json").read_text())
    assert a1["bfgs_converged"] is True and a1["scf_failed"] is False   # run_qe.py's flag alone would accept it
    assert "rejected: pw.out lacks 'bfgs converged' or contains 'bfgs failed'" in log
    assert [(c["ranks"], c["start"]) for c in calls] == [(16, "plan"), (16, "start2")], calls   # a2 restarts from a1
    assert "accepted:" in log and "(attempt 2)" in log
    assert (out / "results_k2_full" / f"{jid}.json").read_text() == (out / "attempts" / jid / "a2" / f"{jid}.json").read_text()
    assert "SCF0_MATCH cand_A_Uhole_Ni2W6O2" in (out / "scf0_check.txt").read_text()   # only a1 started like the k2 SCF


def test_lib_keeps_the_switched_mpi_layout_across_attempts(tmp_path):
    jid = "cand_U2_tier2_Fe4Mo3F4_e90"
    original = original_full_pwout(jid)   # the real run: died in its first SCF on 16 ranks
    assert "Number of MPI processes:                16" in original and "\n!" not in original
    log, calls, out = run_task(tmp_path, "E10", 3, {jid: ["scf_fails_later", "converged"]}, k2_ref={jid: -999.0},
                               orig_full={jid: original})
    assert [c["ranks"] for c in calls] == [10, 10], calls   # a1 failed later, not in its first SCF: layout kept
    assert calls[1]["start"] == "start2" and "(attempt 2)" in log
    assert "SCF0_MISMATCH" in (out / "scf0_check.txt").read_text()   # -1000.0 vs the k2 reference -999.0


def test_lib_resumed_job_keeps_the_layout_of_the_killed_attempt(tmp_path):
    jid = "cand_U2_tier2_Fe4Mo3F4_e90"
    def killed_on_10_ranks(out):   # an earlier Slurm job hit its time limit during a1, leaving only live.pw.out
        a1 = out / "E10" / "attempts" / jid / "a1"
        a1.mkdir(parents=True)
        sym = {26: "Fe", 42: "Mo", 9: "F"}
        geo = ("CELL_PARAMETERS (angstrom)\n  4.1 0.0 0.0\n  0.0 4.0 0.0\n  0.0 0.0 4.0\n\nATOMIC_POSITIONS (angstrom)\n"
               + "".join(f"{sym[z]}  0.{j} 0.0 0.0\n" for j, z in enumerate(JOBS[jid][1]["atoms"]["numbers"])) + "\n")
        (a1 / "live.pw.out").write_text("     Number of MPI processes:                10\n!    total energy = -1000.0 Ry\n" + geo
                                        + "!    total energy              =   -1000.00100000 Ry\n")
    log, calls, out = run_task(tmp_path, "E10", 3, {jid: ["converged"]}, pre=killed_on_10_ranks)
    assert [(c["ranks"], c["start"]) for c in calls] == [(10, "start2")], calls


def test_lib_reapplies_prep_task_when_an_attempt_leaves_no_geometry(tmp_path):
    jid = "alex_agm002176638_e65"   # E11 MnO: rock-salt start (deviation D2) on every attempt without a restart geometry
    log, calls, out = run_task(tmp_path, "E11", 0, {jid: ["die_first_scf", "converged"]})
    assert [(c["ranks"], c["start"]) for c in calls] == [(16, "start1"), (10, "start2")], calls
    for a in ("start1", "start2"):
        assert "ideal rock salt" in (out / "attempts" / jid / a / f"{jid}.json").read_text()
    assert (out / "results_k2" / f"{jid}.json").exists()   # <=4 atoms: the k2 layer, as in the original pass
