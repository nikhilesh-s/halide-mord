"""A/B: does the _pick_gpu worker initializer hang single-GPU ORB pools? usage: hangdiag.py {pick|nopick}"""
import os, sys, time, json, multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
MODE = sys.argv[1]
def _pick_gpu():
    devs = [d for d in os.environ.get("CUDA_VISIBLE_DEVICES", "0").split(",") if d != ""] or ["0"]
    ident = mp.current_process()._identity
    os.environ["CUDA_VISIBLE_DEVICES"] = devs[((ident[0] - 1) if ident else 0) % len(devs)]
_calc = None
def _init():
    global _calc
    if MODE == "pick": _pick_gpu()
    import torch; torch.set_num_threads(1)
    from orb_models.forcefield import pretrained
    from orb_models.forcefield.calculator import ORBCalculator
    _calc = ORBCalculator(pretrained.orb_v3_conservative_inf_mpa(device="cuda", precision="float32-high", compile=False), device="cuda")
def relax(i):
    from ase.build import bulk
    from ase.optimize import FIRE
    from ase.filters import FrechetCellFilter
    a = bulk("NaCl", "rocksalt", a=5.6 + 0.01 * i).repeat((2, 1, 1)); a.calc = _calc
    t = time.time(); FIRE(FrechetCellFilter(a), logfile=None).run(fmax=0.05, steps=50)
    return i, round(time.time() - t, 2), os.environ.get("CUDA_VISIBLE_DEVICES")
if __name__ == "__main__":
    mp.set_start_method("spawn", force=True)
    print(MODE, "parent CVD", os.environ.get("CUDA_VISIBLE_DEVICES"), "ORDER", os.environ.get("CUDA_DEVICE_ORDER"), flush=True)
    t0 = time.time()
    with ProcessPoolExecutor(8, initializer=_init) as p:
        for r in p.map(relax, range(16), chunksize=1): print(f"[{time.time()-t0:.0f}s]", r, flush=True)
    print(MODE, "DONE", round(time.time() - t0), "s", flush=True)
