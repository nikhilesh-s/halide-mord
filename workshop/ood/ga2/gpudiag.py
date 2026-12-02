import os, multiprocessing as mp, time
from concurrent.futures import ProcessPoolExecutor
def _pick_gpu():
    devs = [d for d in os.environ.get("CUDA_VISIBLE_DEVICES", "0").split(",") if d != ""] or ["0"]
    ident = mp.current_process()._identity
    os.environ["CUDA_VISIBLE_DEVICES"] = devs[((ident[0] - 1) if ident else 0) % len(devs)]
_calc = None
def _init(kind):
    global _calc
    _pick_gpu(); import torch
    print(f"{kind} ident={mp.current_process()._identity} CVD={os.environ['CUDA_VISIBLE_DEVICES']} avail={torch.cuda.is_available()} n={torch.cuda.device_count()}", flush=True)
    if kind == "mattersim":
        from mattersim.forcefield import MatterSimCalculator
        _calc = MatterSimCalculator(load_path="MatterSim-v1.0.0-5M.pth", device="cuda")
    elif kind == "orb":
        from orb_models.forcefield import pretrained
        _calc = pretrained.orb_v3_conservative_inf_mpa(device="cuda", precision="float32-high", compile=False)
    elif kind == "mace":
        from mace.calculators import mace_mp; _calc = mace_mp(model="medium", device="cuda", default_dtype="float32")
def work(i):
    import torch; x = torch.ones(1000, 1000, device="cuda"); return float((x @ x).sum()), os.environ["CUDA_VISIBLE_DEVICES"], torch.cuda.memory_allocated()
if __name__ == "__main__":
    mp.set_start_method("spawn", force=True)
    print("parent CVD", os.environ.get("CUDA_VISIBLE_DEVICES"), flush=True)
    for kind, n in [("mace", 12), ("orb", 8), ("mattersim", 8), ("mattersim", 8)]:
        p = ProcessPoolExecutor(n, initializer=_init, initargs=(kind,))
        try: print(kind, "results devices:", sorted({r[1] for r in p.map(work, range(3 * n))}), flush=True)
        except Exception as e: print(kind, "POOL FAILED:", repr(e)[:200], flush=True)
        p.shutdown()
