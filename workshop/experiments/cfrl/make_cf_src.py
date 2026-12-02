"""Build the patched CrystalFormer copy the chained CF-RL jobs (E06, E07) import, without touching $DATA_ROOT/CrystalFormer.

usage: make_cf_src.py <DATA_ROOT/CrystalFormer> <destination>      (run once on the login node; idempotent)

Three changes against the checkout (3: cfrl/patch_degenerate.py, a guard for degenerate cells in the defended reward):
  1. reinforce/reward.py <- reinforce/reward.py.pre_sp, the reward module the original September runs used (the
     checkout's current reward.py carries later local edits that are not part of this study).
  2. reinforce/ppo.py: exact freeze/resume. train() keeps everything one epoch hands to the next (params, opt_state,
     PRNG key, reward baseline, replay buffer, running minimum) in $CF_RESUME_STATE: every $CF_RESUME_EVERY epochs as a
     crash fallback, and before $CF_DEADLINE (unix time) when another epoch would not fit, after which the process
     exits with code 85 (FROZEN). A restarted run loads that state and continues with the next epoch. pretrain_params
     (the KL anchor) is still the --restore_path checkpoint, so the objective is the same as in one uninterrupted
     process. Without CF_RESUME_STATE the code path is the original one.
"""
import os
import shutil
import sys

src, dst = sys.argv[1], sys.argv[2]
tmp = dst + ".tmp"
shutil.rmtree(tmp, ignore_errors=True)
shutil.copytree(src, tmp, ignore=shutil.ignore_patterns(".git", "build", "__pycache__", "*.pyc"))
r = os.path.join(tmp, "crystalformer/reinforce")
shutil.copyfile(os.path.join(r, "reward.py.pre_sp"), os.path.join(r, "reward.py"))

p = os.path.join(r, "ppo.py")
s = open(p).read()


def sub(old, new):
    global s
    assert s.count(old) == 1, f"ppo.py changed, cannot find: {old!r}"
    s = s.replace(old, new)


sub('''    log_filename = os.path.join(path, "data.txt")
''', '''    # ---- freeze/resume (matsci-rerun cfrl/make_cf_src.py) ----
    import time as _fr_time, pickle as _fr_pickle, numpy as _fr_np
    _FR_PATH = os.environ.get("CF_RESUME_STATE")
    _FR_DEADLINE = float(os.environ.get("CF_DEADLINE", "inf"))
    _FR_EVERY = int(os.environ.get("CF_RESUME_EVERY", "5"))
    _fr_state = None
    if _FR_PATH and os.path.exists(_FR_PATH):
        with open(_FR_PATH, "rb") as _h:
            _fr_state = _fr_pickle.load(_h)
        _lf = os.path.join(path, "data.txt")
        if os.path.exists(_lf):   # drop data.txt rows of epochs after the saved state (a crash can leave a few)
            _rows = open(_lf).read().splitlines(True)
            _keep = [l for l in _rows if not (l.split() and l.split()[0].isdigit() and int(l.split()[0]) > _fr_state["epoch"])]
            open(_lf, "w").writelines(_keep)
        print("RESUME from %s: epoch %d done" % (_FR_PATH, _fr_state["epoch"]), flush=True)
    log_filename = os.path.join(path, "data.txt")
''')

sub('''    global_ehull_min = jnp.inf
    for epoch in range(epoch_finished+1, epoch_finished+epochs+1):
''', '''    global_ehull_min = jnp.inf
    _fr_start = epoch_finished + 1
    if _fr_state is not None:
        _j = lambda t: jax.tree_util.tree_map(jnp.asarray, t)
        params, opt_state, key = _j(_fr_state["params"]), _j(_fr_state["opt_state"]), _j(_fr_state["key"])
        baseline, exp_buffer = _j(_fr_state["baseline"]), _j(_fr_state["exp_buffer"])
        global_ehull_min = _j(_fr_state["global_ehull_min"])
        _fr_start = _fr_state["epoch"] + 1

    def _fr_save(epoch):
        st = jax.device_get({"epoch": epoch, "params": params, "opt_state": opt_state, "key": key, "baseline": baseline,
                             "exp_buffer": exp_buffer, "global_ehull_min": global_ehull_min})
        with open(_FR_PATH + ".tmp", "wb") as _h:
            _fr_pickle.dump(st, _h)
        os.replace(_FR_PATH + ".tmp", _FR_PATH)

    _fr_t = _fr_time.time(); _fr_slowest = 0.0
    for epoch in range(_fr_start, epoch_finished+epochs+1):
''')

sub('''            print("Save checkpoint file: %s" % ckpt_filename)
''', '''            print("Save checkpoint file: %s" % ckpt_filename)

        if _FR_PATH and epoch < epoch_finished + epochs:
            _now = _fr_time.time(); _fr_slowest = max(_fr_slowest, _now - _fr_t); _fr_t = _now
            if _now + 1.5 * _fr_slowest + 60 > _FR_DEADLINE:
                _fr_save(epoch); f.close()
                print("FROZEN after epoch %d (slowest epoch %.0f s, %.0f s to deadline)" % (epoch, _fr_slowest, _FR_DEADLINE - _now), flush=True)
                os._exit(85)
            if epoch % _FR_EVERY == 0:
                _fr_save(epoch)
''')
open(p, "w").write(s)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import patch_degenerate   # 3. defended reward: degenerate-cell guard (see patch_degenerate.py)
patch_degenerate.patch(tmp); patch_degenerate.patch_relax(tmp)
shutil.rmtree(dst, ignore_errors=True)
os.replace(tmp, dst)
print("CF_SRC ready:", dst)
