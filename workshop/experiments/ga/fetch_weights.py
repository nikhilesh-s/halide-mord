"""Load the downloaded models once, on CPU, with the constructors the GA scripts use (ood/expB.py:44,55,58), so their
weights are in the caches before any pool worker starts. CHGNet ships inside the package. Prints WEIGHTS_OK."""
from mace.calculators import mace_mp
from mattersim.forcefield import MatterSimCalculator
from orb_models.forcefield import pretrained

mace_mp(model="medium", device="cpu", default_dtype="float32")
pretrained.orb_v3_conservative_inf_mpa(device="cpu", precision="float32-high", compile=False)
MatterSimCalculator(load_path="MatterSim-v1.0.0-5M.pth", device="cpu")
print("WEIGHTS_OK", flush=True)
