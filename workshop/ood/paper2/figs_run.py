# Re-render figures from cached state (gen/figstate.pkl[.gz] written by assets2.py), without rerunning the audit.
# OODROOT / CFROOT / EXPROOT override the cluster paths (e.g. a local checkout: OODROOT=workshop/ood CFROOT=workshop/cf; EXPROOT defaults to
# $OODROOT/../experiments/outputs, i.e. workshop/experiments/outputs, and supplies the E08 RL evals and the E12 locality control).
import pickle, gzip, os, re, itertools, numpy as np, pandas as pd
O = os.environ.get("OODROOT", "/n/fs/scratch/ak8686/ood"); G = f"{O}/paper2/gen"
_st = f"{G}/figstate.pkl"
globals().update(pickle.load(open(_st, "rb") if os.path.exists(_st) else gzip.open(_st + ".gz", "rb")))
ELS = lambda f: set(re.findall(r"[A-Z][a-z]?", f))
LNS = {"La", "Ce", "Pr", "Nd", "Pm", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho", "Er", "Tm", "Yb", "Lu"}
rng = np.random.default_rng(0)
def arm(run, a, m="st_strict", g=12): return S[(S.run == run) & (S.arm == a) & (S.gen == g)].set_index("seed")[m]
PASS = arm("mace_ensmax", "passive")
def rate(g, mdl, ref, u):
    e = (g.gold_eh if mdl else g.proxy_eh) + (g["shift"] if ref else 0.0); ok = e <= 0
    if u: ok = ok & ~g.ureg
    return ok.mean()
def shapley(g):
    f = ["model", "ref", "u"]; val = {bits: rate(g, *bits) for bits in itertools.product([0, 1], repeat=3)}; phi = {k: 0.0 for k in f}
    for perm in itertools.permutations(range(3)):
        cur = [0, 0, 0]
        for i in perm: before = val[tuple(cur)]; cur[i] = 1; phi[f[i]] += (before - val[tuple(cur)]) / 6
    return val[(0, 0, 0)], val[(1, 1, 1)], phi
exec(open(f"{O}/paper2/figs2.py").read())
