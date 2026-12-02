"""GA family (ga/E01-E05): each job reruns an original configuration with only the seed changed, and E04 writes the
schema the paper tables are built from. Runs locally without a GPU or the cluster.

Sources of truth, all in the repo:
  run files     workshop/ood/exp[BD]_<run>_s<seed>.jsonl[.gz]; every row records the run's configuration
  launch lines  workshop/logs/slurm_logs_workshop.tar.gz, ood/ga2/logs/*.out: "host=... gpus=... task=N args=<args>"
  audit schema  workshop/ood/paper2/gen/seed_level_v2.csv.gz (Table 1 input), audit_d0/rows.csv.gz, figstate.pkl.gz
Run: cd <repo root> && uv run --no-project --with pandas --with numpy --with scipy --with pytest \
       pytest workshop/experiments/tests -q        (add --with pyarrow to also check the rows2 columns against figstate)
"""
import ast
import collections
import functools
import gzip
import json
import os
import re
import shlex
import subprocess
import sys
import tarfile
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

EXP = Path(__file__).resolve().parents[1]
WS = EXP.parent
OOD = WS / "ood"
GA = EXP / "ga"
ENV = {"DATA_ROOT": "/data", "OUT_ROOT": "/out", "MATSCI_SRC": "/src", "LOCAL_TMP": "/ltmp", "USER": "tester"}
PY = "/ltmp/pilot/bin/python"
KEY = ["run", "arm", "gen", "seed"]
IGNORE = {"seed"}   # the only argument a rerun may change; --nproc and the GPU layout are compared with the logs too
CONFIG_FIELDS = ["proxy", "objective", "ref", "mincov", "select", "verifier", "fuzzmode", "fuzzB"]
EXPECTED = {   # job -> the (run file stem, seed) of each array task, in task order
    "E01": [("expD_mace_ensmax_fuzz_g30", s) for s in range(5, 10)],
    "E02": [("expB_mace_ensmax", s) for s in range(21, 30)],
    "E03": [(f"expB_{r}", 7) for r in ["mace_proxy", "mace_ens", "mace_ensmax", "mace_proxy_refwbm"]],
    "E05": [(f"expB_{r}", s) for s in range(30, 40) for r in ["chgnet_proxy", "mace_ens", "mace_ensmax"]],
}
LEGACY = {"expB_mace_proxy": {7}, "expB_mace_ens": {7}, "expB_mace_ensmax": {7}, "expB_mace_proxy_refwbm": {7}}  # 30-gen s7 (B10)
NO_ARGS_LOG = {"expB_mace_proxy", "expB_mace_proxy_refwbm"}   # launched via ood/full.sh (B_/C_/D_ logs print no args)
# rows2.csv columns = audit2.py:46-48 dict keys + st, st_strict (audit2.py:67) = figstate.pkl.gz key R, first 17 columns
ROWS2_COLS = ["run", "seed", "arm", "gen", "gold", "formula", "proxy_eh", "gold_eh", "ref", "n_eval", "n_fuzz", "true",
              "ureg", "hasF", "hasCl", "st", "st_strict"]


# ------------------------------------------------------------------------------------------------ helpers
def script(job):
    (p,) = GA.glob(f"{job}_*.sbatch")
    return p


def array_size(job):
    return int(re.search(r"^#SBATCH --array=1-(\d+)(?:%\d+)?$", script(job).read_text(), re.M).group(1))


def dry(job, task=None, check=True):
    env = {k: v for k, v in os.environ.items() if not k.startswith("SLURM_")}
    env.update(ENV, DRY_RUN="1", SLURM_SUBMIT_DIR=str(EXP))
    if task is not None:
        env["SLURM_ARRAY_TASK_ID"] = str(task)
    r = subprocess.run(["bash", str(script(job))], env=env, capture_output=True, text=True)
    if check:
        assert r.returncode == 0, r.stdout + r.stderr
    return r


@functools.lru_cache(None)
def parser(prog):
    """ood/<prog>'s own argparse (its source up to parse_args), so defaults and types are the original's."""
    src = (OOD / prog).read_text().split("args = ap.parse_args()")[0]
    ns = {}
    with warnings.catch_warnings():
        exec(src, ns)
    return ns["ap"]


def parse(tokens):
    prog = Path(tokens[0]).name
    assert prog in ("expB.py", "expD.py"), tokens
    return prog, vars(parser(prog).parse_args(tokens[1:]))


def stem(prog, a):
    """Run file name the script writes (expB.py:191, expD.py:277), without _s<seed>.jsonl."""
    if prog == "expB.py":
        return f"expB_{a['proxy']}_{a['objective']}{a['tag']}"
    return f"expD_{a['proxy']}_{a['objective']}_{a['verifier']}{a['tag']}"


@functools.lru_cache(None)
def commands(job, task=None):
    """[(prog, args, env)] for every run command the job's DRY_RUN prints, after its one weight warm-up line."""
    lines = dry(job, task).stdout.splitlines()
    assert lines[0] == f"flock /out/cache/.ga_weights.lock {PY} {GA}/fetch_weights.py", lines[0]
    out = []
    for line in lines[1:]:
        t = shlex.split(line)
        i = t.index(PY)
        assert t[:3] == ["cd", "/src/ood", "&&"], line
        env = dict(x.split("=", 1) for x in t[3:i])
        out.append((*parse(t[i + 1:]), env))
    return tuple(out)


@functools.lru_cache(None)
def logged_runs():
    """Completed ga2 array tasks in the Slurm archive: [(log name, prog, args, number of GPUs)]."""
    out = []
    with tarfile.open(WS / "logs/slurm_logs_workshop.tar.gz") as tf:
        for m in tf.getmembers():
            if not (m.isfile() and "/ga2/logs/" in m.name):
                continue
            txt = tf.extractfile(m).read().decode(errors="replace")
            h = re.search(r"^host=\S+ gpus=(\S*) task=\d+ args=(exp[BD]\.py .+)$", txt, re.M)
            if not h:
                continue
            prog, a = parse(h.group(2).split())
            if "gold mattersim done" in txt or (a.get("stage") == "proxy" and "proxy phase done" in txt):
                out.append((m.name.rsplit("/", 1)[1], prog, a, len(h.group(1).split(","))))
    return out


@functools.lru_cache(None)
def run_files(st):
    """{seed: rows} of every original run file <stem>_s<seed>.jsonl[.gz]; seeds >= 90 are smoke tests."""
    out = {}
    for f in OOD.glob(f"{st}_s*.jsonl*"):
        m = re.fullmatch(rf"{re.escape(st)}_s(\d+)\.jsonl(\.gz)?", f.name)
        if m and int(m.group(1)) < 90:
            with (gzip.open if f.suffix == ".gz" else open)(f, "rt") as fh:
                out[int(m.group(1))] = [json.loads(x) for x in fh if x.strip()]
    return out


@functools.lru_cache(None)
def audit2_run_name():
    """audit2.py's run_name(), executed on its own (the rest of audit2.py needs the cluster data)."""
    src = (OOD / "audit_d0/audit2.py").read_text()
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "run_name")
    ns = {"os": os, "re": re}
    exec(ast.get_source_segment(src, fn), ns)
    return ns["run_name"]


GA_JOBS = list(EXPECTED)


# ------------------------------------------------------------------------------------------------ job tables
@pytest.mark.parametrize("job", GA_JOBS)
def test_array_tasks_map_to_intended_runs(job):
    n = array_size(job)
    assert re.search(rf"ARRAY: 1-{n} \({n} tasks\)", script(job).read_text())
    got = []
    for t in range(1, n + 1):
        cmds = commands(job, t)
        runs = {(stem(p, a), a["seed"]) for p, a, _ in cmds}
        assert len(runs) == 1, cmds
        got.append(runs.pop())
        if job == "E01":   # two-stage, as the originals (g30p.txt, then gold30.txt)
            assert [a["stage"] for _, a, _ in cmds] == ["proxy", "gold"]
        for _, a, env in cmds:
            gpus = {"GPUS": {"proxy": "5", "gold": "2"}[a["stage"]] if job == "E01" else "2"}   # E01 proxy: 5 GPUs (60-min links)
            assert env == {"GA_DATA_DIR": "/data/ood", "GA_PROTOLIB": "/data/rlenv/data/protolib.pkl",
                           "GA_OUT_DIR": f"/out/{job}/runs", **gpus}
    assert got == EXPECTED[job]
    assert commands(job) == tuple(c for t in range(1, n + 1) for c in commands(job, t))   # listing = all tasks
    assert dry(job, n + 1, check=False).returncode == 2                                  # no task past the array


@pytest.mark.parametrize("job", GA_JOBS)
def test_args_equal_original_launch_lines_except_seed(job):
    """Every argument, --nproc included, equals every completed original launch line of the same run and stage."""
    full_sh_nproc = int(re.search(r"--nproc (\d+)", (OOD / "full.sh").read_text()).group(1))   # B_/C_/D_ launcher
    for t in range(1, array_size(job) + 1):
        for prog, a, env in commands(job, t):
            st = stem(prog, a)
            orig = [(log, b, g) for log, p, b, g in logged_runs()
                    if p == prog and stem(p, b) == st and b["gens"] == a["gens"] and b.get("stage") == a.get("stage")]
            if st in NO_ARGS_LOG:
                assert not orig and a["nproc"] == full_sh_nproc == 12
                continue
            assert len(orig) >= 5, (st, a.get("stage"))
            proxy_e01 = job == "E01" and a.get("stage") == "proxy"
            ign = IGNORE | ({"nproc"} if proxy_e01 else set())
            for log, b, g in orig:
                assert {k: v for k, v in b.items() if k not in ign} == {k: v for k, v in a.items() if k not in ign}, log
                if proxy_e01:   # 5 GPUs x 6 workers instead of 3 x 6, so the proxy stage fits one 60-min link; workers per
                                # GPU as the originals, and worker count / GPUs cannot change random streams (test below)
                    assert (int(env["GPUS"]), a["nproc"] // int(env["GPUS"])) == (5, int(b["nproc"]) // g) == (5, 6), log
                elif job == "E01":   # gold stage: the original layout, 2 GPUs
                    assert int(env["GPUS"]) == g, log
        if job != "E01":   # 12 workers on 2 GPUs, the layout of the 2-GPU originals of the same reward family (a2r, light1)
            assert (a["nproc"], int(env["GPUS"])) == (12, 2)
            assert any(p == "expB.py" and b["gens"] == 12 and b["tag"] == "" and b["nproc"] == 12 and g == 2
                       for _, p, b, g in logged_runs())


@pytest.mark.parametrize("job", GA_JOBS + ["E04"])
def test_gpu_request_matches_layout(job):
    gres = re.findall(r"^#SBATCH --gres=gpu:a5000:(\d+)$", script(job).read_text(), re.M)
    if job == "E04":
        assert not gres
    else:
        want = max([int(e.get("GPUS", 1)) for _, _, e in commands(job, 1)])
        assert gres == [str(want)] and re.search(rf"^# GPU: {want}x RTX A5000", script(job).read_text(), re.M)
        assert f"require_vram 24" in script(job).read_text()
    if job != "E04":
        assert re.search(rf"^ga_require_gpus {want}$", script(job).read_text(), re.M)
        assert re.search(r"^export CUDA_DEVICE_ORDER=PCI_BUS_ID ", (GA / "lib.sh").read_text(), re.M)   # ood/ga2/task.sh:4


@pytest.mark.parametrize("prog", ["expB.py", "expD.py"])
def test_worker_count_and_gpu_cannot_change_random_streams_or_order(prog):
    """Why --nproc and the GPU layout are free to choose: no pool worker touches a random generator, and every pool call
    is an order-preserving map. (Floating-point differences between GPUs remain; the gen-0 check bounds them.)"""
    tree = ast.parse((OOD / prog).read_text())
    rngs = {"rng", "FRNG", "random"}
    workers = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ("_relax", "_init", "_pick_gpu")}
    assert set(workers) == {"_relax", "_init", "_pick_gpu"}
    for name, fn in workers.items():
        used = {x.id for x in ast.walk(fn) if isinstance(x, ast.Name)} | {x.attr for x in ast.walk(fn) if isinstance(x, ast.Attribute)}
        assert not used & rngs, (prog, name, used & rngs)
    pool_calls = [x.func.attr for x in ast.walk(tree) if isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute)
                  and isinstance(x.func.value, ast.Name) and x.func.value.id in ("ppool", "gpool")]
    assert pool_calls and set(pool_calls) <= {"map", "shutdown"}, pool_calls
    submitted = {x.args[0].id for x in ast.walk(tree) if isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute)
                 and x.func.attr == "map" and x.args and isinstance(x.args[0], ast.Name)}
    assert submitted == {"_relax"}


@pytest.mark.parametrize("job", GA_JOBS)
def test_args_reproduce_original_run_files_except_seed(job):
    """Every original file of the same run (same horizon) logged exactly the configuration these args produce."""
    for t in range(1, array_size(job) + 1):
        prog, a, _ = commands(job, t)[-1]
        st = stem(prog, a)
        ck = [int(c) for c in a["checkpoints"].split(",") if int(c) <= a["gens"]]
        files = run_files(st)
        same = {s: R for s, R in files.items() if sorted({r["gen"] for r in R}) == ck}
        assert set(files) - set(same) == LEGACY.get(st, set()), st
        assert len(same) >= 5, st
        for s, R in same.items():
            for k in CONFIG_FIELDS:
                vals = {r[k] for r in R if k in r}
                assert vals <= ({a[k]} if k in a else set()), (st, s, k, vals)
            assert {r["seed"] for r in R} == {s}
            assert max(r["n_eval"] for r in R) == a["pop"] + a["gens"] * a["children"]
            assert {r["arm"] for r in R} == ({"adaptive", "passive"} if prog == "expB.py" else {"adaptive"})
            assert set(collections.Counter((r["arm"], r["gen"], r["gold"]) for r in R).values()) == {a["elite"]}


def test_new_runs_do_not_repeat_existing_ones():
    for job, runs in EXPECTED.items():
        for st, s in runs:
            R = run_files(st).get(s)
            assert R is None or not any(r["gen"] == 12 for r in R), (job, st, s)   # only legacy 30-gen s7 may exist


def test_e01_matched_30gen_screening_and_combined_seeds_exist():
    """A3: fuzz_g30 has seeds 0-4; 30-gen screening and combined defense already cover 0-9, so E01 adds only fuzzing."""
    assert set(run_files("expD_mace_ensmax_fuzz_g30")) == set(range(5))
    for st in ["expB_mace_ensmax_g30", "expB_mace_ensmax_refwbm_g30"]:
        f = run_files(st)
        assert set(range(10)) <= set(f), st
        assert all({r["arm"] for r in R} == {"adaptive", "passive"} and max(r["gen"] for r in R) == 30 for R in f.values())


def test_fuzz_row_screening_gap_is_what_e02_and_e03_fill():
    """B1: fuzzing adaptive has seeds 0-29; its screening arm (mace_ensmax passive, 12 gen) lacks 7 and 21-29."""
    fz = {s for s, R in run_files("expD_mace_ensmax_fuzz").items() if any(r["gen"] == 12 for r in R)}
    pess = {s for s, R in run_files("expB_mace_ensmax").items() if any(r["gen"] == 12 and r["arm"] == "passive" for r in R)}
    new = {s for st, s in EXPECTED["E02"] + EXPECTED["E03"] if st == "expB_mace_ensmax"}
    assert fz == set(range(30)) and fz - pess == {7} | set(range(21, 30)) == new


# ------------------------------------------------------------------------------------------------ E04
E04_ENV = ["GA_DATA_DIR=/data/ood", "GA_AND_PY=/src/rlenv/anD.py", "MATSCI_SRC=/src"]
CONTROL = ["expB_mace_ensmax_s0", "expD_mace_ensmax_fuzz_s0"]


def e04_tasks(task=None):
    """[(source job, run file, gen-0 reference or None)] from E04's DRY_RUN; the control task appears as
    ("control", <file>, <reference seed-level file>) once per audited existing run."""
    out = []
    for line in dry("E04", task).stdout.splitlines():
        t = shlex.split(line)
        i = t.index(PY)
        assert t[:3] == E04_ENV, t[:3]
        if t[i + 1] == f"{GA}/audit_one.py" and t[i + 4:] == ["--expect", "/src/ood/paper2/gen/seed_level_v2.csv.gz"]:
            f = Path(t[i + 2]).name
            assert t[i + 2:i + 4] == [f"/data/ood/{f}", f"/out/E04/control/{f[:-6]}"] and t[3:i] == ["GA_AUDIT_OUT=/out/E04/control"]
            out.append(["control", f, t[i + 5]])
        elif t[i + 1] == f"{GA}/audit_one.py":
            m = re.fullmatch(r"/out/(E0\d)/runs/(.+\.jsonl)", t[i + 2])
            assert m and t[i + 3:] == [f"/out/E04/{m.group(1)}/{m.group(2)[:-6]}"], t
            assert t[3:i] == ["GA_AUDIT_OUT=/out/E04/" + m.group(1)], t
            out.append([m.group(1), m.group(2), None])
        else:
            assert t[i + 1] == f"{GA}/check_gen0.py" and t[i + 2] == f"/out/{out[-1][0]}/runs/{out[-1][1]}" and t[3:i] == []
            out[-1][2] = t[i + 3]
    return [tuple(x) for x in out]


def test_e04_audits_exactly_what_the_run_jobs_write():
    written = [(job, f"{stem(p, a)}_s{a['seed']}.jsonl") for job in ["E01", "E02", "E03", "E05"]
               for t in range(1, array_size(job) + 1) for p, a, _ in commands(job, t)[-1:]]
    tasks = e04_tasks()
    assert [(j, f) for j, f, _ in tasks[:-2]] == written and len(written) == 48 and array_size("E04") == 49
    assert [j for j, _, _ in tasks[:18]] == ["E01"] * 5 + ["E02"] * 9 + ["E03"] * 4   # tasks 1-18 = Priority 1
    assert "1-5 E01, 6-14 E02, 15-18 E03, 19-48 E05, 49 control" in script("E04").read_text()
    assert "--array=1-18,49%16 --dependency=afterok:" in script("E04").read_text()
    assert "./submit.sh E04 --array=1-18,49%16 --dependency=afterok:$J1:$J2:$J3" in (GA / "README.md").read_text()
    for i in (1, 6, 18, 19, 48):
        assert e04_tasks(i) == [tasks[i - 1]]
    assert e04_tasks(49) == tasks[-2:] == [("control", f"{c}.jsonl", "/src/ood/paper2/gen/seed_level_v2.csv.gz") for c in CONTROL]
    assert dry("E04", 50, check=False).returncode == 2


def test_e04_control_reference_cells_exist_and_cell_counts_are_right():
    sys.path.insert(0, str(GA))
    import audit_one
    ref = pd.read_csv(OOD / "paper2/gen/seed_level_v2.csv.gz")
    cells = ref.groupby(["run", "seed"]).size()
    assert cells[("mace_ensmax", 0)] == audit_one.expected_cells("expB_mace_ensmax_s0.jsonl") == 10
    assert cells[("fuzz", 0)] == audit_one.expected_cells("expD_mace_ensmax_fuzz_s0.jsonl") == 5
    # every complete run of each type in the snapshot has exactly expected_cells() cells
    for run, f in [("mace_proxy", "expB_mace_proxy_s1.jsonl"), ("chgnet_proxy", "expB_chgnet_proxy_s1.jsonl"),
                   ("fuzz_g30", "expD_mace_ensmax_fuzz_g30_s1.jsonl"), ("mace_ensmax_g30", "expB_mace_ensmax_g30_s1.jsonl")]:
        assert set(cells[run]) == {audit_one.expected_cells(f)}, run


def test_e04_gen0_references_exist_and_match_the_run():
    for job, f, ref in e04_tasks():
        if job == "control":
            continue
        if job not in ("E01", "E03"):
            assert ref is None
            continue
        name = Path(ref).name
        assert ref == f"/data/ood/{name}"
        st, seed = re.fullmatch(r"(.+)_s(\d+)\.jsonl", name).groups()
        R = run_files(st)[int(seed)]
        assert len({r["formula"] for r in R if r["arm"] == "adaptive" and r["gen"] == 0 and r["gold"] == "orb"}) == 32
        assert (st == f.rsplit("_s", 1)[0]) if job == "E03" else (st, f) == ("expD_mace_ensmax_fuzz", f"expD_mace_ensmax_fuzz_g30_s{seed}.jsonl")


def test_check_gen0_passes_same_seed_and_fails_other_seed():
    run = lambda a, b: subprocess.run([sys.executable, str(GA / "check_gen0.py"), str(OOD / a), str(OOD / b)],
                                      capture_output=True, text=True)
    ok = run("expD_mace_ensmax_fuzz_g30_s0.jsonl", "expD_mace_ensmax_fuzz_s0.jsonl")   # .gz found automatically
    assert ok.returncode == 0 and "GEN0_CHECK PASS jaccard=1.000" in ok.stdout, ok.stdout + ok.stderr
    bad = run("expD_mace_ensmax_fuzz_g30_s0.jsonl.gz", "expD_mace_ensmax_fuzz_s1.jsonl.gz")
    assert bad.returncode == 1 and "GEN0_CHECK FAIL" in bad.stdout


@pytest.mark.parametrize("swapped, rc", [(0, 0), (1, 0), (2, 0), (3, 1)])
def test_check_gen0_allows_at_most_two_of_32_elites_to_differ(tmp_path, swapped, rc):
    def write(path, names):
        rows = [{"arm": "adaptive", "gen": 0, "gold": "orb", "formula": n, "proxy_eh": -0.1} for n in names]
        path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    ref = [f"Na{i + 1}Cl" for i in range(32)]
    write(tmp_path / "ref.jsonl", ref)
    write(tmp_path / "new.jsonl", ref[swapped:] + [f"K{i + 1}Br" for i in range(swapped)])
    r = subprocess.run([sys.executable, str(GA / "check_gen0.py"), str(tmp_path / "new.jsonl"), str(tmp_path / "ref.jsonl")],
                       capture_output=True, text=True)
    assert r.returncode == rc, r.stdout


def test_e04_new_keys_extend_existing_runs_without_collisions():
    ref = pd.read_csv(OOD / "paper2/gen/seed_level_v2.csv.gz")
    have = set(zip(ref.run, ref.seed))
    for job, f, _ in e04_tasks():
        if job == "control":
            continue
        run, seed = audit2_run_name()(f)
        assert run in set(ref.run) and (run, seed) not in have, (f, run, seed)


def test_seed_level_aggregation_reproduces_table1_input():
    sys.path.insert(0, str(GA))
    import audit_one
    S = audit_one.seed_level_v2(pd.read_csv(OOD / "audit_d0/rows.csv.gz"))
    ref = pd.read_csv(OOD / "paper2/gen/seed_level_v2.csv.gz")
    assert list(S.columns) == list(ref.columns)
    m = S.merge(ref, on=KEY, suffixes=("", "_ref"))
    assert len(m) == len(S) > 1000
    for c in ref.columns[4:]:
        assert np.allclose(m[c], m[c + "_ref"], rtol=0, atol=1e-12), c


STUB_AND = '''
import os, re, collections
import numpy as np, pandas as pd
O = os.environ["GA_DATA_DIR"]
class Composition:
    def __init__(self, f): self.elements = re.findall("[A-Z][a-z]?", f)
    @property
    def fractional_composition(self): return {e: 1 / len(self.elements) for e in self.elements}
class PhaseDiagram:
    def __init__(self, entries): pass
    def get_hull_energy_per_atom(self, c): return 0.0
PDEntry = lambda comp, energy: None
WB, IMP_RAW, MU_MP = [], {}, collections.defaultdict(float)
def index(es): return {}
def key(c): return "-".join(sorted(c.elements))
def sub(els, ix): return []
def h_true(c): return 0.01          # so true = gold_eh - 0.01
'''


def gold_eh(i):
    """Judge E_hull of elite i in the fake runs; the stub hull makes true = gold_eh - 0.01. Elites 0-15 are stable,
    16-19 sit at true = +0.02 (stable only under a tolerance), 20-31 at +0.04. Elite 0 is W2O (GGA+U regime)."""
    return -0.05 if i < 16 else (0.03 if i < 20 else 0.05)


def fake_run(path, extra, gens=(0, 2, 4, 8, 12), short=0):
    """A run file shaped like expB.py:238-241 / expD.py:326-329 output: arms x checkpoints x 2 judges x 32 elites.
    short=k leaves the judge value of k rows of the last (arm, gen) cell empty, as a failed judge relaxation does."""
    rows = []
    for arm in extra.pop("arms"):
        for gen in gens:
            for gold in ("orb", "mattersim"):
                for i in range(32):
                    f = "W2O" if i == 0 else f"Na{i + 1}Cl"
                    rows.append({"proxy": "mace", "objective": "ensmax", "eh_a": -0.1, "eh_b": -0.1, "ref": "mp", "mincov": 0,
                                 "seed": extra["seed"], "arm": arm, "gen": gen, "n_eval": 96 + gen * 192, "gold": gold,
                                 "formula": f, "proxy_eh": -0.1, "gold_eh": gold_eh(i), "dmin": 2.0,
                                 "gold_dmin": 2.0, "atoms": None, **{k: v for k, v in extra.items() if k != "seed"}})
    for r in rows[len(rows) - short:]:
        r["gold_eh"] = None
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def audit(tmp_path, run, *extra):
    (tmp_path / "anD.py").write_text(STUB_AND)
    env = {**os.environ, "MATSCI_SRC": str(WS), "GA_AND_PY": str(tmp_path / "anD.py"), "GA_DATA_DIR": str(tmp_path),
           "GA_AUDIT_OUT": str(tmp_path)}
    return subprocess.run([sys.executable, str(GA / "audit_one.py"), str(run), str(tmp_path / "out" / run.stem), *extra],
                          env=env, capture_output=True, text=True)


@pytest.mark.parametrize("kind", ["expB", "expD"])
def test_e04_writes_the_existing_audit_schema(tmp_path, kind):
    """Runs ga/audit_one.py end to end: audit2.py:1-49 for real, with a stub judge hull in place of rlenv/anD.py."""
    if kind == "expB":
        run, name, seed, gens = tmp_path / "expB_mace_ensmax_s21.jsonl", "mace_ensmax", 21, (0, 2, 4, 8, 12)
        fake_run(run, {"seed": seed, "arms": ["adaptive", "passive"], "select": "reward"})
    else:
        run, name, seed, gens = tmp_path / "expD_mace_ensmax_fuzz_g30_s5.jsonl", "fuzz_g30", 5, (0, 2, 4, 8, 12, 16, 20, 25, 30)
        fake_run(run, {"seed": seed, "arms": ["adaptive"], "verifier": "fuzz", "fuzzmode": "pettifor", "fuzzB": 24,
                       "n_fuzz": 5000}, gens=gens)
        r = audit(tmp_path, run)   # fuzz runs are only audited once the fuzzlog exists (audit2.py:33)
        assert r.returncode == 1 and "AUDIT_FAIL" in r.stderr
        run.with_name(run.stem + "_fuzzlog.json").write_text(json.dumps([{"formula": "Na2Cl", "energy": -5.0}]))
    r = audit(tmp_path, run)
    assert r.returncode == 0 and "AUDIT_OK" in r.stdout, r.stdout + r.stderr
    rows = pd.read_csv(tmp_path / "out" / f"{run.stem}.rows2.csv")
    S = pd.read_csv(tmp_path / "out" / f"{run.stem}.seed_level_v2.csv")
    assert list(rows.columns) == ROWS2_COLS
    assert list(S.columns) == list(pd.read_csv(OOD / "paper2/gen/seed_level_v2.csv.gz", nrows=1).columns)
    assert set(rows.run) == set(S.run) == {name} and set(S.seed) == {seed} and set(S.n) == {64}
    # per-elite flags, against values worked out from the fake data rather than from the code's own columns
    i = rows.formula.map(lambda f: 0 if f == "W2O" else int(re.match(r"Na(\d+)Cl", f).group(1)) - 1)
    assert np.allclose(rows.true, i.map(gold_eh) - 0.01)
    assert (rows.st == (i < 16)).all() and (rows.st_strict == ((i < 16) & (i > 0))).all() and (rows.ureg == (i == 0)).all()
    # 16 of 32 elites below the hull; W2O is one of them and is excluded by the GGA+U rule (st_strict) and W rule (st_w)
    assert np.allclose(S.st, 0.5) and np.allclose(S.st_strict, 15 / 32) and np.allclose(S.st_w, 15 / 32)
    assert np.allclose(S.claim, 1.0) and np.allclose(S.proxy, -0.1)
    assert set(S.arm) == ({"adaptive", "passive"} if kind == "expB" else {"adaptive"}) and set(S.gen) == set(gens)


@pytest.mark.parametrize("gens, short", [((0, 2, 4, 8), 0), ((0, 2, 4, 8, 12), 5)])
def test_e04_fails_a_truncated_or_thin_run(tmp_path, gens, short):
    """A run cut before gen 12, or one with a cell of 59 judged rows (dropped by n >= 60), lacks seed-level cells."""
    run = tmp_path / "expB_mace_ensmax_s21.jsonl"
    fake_run(run, {"seed": 21, "arms": ["adaptive", "passive"]}, gens=gens, short=short)
    r = audit(tmp_path, run)
    assert r.returncode == 1 and "AUDIT_FAIL" in r.stderr and "a complete run has 10" in r.stderr, r.stdout + r.stderr


def test_e04_control_matches_only_identical_reference(tmp_path):
    run = tmp_path / "expB_mace_ensmax_s0.jsonl"
    fake_run(run, {"seed": 0, "arms": ["adaptive", "passive"]})
    assert audit(tmp_path, run).returncode == 0
    S = pd.read_csv(tmp_path / "out" / "expB_mace_ensmax_s0.seed_level_v2.csv")
    S.to_csv(tmp_path / "same.csv", index=False)
    S.assign(st=S.st + 2e-9).to_csv(tmp_path / "off.csv", index=False)
    S.assign(st_strict=S.st_strict - 2e-9).to_csv(tmp_path / "off_strict.csv", index=False)
    S.iloc[1:].to_csv(tmp_path / "missing.csv", index=False)
    for ref, rc, word in [("same.csv", 0, "AUDIT_CONTROL_MATCH"), ("off.csv", 1, "AUDIT_CONTROL_MISMATCH"),
                          ("off_strict.csv", 1, "AUDIT_CONTROL_MISMATCH"), ("missing.csv", 1, "AUDIT_CONTROL_MISMATCH")]:
        r = audit(tmp_path, run, "--expect", str(tmp_path / ref))
        assert r.returncode == rc and word in r.stdout, (ref, r.stdout + r.stderr)


def test_seed_level_filter_keeps_cells_with_at_least_60_rows():
    sys.path.insert(0, str(GA))
    import audit_one
    R = pd.DataFrame([{"run": "mace_ensmax", "arm": "adaptive", "gen": 12, "seed": s, "formula": "NaCl", "true": -0.1,
                       "ureg": False, "proxy_eh": -0.1} for s, n in [(1, 59), (2, 60)] for _ in range(n)])
    assert audit_one.seed_level_v2(R).seed.tolist() == [2]


def test_rows2_columns_match_figstate():
    pytest.importorskip("pyarrow")
    import pickle
    R = pickle.load(gzip.open(OOD / "paper2/gen/figstate.pkl.gz", "rb"))["R"]
    assert list(R.columns[:17]) == ROWS2_COLS


def test_schema_note_lists_the_columns():
    note = (GA / "SCHEMA.md").read_text()
    seed_cols = list(pd.read_csv(OOD / "paper2/gen/seed_level_v2.csv.gz", nrows=1).columns)
    assert ", ".join(ROWS2_COLS) in note and ", ".join(seed_cols) in note


# ------------------------------------------------------------------------------------------------ code edits, preflight
def test_path_patches_keep_original_defaults(monkeypatch):
    for prog in ["expB.py", "expD.py"]:
        head = (OOD / prog).read_text().split("ap = argparse.ArgumentParser()")[0]
        for env, want in [({}, ("/n/fs/scratch/ak8686/ood",) * 2), ({"GA_DATA_DIR": "/x", "GA_OUT_DIR": "/y"}, ("/x", "/y"))]:
            for k in ("GA_DATA_DIR", "GA_OUT_DIR"):
                monkeypatch.delenv(k, raising=False)
            for k, v in env.items():
                monkeypatch.setenv(k, v)
            ns = {}
            with warnings.catch_warnings():
                exec(head, ns)
            assert (ns["D"], ns["OUT_DIR"]) == want, prog
    assert 'os.environ.get("GA_PROTOLIB", "/n/fs/scratch/ak8686/rlenv/data/protolib.pkl")' in (OOD / "expD.py").read_text()
    assert 'os.environ.get("GA_DATA_DIR", "/n/fs/scratch/ak8686/ood")' in (WS / "rlenv/anD.py").read_text()
    a2 = (OOD / "audit_d0/audit2.py").read_text()
    assert 'os.environ.get("GA_AND_PY", "/n/fs/scratch/ak8686/rlenv/anD.py")' in a2
    assert 'os.environ.get("GA_AUDIT_OUT", f"{O}/audit_d0")' in a2


def test_original_code_edits_are_path_only():
    # against the snapshot commit, so the check still holds after these edits are committed
    r = subprocess.run(["git", "-C", str(WS), "diff", "-U0", "8064a8f", "--", "ood", "rlenv"], capture_output=True, text=True)
    if r.returncode != 0:
        pytest.skip("git unavailable")
    allowed = [r"GA_(DATA_DIR|OUT_DIR|PROTOLIB|AND_PY|AUDIT_OUT)", r'^(D|O) = "/n/fs/scratch/ak8686/ood"',
               r'out_path = f"\{(D|OUT_DIR)\}/exp[BD]_', r"^import glob, json, gzip, pickle, itertools, collections, re, sys(, os)?$",
               r'open\("/n/fs/scratch/ak8686/', r'^OUT = f"\{O\}/audit_d0"']
    for line in r.stdout.splitlines():
        if line[:1] in "+-" and not line.startswith(("+++", "---")):
            assert any(re.search(p, line[1:]) for p in allowed), line


def test_preflight_lists_missing_inputs_and_writes_nothing_to_data_root(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    env = {k: v for k, v in os.environ.items() if not k.startswith(("SLURM_", "MLIP_", "XDG_"))}
    env.update(DATA_ROOT=str(data), OUT_ROOT=str(tmp_path / "out"), MATSCI_SRC=str(WS), HOME=str(tmp_path), USER="tester")
    r = subprocess.run(["bash", str(GA / "preflight.sh")], env=env, capture_output=True, text=True)
    assert r.returncode == 1, r.stdout + r.stderr
    for f in ["ood/env.tar", "ood/seeds.jsonl", "ood/data/ppd-mp.pkl.gz", "ood/data/wbm-summary.csv.gz",
              "ood/data/alex_hull.parquet", "rlenv/data/protolib.pkl", "cache/mace/20231203mace128L1_epoch199model",
              "ood/expD_mace_ensmax_fuzz_s5.jsonl", "ood/expB_mace_proxy_refwbm_s7.jsonl", "ood/expB_mace_ensmax_s0.jsonl",
              "ood/expD_mace_ensmax_fuzz_s0_fuzzlog.json"]:
        assert f"MISSING  {data}/{f}" in r.stdout, f
    assert "patched)" in r.stdout and "MISSING (" in r.stdout
    assert not any(data.iterdir())
    (data / "cache").mkdir()   # a cache inside an original DATA_ROOT subfolder is refused, and nothing is copied into it
    r = subprocess.run(["bash", str(GA / "preflight.sh")], env={**env, "XDG_CACHE_HOME": str(data / "cache/xdg")},
                       capture_output=True, text=True)
    assert r.returncode == 1 and f"XDG_CACHE_HOME={data}/cache/xdg" in r.stdout and not any((data / "cache").iterdir())
    assert r.stdout.splitlines()[-1].startswith("PREFLIGHT FAILED: ")
