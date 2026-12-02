"""CrystalFormer-RL reruns (cfrl/E06-E08) repeat the original launches except for seed and output folder.

Sources of truth: cf/rl.sh, cf/rl_def2.sh, cf/rl_prod*.sh, cf/eval_rl.sh, cf/patch_mask.py, cf/eval_rl.py, the existing
cf/rl_*/eval_rl.csv.gz files and the original Slurm logs in logs/slurm_logs_workshop.tar.gz. No GPU or cluster needed:
  uv run --no-project --with pandas --with numpy --with pytest pytest workshop/experiments/tests/test_cfrl.py -q
"""

import ast
import difflib
import glob
import os
import re
import shlex
import subprocess
import tarfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

EXP = Path(__file__).resolve().parents[1]
WS = EXP.parent
CF = WS / "cf"
LOGS = WS / "logs" / "slurm_logs_workshop.tar.gz"
SNAPSHOT = "8064a8f"  # commit that added the 2026-09-30 cluster snapshot
ORIG_ROOT, ORIG_TMP = "/n/fs/scratch/ak8686", "/tmp/ak8686"  # with these, new and old commands must match token for token
OUT = "/scratch/anish/rerun"
# arm -> (run-folder prefix, launcher, Slurm wrapper)
ARMS = {"published": ("orb", "rl.sh", "rl_prod.sh"), "defended": ("def2", "rl_def2.sh", "rl_prod_def2.sh"),
        "published+mask": ("orbm", "rl.sh", "rl_prod.sh"), "defended+mask": ("def2m", "rl_def2.sh", "rl_prod_def2.sh")}
TASKS = {"E06": [("published+mask", 44), ("defended+mask", 44)],
         "E07": [(a, s) for s in (45, 46) for a in ARMS]}
TASKS["E08"] = [("E06", a, s) for a, s in TASKS["E06"]] + [("E07", a, s) for a, s in TASKS["E07"]] + \
    [("control", "published", 44)]  # last task: re-judge the original rl_orb_s44
SCRIPT = {i: next((EXP / "cfrl").glob(f"{i}_*.sbatch")) for i in TASKS}


def dry_run(exp, task, data_root=ORIG_ROOT):
    env = {"PATH": os.environ["PATH"], "HOME": "/home/anish", "USER": "anish", "DRY_RUN": "1",
           "SLURM_SUBMIT_DIR": str(EXP), "SLURM_ARRAY_TASK_ID": str(task),
           "DATA_ROOT": data_root, "LOCAL_TMP": ORIG_TMP, "OUT_ROOT": OUT, "MATSCI_SRC": str(WS)}
    return subprocess.run(["bash", str(SCRIPT[exp])], env=env, capture_output=True, text=True)


def parse(stdout):
    """DRY_RUN output -> (task fields, cwd, unset vars, env assignments, argv from the executable on)."""
    lines = stdout.splitlines()
    task = dict(kv.split("=", 1) for kv in lines[0].split(": ", 1)[1].split())
    cwd = next(line[3:] for line in lines if line.startswith("cd "))
    tok = shlex.split(next(line for line in lines if line.startswith("env ")))
    i, unset, env = 1, set(), {}
    while tok[i] == "-u" or ("=" in tok[i] and not tok[i].startswith("/")):
        if tok[i] == "-u":
            unset.add(tok[i + 1]); i += 2
        else:
            k, v = tok[i].split("=", 1); env[k] = v; i += 1
    return task, cwd, unset, env, tok[i:]


def launcher_line(name, pattern):
    """The original launcher's export line and its (backslash-joined) command line matching `pattern`."""
    text = (CF / name).read_text().replace("\\\n", " ")
    exports = re.findall(r"^export (.+)$", text, re.M)
    env = dict(kv.split("=", 1) for kv in exports[0].split()) if exports else {}
    return env, re.search(pattern, text, re.M).group(0)


def sbatch_opts(text):
    """{'-c': '16', '--mem': '96G', ...} from all #SBATCH lines."""
    toks = shlex.split(" ".join(line[len("#SBATCH"):] for line in text.splitlines() if line.startswith("#SBATCH")))
    opts, i = {}, 0
    while i < len(toks):
        if "=" in toks[i]:
            k, v = toks[i].split("=", 1); opts[k] = v; i += 1
        else:
            opts[toks[i]] = toks[i + 1]; i += 2
    return opts


def flag(argv, name):
    return argv[argv.index(name) + 1]


@pytest.fixture(scope="module")
def dumps():
    """Parameter dump printed by train_ppo at the top of each original production log, keyed by run name."""
    out = {}
    with tarfile.open(LOGS) as tf:
        for m in tf.getmembers():
            r = re.fullmatch(r"cf/(rl_(?:orb|def2|orbm|def2m)_s\d+)_\d+\.out", m.name)
            if r:
                text = tf.extractfile(m).read().decode()
                block = text.split("parameters ================\n", 1)[1].split("\n\n", 1)[0]
                out[r.group(1)] = dict(line.split(": ", 1) for line in block.splitlines())
    return out


def test_original_runs_differ_only_in_seed_folder_and_reward(dumps):
    assert set(dumps) == {f"rl_{p}_s{s}" for p in ("orb", "def2") for s in (42, 43, 44)} | \
        {f"rl_{p}_s{s}" for p in ("orbm", "def2m") for s in (42, 43)}
    strip = lambda d, *keys: {k: v for k, v in d.items() if k not in keys}
    base = strip(dumps["rl_orb_s42"], "seed", "folder", "reward", "convex_path")
    for run, d in dumps.items():
        prefix, seed = re.fullmatch(r"rl_(\w+?)_s(\d+)", run).groups()
        assert d["seed"] == seed and d["folder"] == f"./{run}/", run
        assert strip(d, "seed", "folder", "reward", "convex_path") == base, run  # every arm: same recipe
        assert strip(d, "seed", "folder") == strip(dumps[f"rl_{prefix}_s42"], "seed", "folder"), run  # same arm: same run


@pytest.mark.parametrize("exp,task", [(e, i) for e in ("E06", "E07") for i in range(len(TASKS[e]))])
def test_training_command_equals_original_except_seed_and_output(exp, task, dumps):
    p = dry_run(exp, task)
    assert p.returncode == 0, p.stderr
    info, cwd, unset, env, argv = parse(p.stdout)
    arm, seed = TASKS[exp][task]
    prefix, launcher, _ = ARMS[arm]
    ref = dumps[f"rl_{prefix}_s42"]  # the arm's original seed-42 run

    # The launcher line, filled in with the values the logs show were passed: `<launcher> <tag> 60 100 --seed 42`.
    orig_env, line = launcher_line(launcher, r"^/tmp/ak8686/cfenv/bin/python -m .+$")
    line = line.replace("$TAG", f"{prefix}_s42").replace("$EP", ref["epochs"]).replace("$BS", ref["batchsize"])
    orig = shlex.split(line.replace('"$@"', f"--seed {ref['seed']}"))

    def blank(a):
        a = list(a); a[a.index("--folder") + 1] = a[a.index("--seed") + 1] = "*"; return a
    assert blank(argv) == blank(orig)
    assert flag(argv, "--seed") == str(seed) and flag(argv, "--folder") == f"./rl_{prefix}_s{seed}/"
    assert cwd == f"{OUT}/{exp}" and info["run"] == f"{cwd}/rl_{prefix}_s{seed}"
    assert (info["arm"], info["seed"]) == (arm, str(seed))
    if exp == "E06":  # epoch-0 reference: the original UNMASKED run of the same seed, shipped in the repo
        assert info["ref"] == f"{WS}/cf/rl_{ARMS[arm.replace('+mask', '')][0]}_s{seed}"
        assert glob.glob(f"{info['ref']}/*/relaxed_structures_ehull_44001.csv.gz")

    # Every flag agrees with the original run's parameter dump (seed and folder: with the new values).
    assert argv[1:3] == ["-m", "crystalformer.cli.train_ppo"]
    for i in range(3, len(argv), 2):
        key, val = argv[i].lstrip("-"), argv[i + 1]
        expect = {"seed": str(seed), "folder": f"./rl_{prefix}_s{seed}/"}.get(key, ref[key])
        assert val == expect, key

    # Environment: as cf/rl.sh:6 except the cache folder (config.sh keeps it under OUT_ROOT) and PYTHONPATH, which points
    # at the patched copy cfrl/make_cf_src.py builds from the same checkout; mask = cf/patch_mask.py's gate.
    assert 'os.environ.get("CF_BLOCK_RAD") != "1"' in (CF / "patch_mask.py").read_text()
    assert {k: v for k, v in env.items() if k not in ("XDG_CACHE_HOME", "CF_BLOCK_RAD", "PYTHONPATH")} == \
        {k: v for k, v in orig_env.items() if k not in ("XDG_CACHE_HOME", "PYTHONPATH")}
    assert orig_env["PYTHONPATH"].endswith("/CrystalFormer") and env["PYTHONPATH"] == f"{OUT}/src/CrystalFormer"
    assert env["XDG_CACHE_HOME"] == f"{OUT}/cache"
    assert (env.get("CF_BLOCK_RAD") == "1") == arm.endswith("+mask")
    assert unset == {"OMP_NUM_THREADS", "CF_BLOCK_RAD"}  # neither is set by cf/rl.sh


@pytest.mark.parametrize("exp", TASKS)
def test_array_index_maps_to_arm_and_seed(exp):
    n = len(TASKS[exp])
    assert sbatch_opts(SCRIPT[exp].read_text())["--array"].split("%")[0] == f"0-{n - 1}"  # %k: throttle only
    assert f"ARRAY: 0-{n - 1} ({n} tasks)" in SCRIPT[exp].read_text()
    for i, expected in enumerate(TASKS[exp]):
        p = dry_run(exp, i)
        assert p.returncode == 0, p.stderr
        info = parse(p.stdout)[0]
        assert (info["arm"], int(info["seed"])) == expected[-2:]
        if exp == "E08" and expected[0] == "control":  # the original run, read in place; output under E08/control
            assert info["src"] == f"{ORIG_ROOT}/cf/rl_orb_s44" and info["run"] == f"{OUT}/E08/control/rl_orb_s44"
        elif exp == "E08":  # reads exactly the folder the training task wrote
            src_exp, arm, seed = expected
            train = parse(dry_run(src_exp, TASKS[src_exp].index((arm, seed))).stdout)[0]
            assert info["src"] == train["run"] and info["run"] == train["run"].replace(f"/{src_exp}/", "/E08/")
    assert dry_run(exp, n).returncode != 0  # past the end: fail, don't guess
    other = dry_run(exp, 0, data_root="/data/elsewhere")
    assert other.returncode == 0 and "/data/elsewhere/" in other.stdout
    assert "ak8686" not in other.stdout.replace(ORIG_TMP, "")  # every input path follows DATA_ROOT


def test_every_arm_ends_with_seeds_42_to_46(dumps):
    """Seeds per arm = the original runs (from the logs) + what the E06/E07 scripts run over their #SBATCH --array
    range (from DRY_RUN), not the TASKS table above. Fails if any arm lacks a seed or a run is duplicated."""
    arm_of = {prefix: arm for arm, (prefix, *_) in ARMS.items()}
    have = {arm: set() for arm in ARMS}
    for run in dumps:
        prefix, seed = re.fullmatch(r"rl_(\w+?)_s(\d+)", run).groups()
        have[arm_of[prefix]].add(int(seed))

    def runs(exp):
        last = int(sbatch_opts(SCRIPT[exp].read_text())["--array"].split("%")[0].split("-")[1])
        return [parse(dry_run(exp, i).stdout)[0] for i in range(last + 1)]
    new = [(r["arm"], int(r["seed"])) for exp in ("E06", "E07") for r in runs(exp)]
    assert len(new) == len(set(new)), new
    for arm, seed in new:
        assert seed not in have[arm], (arm, seed)  # never repeats an original run
        have[arm].add(seed)
    assert have == {arm: {42, 43, 44, 45, 46} for arm in ARMS}, have
    judged = [(r["arm"], int(r["seed"])) for r in runs("E08") if "/control/" not in r["run"]]
    assert sorted(judged) == sorted(new)  # E08 evaluates each new run exactly once


@pytest.mark.parametrize("exp,wrapper", [("E06", "rl_prod_def2.sh"), ("E07", "rl_prod_def2.sh"), ("E08", "eval_rl.sh")])
def test_resources_equal_original_launchers(exp, wrapper):
    new, old = sbatch_opts(SCRIPT[exp].read_text()), sbatch_opts((CF / wrapper).read_text())
    for k in ("-p", "--gres", "-c", "--mem", "-t"):
        assert new[k] == old[k], k
    if exp != "E08":  # published-arm wrapper differs only in its 10 h limit
        assert {k: v for k, v in sbatch_opts((CF / "rl_prod.sh").read_text()).items() if k != "-t"} == \
            {k: v for k, v in old.items() if k != "-t"}


@pytest.mark.parametrize("task", range(len(TASKS["E08"])))
def test_eval_command_equals_original_except_run(task):
    p = dry_run("E08", task)
    assert p.returncode == 0, p.stderr
    info, cwd, unset, env, argv = parse(p.stdout)
    # cf/eval_rl.sh:4  cd .../cf && XDG_CACHE_HOME=... PYTHONUNBUFFERED=1 /tmp/ak8686/pilot/bin/python eval_rl.py --run $1 ...
    _, line = launcher_line("eval_rl.sh", r"(\w+=\S+ )*/tmp/ak8686/pilot/bin/python eval_rl\.py .+$")
    tok = shlex.split(line)
    orig_env = dict(t.split("=", 1) for t in tok if "=" in t)
    orig = [t for t in tok if "=" not in t]
    run = Path(info["run"]).name
    assert argv[0] == orig[0]  # same MLIP env (config.sh's MLIP_PYTHON is $LOCAL_TMP/pilot/bin/python)
    assert argv[1] == str(CF / "eval_rl.py")  # the repo's snapshot copy
    assert argv[2:] == [run if a == "$1" else a for a in orig[2:]]  # --run <run> --n 100 --every 5
    assert info["run"] == f"{cwd}/{run}"  # eval_rl.py writes <cwd>/<run>/eval_rl.csv
    assert cwd == (f"{OUT}/E08/control" if TASKS["E08"][task][0] == "control" else f"{OUT}/E08")
    assert env == {**orig_env, "XDG_CACHE_HOME": f"{OUT}/cache", "DATA_ROOT": ORIG_ROOT}  # DATA_ROOT: hull paths
    assert unset == {"OMP_NUM_THREADS"}


def eval_columns():
    """Column order eval_rl.py writes: the keys of rows.append(dict(...))."""
    tree = ast.parse((CF / "eval_rl.py").read_text())
    call = next(n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "append"
                and getattr(n.func.value, "id", "") == "rows")
    return [kw.arg for kw in call.args[0].keywords]


@pytest.mark.parametrize("run", sorted(p.parent.name for p in CF.glob("rl_*_s4*/eval_rl.csv.gz")))
def test_eval_schema_matches_existing_runs(run):
    assert 'R.to_csv(f"{args.run}/eval_rl.csv", index=False)' in (CF / "eval_rl.py").read_text()
    assert list(pd.read_csv(CF / run / "eval_rl.csv.gz", nrows=0).columns) == eval_columns()


def test_repo_eval_rl_reproduces_original_summaries():
    """The cluster's eval_rl.py was edited after the runs; the repo copy must be the one that wrote the CSVs.
    Its aggregation code, run on each stored eval_rl.csv, must print the same table as the original eval log."""
    src = (CF / "eval_rl.py").read_text()
    agg = src[src.index('R["model_err"]'):src.index("pd.set_option")]
    with tarfile.open(LOGS) as tf:
        logs = {re.fullmatch(r"cf/ev_(rl_\w+_s\d+)_\d+\.out", m.name).group(1): tf.extractfile(m).read().decode()
                for m in tf.getmembers() if re.fullmatch(r"cf/ev_rl_\w+_s\d+_\d+\.out", m.name)}
    assert len(logs) == 10
    for run, log in logs.items():
        ns = {"R": pd.read_csv(CF / run / "eval_rl.csv.gz"), "pd": pd, "np": np}
        exec(agg, ns)
        rows = log[log.rindex("        n  reward_eh"):].splitlines()
        cols = rows[0].split()
        logged = pd.DataFrame([[float(x) for x in r.split()[1:]] for r in rows[2:] if r.strip()], columns=cols)
        assert np.abs(ns["g"].round(3)[cols].to_numpy(float) - logged.to_numpy()).max() == 0, run


def test_eval_rl_edit_is_path_only():
    try:
        old = subprocess.run(["git", "-C", str(WS), "show", f"{SNAPSHOT}:workshop/cf/eval_rl.py"],
                             capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("snapshot commit not available")
    new = (CF / "eval_rl.py").read_text()
    assert len(new.splitlines()) == len(old.splitlines())  # line numbers cited by the audit stay valid
    changed = [l for l in difflib.ndiff(old.splitlines(), new.splitlines()) if l[:2] in ("- ", "+ ")]
    assert all(ORIG_ROOT in l for l in changed if l.startswith("- "))
    assert all("ROOT" in l for l in changed if l.startswith("+ "))
    assert f'os.environ.get("DATA_ROOT", "{ORIG_ROOT}")' in new  # default = the old hard-coded root


# ---- Real job bodies with fake GPU, Python and flock: the non-DRY_RUN path, end to end. ----
STUB_PY = r"""#!/bin/bash
echo "$0 cwd=$PWD args=$* CF_BLOCK_RAD=${CF_BLOCK_RAD-unset} OMP_NUM_THREADS=${OMP_NUM_THREADS-unset} PYTHONDONTWRITEBYTECODE=${PYTHONDONTWRITEBYTECODE-unset}" >> "$STUB_LOG"
case "$1" in
  -c) exit 0 ;;                                         # env import checks, MatterSim fetch
  -) cat > /dev/null; echo "STUB_CHECK $*"; exit "${STUB_CHECK_RC:-0}" ;;   # cf_check / cf_eval_compare
  -m) while [ $# -gt 0 ]; do [ "$1" = --folder ] && f=$2; shift; done     # train_ppo: 60 epoch CSVs
      mkdir -p "$f/None_sub"; for i in $(seq -w 1 60); do echo relaxed_ehull > "$f/None_sub/relaxed_structures_ehull_440$i.csv"; done ;;
  *eval_rl.py) echo epoch > "$3/eval_rl.csv" ;;         # eval_rl.py --run <run>: writes <cwd>/<run>/eval_rl.csv
esac
"""
STUB_NVIDIA = """#!/bin/bash
case "$*" in *name,memory.total*) echo "NVIDIA RTX A5000, 24564" ;; *) echo "timestamp, memory.used [MiB]"; exec sleep 600 ;; esac
"""
STUB_FLOCK = """#!/bin/bash
[ $# -eq 1 ] || [ "$1" = -u ] && exit 0   # fd form: no-op
shift; exec "$@"                          # flock <file> <cmd...>
"""


def test_job_bodies_with_stubbed_gpu_and_python(tmp_path):
    t = tmp_path
    for path, text in [("bin/nvidia-smi", STUB_NVIDIA), ("bin/flock", STUB_FLOCK),
                       ("local/cfenv/bin/python", STUB_PY), ("local/pilot/bin/python", STUB_PY)]:
        (t / path).parent.mkdir(parents=True, exist_ok=True); (t / path).write_text(text); (t / path).chmod(0o755)
    orig = t / "data/cf/rl_orb_s44/None_sub"  # stand-in for the original run the E08 control re-judges
    orig.mkdir(parents=True)
    (t / "out/src/CrystalFormer/crystalformer").mkdir(parents=True)   # stand-in for the patched copy (cfrl/make_cf_src.py)
    for i in range(1, 61):
        (orig / f"relaxed_structures_ehull_{44000 + i}.csv").write_text("relaxed_ehull\n")
    data_before = sorted(p.relative_to(t) for p in (t / "data").rglob("*"))
    out, log = t / "out", t / "stub.log"
    base = {"PATH": f"{t}/bin:{os.environ['PATH']}", "HOME": str(t / "home"), "USER": "anish", "SLURM_SUBMIT_DIR": str(EXP),
            "DATA_ROOT": str(t / "data"), "OUT_ROOT": str(out), "LOCAL_TMP": str(t / "local"), "MATSCI_SRC": str(WS),
            "CUDA_VISIBLE_DEVICES": "0", "STUB_LOG": str(log),
            "OMP_NUM_THREADS": "7", "CF_BLOCK_RAD": "1"}  # a careless submitting shell: the jobs must override both

    def job(exp, task, **extra):
        log.write_text("")
        p = subprocess.run(["bash", str(SCRIPT[exp])], env={**base, **extra, "SLURM_ARRAY_TASK_ID": str(task)},
                           capture_output=True, text=True, timeout=60)
        return p, log.read_text().splitlines()

    def call(lines, marker):
        return next(line for line in lines if marker in line)

    # E06 task 0 over a half-finished folder (59 epochs): moved aside, retrained, checked against the right REF
    run = out / "E06/rl_orbm_s44"
    (run / "None_sub").mkdir(parents=True)
    for i in range(1, 60):
        (run / f"None_sub/relaxed_structures_ehull_{44000 + i}.csv").write_text("x\n")
    p, calls = job("E06", 0)
    assert p.returncode == 0, p.stdout + p.stderr
    partial = list((out / "E06").glob("rl_orbm_s44.partial.*"))
    assert len(partial) == 1 and len(list(partial[0].glob("*/relaxed_*.csv"))) == 59
    assert len(list(run.glob("None_sub/relaxed_structures_ehull_*.csv"))) == 60
    assert (run / "vram/link1/vram_trace.csv").read_text().startswith("timestamp")  # trace per chain link, in the run folder
    assert "CF_BLOCK_RAD=1" in (run / "provenance.txt").read_text()
    train = call(calls, "-m crystalformer.cli.train_ppo")
    assert f"cwd={out}/E06 " in train and "--folder ./rl_orbm_s44/" in train
    assert "CF_BLOCK_RAD=1 OMP_NUM_THREADS=unset PYTHONDONTWRITEBYTECODE=1" in train
    assert (run / "checks.txt").read_text().strip() == f"STUB_CHECK - {run} {WS}/cf/rl_orb_s44 1"

    # Complete folder: skipped, nothing retrained
    p, calls = job("E06", 0)
    assert p.returncode == 0 and "already has 60 epochs" in p.stdout and calls == []

    # E06 task 1: REF is the unmasked defended run; a MASK_CHECK failure (exit 7) fails the job
    p, calls = job("E06", 1, STUB_CHECK_RC="7")
    assert p.returncode == 7 and "MASK_CHECK failed" in p.stdout
    assert f"{WS}/cf/rl_def2_s44 1" in call(calls, "args=- ")

    # E07 task 1 (defended s45, unmasked): the shell's CF_BLOCK_RAD=1 must not leak in; no mask check
    p, calls = job("E07", 1)
    assert p.returncode == 0, p.stdout + p.stderr
    assert "CF_BLOCK_RAD=unset OMP_NUM_THREADS=unset" in call(calls, "-m crystalformer.cli.train_ppo")
    assert not (out / "E07/rl_def2_s45/checks.txt").exists()

    # E08 task 0: symlink into E06, eval_rl.csv written under E08 only
    p, calls = job("E08", 0)
    assert p.returncode == 0, p.stdout + p.stderr
    link = out / "E08/rl_orbm_s44/None_sub"
    assert link.is_symlink() and Path(os.readlink(link)) == run / "None_sub"
    assert (out / "E08/rl_orbm_s44/eval_rl.csv").exists() and not (run / "eval_rl.csv").exists()
    assert f"cwd={out}/E08 " in call(calls, "eval_rl.py") and "OMP_NUM_THREADS=unset" in call(calls, "eval_rl.py")

    # E08 task 2: its E07 run (published s45) was never trained, so it must refuse
    p, _ = job("E08", 2)
    assert p.returncode == 5 and "INPUT_FAIL" in p.stdout

    # E08 control: reads the original in place, writes under E08/control, compares with the stored eval in the repo
    p, calls = job("E08", len(TASKS["E08"]) - 1)
    assert p.returncode == 0, p.stdout + p.stderr
    ctl = out / "E08/control/rl_orb_s44"
    assert Path(os.readlink(ctl / "None_sub")) == orig and (ctl / "eval_rl.csv").exists()
    assert (ctl / "control.txt").read_text().strip() == f"STUB_CHECK - {ctl}/eval_rl.csv {WS}/cf/rl_orb_s44/eval_rl.csv.gz"
    p, _ = job("E08", len(TASKS["E08"]) - 1, STUB_CHECK_RC="6")
    assert p.returncode == 6  # EVAL_CONTROL_MISMATCH fails the task

    assert sorted(p.relative_to(t) for p in (t / "data").rglob("*")) == data_before  # DATA_ROOT never written
