"""Every experiment job must state its GPU, VRAM, CPU, RAM and time up front, and be runnable from any account.

Run locally (no cluster needed):  uv run --no-project --with pytest pytest workshop/experiments/tests -q
"""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

EXP = Path(__file__).resolve().parents[1]
SCRIPTS = sorted(EXP.glob("*/E[0-9][0-9]_*.sbatch"))
HEADER_KEYS = ["EXPERIMENT:", "GPU:", "MIN_VRAM_GB:", "CPU:", "RAM:", "TIME:", "INPUTS:", "OUTPUTS:", "DEPENDS ON:"]


def header(text):
    return "\n".join(line for line in text.splitlines()[:40] if line.startswith("# "))


def sbatch_directives(text):
    return " ".join(line[len("#SBATCH"):] for line in text.splitlines() if line.startswith("#SBATCH"))


def test_scripts_exist():
    assert SCRIPTS, "no */E??_*.sbatch scripts found"


def test_ids_are_unique():
    ids = [p.name.split("_")[0] for p in SCRIPTS]
    assert len(ids) == len(set(ids)), ids


@pytest.mark.parametrize("path", SCRIPTS, ids=lambda p: p.name)
def test_header_states_resources(path):
    text = path.read_text()
    head = header(text)
    for key in HEADER_KEYS:
        assert key in head, f"{path.name}: header is missing {key}"
    assert path.name.split("_")[0] in head.split("EXPERIMENT:")[1].splitlines()[0]


@pytest.mark.parametrize("path", SCRIPTS, ids=lambda p: p.name)
def test_sbatch_requests_match_header(path):
    text = path.read_text()
    directives = sbatch_directives(text)
    assert re.search(r"(-t|--time)[ =]\S+", directives), f"{path.name}: no time limit"
    assert re.search(r"--mem[ =]\S+", directives), f"{path.name}: no memory request"
    assert re.search(r"(-c|--cpus-per-task)[ =]\d+", directives), f"{path.name}: no CPU request"
    vram = int(re.search(r"MIN_VRAM_GB:\s*(\d+)", header(text)).group(1))
    if vram > 0:
        assert "--gres=gpu" in directives, f"{path.name}: needs {vram} GB VRAM but requests no GPU"
        assert re.search(rf"require_vram\s+{vram}\b", text), f"{path.name}: must call 'require_vram {vram}'"
    else:
        assert "--gres=gpu" not in directives, f"{path.name}: MIN_VRAM_GB is 0 but a GPU is requested"


@pytest.mark.parametrize("path", SCRIPTS, ids=lambda p: p.name)
def test_portable_paths(path):
    text = path.read_text()
    assert 'source "$SLURM_SUBMIT_DIR/common/config.sh"' in text, f"{path.name}: must source common/config.sh"
    assert "ak8686" not in text, f"{path.name}: hard-codes a NetID path; use $DATA_ROOT / $OUT_ROOT"
    assert "$OUT_ROOT" in text or "${OUT_ROOT}" in text, f"{path.name}: outputs must go under $OUT_ROOT"


@pytest.mark.parametrize("path", SCRIPTS, ids=lambda p: p.name)
def test_bash_syntax(path):
    result = subprocess.run(["bash", "-n", str(path)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_common_scripts_parse():
    for path in [EXP / "submit.sh", *sorted((EXP / "common").glob("*.sh"))]:
        result = subprocess.run(["bash", "-n", str(path)], capture_output=True, text=True)
        assert result.returncode == 0, f"{path.name}: {result.stderr}"


THROTTLE = {"E01": 3, "E02": 5, "E04": 16, "E05": 6, "E07": 4}   # GPU etiquette: ~30 public A5000s; E04 is CPU-only


@pytest.mark.parametrize("path", SCRIPTS, ids=lambda p: p.name)
def test_array_throttle(path):
    m = re.search(r"--array=[^\s%]+(?:%(\d+))?", sbatch_directives(path.read_text()))
    got = int(m.group(1)) if m and m.group(1) else None
    assert got == THROTTLE.get(path.name.split("_")[0]), f"{path.name}: throttle %{got}"


def guard(path, data_root="/n/fs/scratch/ak8686"):
    cmd = 'source common/guards.sh; in_data_orig "$1"'
    env = {"PATH": "/usr/bin:/bin", "DATA_ROOT": data_root}
    return subprocess.run(["bash", "-c", cmd, "_", path], cwd=EXP, env=env).returncode == 0


def test_guard_allows_out_root_under_anish_scratch():
    """ak8686 runs the jobs, and his scratch IS DATA_ROOT: only the original subfolders are off-limits."""
    r = subprocess.run(["bash", "-c", 'source common/config.sh; echo "$OUT_ROOT $XDG_CACHE_HOME"'], cwd=EXP,
                       env={"PATH": "/usr/bin:/bin", "USER": "ak8686", "HOME": "/u/ak8686"}, capture_output=True, text=True)
    out_root, xdg = r.stdout.split()
    assert out_root == "/n/fs/scratch/ak8686/matsci-rerun" and not guard(out_root) and not guard(xdg)
    for d in ["ood", "rlenv", "cf", "dft", "CrystalFormer", "qeenv", "uvpython", "cache"]:
        root = "/n/fs/scratch/ak8686"
        assert guard(f"{root}/{d}") and guard(f"{root}/{d}/x/") and guard(f"{root}/{d}/x", f"{root}/")
    assert not guard("/n/fs/scratch/ak8686/oodx") and not guard("/n/fs/scratch/other/ood")


@pytest.mark.parametrize("family", ["ga", "cfrl", "dft"])
def test_preflight_guard_and_final_line(family, tmp_path):
    data = tmp_path / "ak8686"
    env = {"PATH": os.environ["PATH"], "HOME": str(tmp_path / "home"), "USER": "ak8686", "DATA_ROOT": str(data),
           "MATSCI_SRC": str(EXP.parent), "LOCAL_TMP": str(tmp_path / "local"), "QE_PYTHON": sys.executable}
    for out_root, refused in [(data / "matsci-rerun", False), (data / "ood/x", True)]:
        r = subprocess.run(["bash", str(EXP / family / "preflight.sh")], env={**env, "OUT_ROOT": str(out_root)},
                           capture_output=True, text=True, timeout=300)
        assert ("inside an original DATA_ROOT subfolder" in r.stdout) == refused, r.stdout
        assert re.fullmatch(r"PREFLIGHT FAILED: \d+ missing", r.stdout.splitlines()[-1]) and r.returncode == 1, r.stdout
