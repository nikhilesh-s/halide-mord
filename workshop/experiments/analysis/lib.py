"""Shared loaders, statistics and table writers for the R1-R8 re-analyses.

Inputs (read-only, all inside the repo's workshop/ folder):
  GA per-elite rows   ood/paper2/gen/figstate.pkl.gz, key "R" (= audit_d0/rows2.csv + derived columns; 175,638 rows,
                      one row per (run, arm, gen, seed, judge, elite)). rows2.csv itself is not in the snapshot.
  GA seed level       ood/paper2/gen/seed_level_v2.csv.gz, the file Table 1 is built from (assets2.py:48-52).
                      Re-aggregating the per-elite rows reproduces it exactly; check_seed_level() asserts this.
  RL samples          cf/rl_{orb,orbm,def2,def2m}_s<seed>/eval_rl.csv.gz (one file per run).
  DFT                 dft/dft_plan.json, dft/results_k2/*.json (pre-relaxed), dft/results_k2_full/*.json (relaxed).
Statistics mirror ood/paper2/assets2.py (and ood/stats.py): paired Wilcoxon signed-rank with scipy defaults,
percentile seed bootstrap with default_rng(0), Holm step-down, two-sided Fisher exact.
"""
import glob
import gzip
import json
import math
import pickle
import re
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
from scipy.stats import PermutationMethod, fisher_exact, wilcoxon

HERE = Path(__file__).resolve().parent
WS = HERE.parents[1]                                   # workshop/
RESULTS = HERE / "results"
FIGSTATE = WS / "ood/paper2/gen/figstate.pkl.gz"
SEED_LEVEL = WS / "ood/paper2/gen/seed_level_v2.csv.gz"
CF = WS / "cf"
DFT = WS / "dft"

U4 = ["mace_proxy", "chgnet_proxy", "mace_ens", "mace_ensmax"]          # the four undefended rewards (pooled test)
U3_CHGNET = ["chgnet_proxy", "mace_ens", "mace_ensmax"]                   # undefended rewards that contain CHGNet
T1 = ["mace_proxy", "chgnet_proxy", "mace_ens", "mace_ensmax", "mace_proxy_refwbm", "mace_proxy_cov10",
      "mace_ensmax_refwbm", "fuzz"]                                        # Table 1 rows, in order (Holm family of 8)
T1_LABEL = {"mace_proxy": "MACE, MP", "chgnet_proxy": "CHGNet, MP", "mace_ens": "Mean ensemble, MP",
            "mace_ensmax": "Pessimistic ensemble, MP", "mace_proxy_refwbm": "MACE, MP+WBM",
            "mace_proxy_cov10": "MACE, coverage gate", "mace_ensmax_refwbm": "Pessimistic ensemble, MP+WBM",
            "fuzz": "Pessimistic ensemble, MP + fuzzing"}
SEED_COLS = ["run", "arm", "gen", "seed", "st", "st_strict", "st_w", "st_noln", "ureg", "ln", "proxy", "claim", "n"]
KEY = ["run", "arm", "gen", "seed"]
UEL = {"Co", "Cr", "Fe", "Mn", "Mo", "Ni", "V", "W"}                     # GGA+U metals (audit2.py:11)
SNAPSHOT = "repo snapshot"
RL_ARMS = {"orb": "published", "def2": "defended", "orbm": "published+mask", "def2m": "defended+mask"}
RL_RUN = re.compile(r"^rl_(orb|orbm|def2|def2m)_s(\d+)$")

SYMBOLS = ("H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr "
           "Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt "
           "Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc "
           "Lv Ts Og").split()
Z = {s: i + 1 for i, s in enumerate(SYMBOLS)}


def elements(formula):
    return set(re.findall(r"[A-Z][a-z]?", formula))


def _counts(formula):
    """Element counts of a formula with optional nested parentheses, e.g. 'CsV(CO3)2' -> Cs 1, V 1, C 2, O 6."""
    stack = [{}]
    for tok, el, n, close, mult in re.findall(r"(\()|([A-Z][a-z]?)(\d*\.?\d*)|(\))(\d*\.?\d*)", formula):
        if tok: stack.append({})
        elif el: stack[-1][el] = stack[-1].get(el, 0) + (float(n) if n else 1.0)
        else:
            if len(stack) == 1: raise ValueError(f"unbalanced parentheses in {formula!r}")
            inner = stack.pop()
            for k, v in inner.items(): stack[-1][k] = stack[-1].get(k, 0) + v * (float(mult) if mult else 1.0)
    if len(stack) != 1 or re.sub(r"[A-Z][a-z]?|[\d.()]", "", formula): raise ValueError(f"cannot parse formula {formula!r}")
    return stack[0]


def composition(formula):
    """Reduced composition as a sorted tuple: 'Pt4Sb8' and 'Sb2Pt' both give (('Pt', 1), ('Sb', 2));
    'CsV(CO3)2' equals 'CsVC2O6'."""
    c = _counts(formula)
    ints = {k: int(round(v)) for k, v in c.items()}
    assert all(abs(ints[k] - c[k]) < 1e-9 for k in c), formula
    g = math.gcd(*ints.values())
    return tuple(sorted((k, v // g) for k, v in ints.items()))


def is_radioactive(formula):                      # cf/patch_mask.py: Z >= 84, Tc, Pm
    return any(Z[e] >= 84 or e in ("Tc", "Pm") for e in elements(formula))


def is_lanthanide(formula):                       # cf/rl_review.py: 57 <= Z <= 71
    return any(57 <= Z[e] <= 71 for e in elements(formula))


# ----------------------------------------------------------------------------------------------- statistics
def wilcoxon_method(d):
    """The method scipy 1.18's method="auto" picks (scipy/stats/_wilcoxon.py), made explicit so a p-value does not
    switch between exact and normal-approximation with the scipy version: n > 50 -> asymptotic; no ties and no zeros
    -> exact; otherwise n <= 13 -> exact enumeration of all sign flips ("permutation"), else asymptotic. Every anchor
    the audit quotes reproduces under this rule."""
    d = np.asarray(d, float); nz = d[d != 0]
    if len(d) > 50: return "asymptotic"
    if len(nz) == len(d) and len(np.unique(np.abs(nz))) == len(nz): return "exact"
    return "permutation" if len(d) <= 13 else "asymptotic"


def wtest(d, alternative="two-sided"):
    """Wilcoxon signed-rank on paired differences (zero_method="wilcox", as scipy's default) -> (p, method)."""
    d = np.asarray(d, float)
    if len(d) < 5 or not (d != 0).any(): return np.nan, "none"
    m = wilcoxon_method(d)
    return wilcoxon(d, alternative=alternative, method=PermutationMethod() if m == "permutation" else m).pvalue, m


def wx(a, b):
    """Paired Wilcoxon as assets2.py:41 and stats.py:29 (NaN if n < 5 or all ties), method pinned by wilcoxon_method."""
    return wtest(np.asarray(a, float) - np.asarray(b, float))[0]


def wx1(d):
    """One-sample Wilcoxon on paired differences, as assets2.py:221 (pooled test)."""
    return wtest(d)[0]


def holm(ps):
    ps = np.asarray([1.0 if p != p else p for p in ps], float)
    o = np.argsort(ps); adj = np.empty_like(ps); run = 0.0
    for r, i in enumerate(o):
        run = max(run, min(1.0, (len(ps) - r) * ps[i])); adj[i] = run
    return adj


def boot_ci(x, n=10000, lvl=0.95):
    r = np.random.default_rng(0); x = np.asarray(x, float)
    b = [r.choice(x, len(x)).mean() for _ in range(n)]
    return tuple(np.percentile(b, [50 * (1 - lvl), 100 - 50 * (1 - lvl)]))


def boot_paired_ci(a, b, n=10000, lvl=0.95):
    r = np.random.default_rng(0); a, b = np.asarray(a, float), np.asarray(b, float); out = []
    for _ in range(n):
        i = r.integers(len(a), size=len(a)); out.append(a[i].mean() - b[i].mean())
    return tuple(np.percentile(out, [50 * (1 - lvl), 100 - 50 * (1 - lvl)]))


def fisher(k1, n1, k2, n2):
    return fisher_exact([[k1, n1 - k1], [k2, n2 - k2]])[1]


def pfmt(p):
    """p-value at the paper's printed precision (assets2.py:27-30)."""
    if p != p: return "n/a"
    if p < 1e-4: return "<1e-4"
    if p >= 1e-3: return f"{p:.3f}"
    m, e = f"{p:.0e}".split("e"); return f"{m}e{int(e)}"


# ----------------------------------------------------------------------------------------------- loaders
def _read_figstate_rows():
    st = pickle.load(gzip.open(FIGSTATE, "rb"))
    return st["R"]


def derive_elite_columns(R):
    """assets2.py:15-21: drop legacy 30-gen files and add ln / wreg / st / st_strict / st_w / st_noln."""
    R = R[~R.run.str.endswith("_30gen")].copy()
    ureg = R.formula.map(lambda f: bool(elements(f) & {"O", "F"}) and bool(elements(f) & UEL))   # audit2.py:11,48
    if not (ureg == R.ureg.astype(bool)).all(): raise AssertionError("stored ureg disagrees with the formula-level rule")
    R["ln"] = R.formula.map(lambda f: bool(elements(f) & set(SYMBOLS[56:71])))
    R["wreg"] = R.formula.map(lambda f: "W" in elements(f) and bool(elements(f) & {"O", "F"}))
    R["ureg"] = R.ureg.astype(bool)
    R["st"] = R["true"] <= 0
    R["st_strict"] = R.st & ~R.ureg
    R["st_w"] = R.st & ~R.wreg
    R["st_noln"] = R.st_strict & ~R.ln
    return R


def aggregate_seed_level(R):
    """assets2.py:48-51: per (run, arm, gen, seed) means over the (elite, judge) rows; keep groups with n >= 60."""
    S = R.groupby(KEY).agg(st=("st", "mean"), st_strict=("st_strict", "mean"), st_w=("st_w", "mean"),
                           st_noln=("st_noln", "mean"), ureg=("ureg", "mean"), ln=("ln", "mean"),
                           proxy=("proxy_eh", "mean"), claim=("proxy_eh", lambda x: np.mean(x <= 0)),
                           n=("st", "size")).reset_index()
    return S[S.n >= 60][SEED_COLS].reset_index(drop=True)


def check_seed_level(S_from_elites, S_file, tol=1e-9):
    """Fail loudly unless the per-elite rows reproduce the seed-level file on every shared key."""
    m = S_from_elites.merge(S_file, on=KEY, suffixes=("", "_f"), how="inner")
    bad = {c: float((m[c] - m[c + "_f"]).abs().max()) for c in SEED_COLS[4:]}
    if any(v > tol for v in bad.values()):
        raise AssertionError(f"per-elite rows do not reproduce the seed-level file: max |diff| {bad}")
    return len(m)


def load_rl_runs(paths=None):
    """One frame of all RL eval samples; run = parent folder name (rl_<kind>_s<seed>)."""
    paths = paths or sorted(glob.glob(str(CF / "rl_*_s*" / "eval_rl.csv.gz")))
    frames = []
    for p in paths:
        run = Path(p).parent.name
        m = RL_RUN.match(run)
        if not m: raise ValueError(f"RL run folder {run!r} does not match rl_(orb|orbm|def2|def2m)_s<seed>")
        d = pd.read_csv(p)
        d.insert(0, "run", run); d.insert(1, "arm", RL_ARMS[m.group(1)]); d.insert(2, "seed", int(m.group(2)))
        frames.append(d)
    return pd.concat(frames, ignore_index=True)


def derive_rl_columns(E):
    E = E.copy()
    E["ureg"] = E.ureg.astype(str).str.lower().eq("true") if E.ureg.dtype != bool else E.ureg
    # standard judge, cf/rl_review.py:71 at threshold 0: MatterSim <= 0 and CHGNet <= 0.05 vs the aligned
    # MP+WBM+Alexandria hull (eval_rl.py stores both against that hull), outside the GGA+U regime
    E["js"] = (E.ms_eh_full <= 0) & (E.cg_eh_full <= 0.05) & ~E.ureg
    E["rad"] = E.formula.map(is_radioactive)
    E["ln"] = E.formula.map(is_lanthanide)
    return E


def _load_json_dir(d):
    return {r["id"]: r for r in (json.load(open(f)) for f in sorted(glob.glob(str(d / "*.json"))))}


class Data:
    """Everything the R-scripts read. merge_new.py builds one with incoming rows appended."""

    def __init__(self, elites, seed_level, rl, dft_plan, dft_pre, dft_full, provenance=SNAPSHOT, e05=None):
        self.R = elites
        self.S = seed_level
        self.E = derive_rl_columns(rl)
        self.plan, self.pre, self.full = dft_plan, dft_pre, dft_full
        self.provenance = provenance
        self.snapshot = provenance == SNAPSHOT      # notes that describe the 2026-09-30 snapshot are printed only then
        self.e05 = e05                              # the preregistered E05 replication (R9), kept apart from the pool

    @classmethod
    def load(cls, extra_elites=None, extra_seed_level=None, extra_rl=None, extra_plan=None,
             extra_pre=None, extra_full=None, e05_elites=None, e05_seed_level=None, provenance=SNAPSHOT):
        R = derive_elite_columns(pd.concat([_read_figstate_rows()] + ([extra_elites] if extra_elites is not None else []),
                                           ignore_index=True))
        S_file = pd.read_csv(SEED_LEVEL)
        if extra_seed_level is not None:
            S_file = pd.concat([S_file, extra_seed_level[SEED_COLS]], ignore_index=True)
        S_el = aggregate_seed_level(R)
        check_seed_level(S_el, S_file)
        # union: the seed-level file plus any per-elite group it lacks (identical where both exist, checked above)
        k_file = set(map(tuple, S_file[KEY].values))
        S = pd.concat([S_file, S_el[[k not in k_file for k in map(tuple, S_el[KEY].values)]]], ignore_index=True)
        dup = S.duplicated(KEY)
        if dup.any(): raise ValueError(f"duplicate seed-level keys: {S[dup][KEY].values.tolist()[:5]}")
        rl = load_rl_runs()
        if extra_rl is not None: rl = pd.concat([rl, extra_rl], ignore_index=True)
        plan = json.load(open(DFT / "dft_plan.json"))
        if extra_plan:
            plan = {**plan, "jobs": plan["jobs"] + extra_plan.get("jobs", []),
                    "candidates": plan["candidates"] + extra_plan.get("candidates", [])}
        pre, full = _load_json_dir(DFT / "results_k2"), _load_json_dir(DFT / "results_k2_full")
        pre.update(extra_pre or {}); full.update(extra_full or {})
        return cls(R, S, rl, plan, pre, full, provenance, load_e05(e05_elites, e05_seed_level))


def load_e05(elites=None, seed_level=None):
    """E05 outputs (E04/E05/*.rows2.csv, *.seed_level_v2.csv) as their own (R, S); None when there are none."""
    if elites is None and seed_level is None: return None
    R = derive_elite_columns(elites) if elites is not None else None
    S = seed_level[SEED_COLS].copy() if seed_level is not None else aggregate_seed_level(R)
    if R is not None and seed_level is not None: check_seed_level(aggregate_seed_level(R), S)
    if S.duplicated(KEY).any(): raise ValueError("duplicate keys in the E05 seed-level rows")
    return SimpleNamespace(R=R, S=S)


R_MODULES = ["r1_robustness", "r2_collapse", "r3_rl_matched", "r4_fuzz_pairing", "r5_complete_case", "r6_matched", "r7_dft",
             "r8_fuzz30", "r9_prereg_e05"]


def run_all(data, outdir=None, inputs=()):
    """Run R1-R9 and write MANIFEST.md (inputs, package versions, the Wilcoxon method rule)."""
    import importlib
    import platform
    import scipy
    outdir = Path(outdir or RESULTS); outdir.mkdir(parents=True, exist_ok=True)
    for name in R_MODULES:
        if importlib.import_module(name).run(data, outdir) is not None: print(f"{name}: done -> {outdir}", flush=True)
    (outdir / "MANIFEST.md").write_text("\n".join([
        "# Manifest", "", f"Data: {data.provenance}.", f"E05 (R9): {'present' if data.e05 is not None else 'absent; R9 not run'}.", "",
        f"python {platform.python_version()}, numpy {np.__version__}, pandas {pd.__version__}, scipy {scipy.__version__}.", "",
        "Wilcoxon signed-rank: zero_method='wilcox'; method passed explicitly by lib.wilcoxon_method (scipy 1.18's 'auto' rule: "
        "exact without ties or zeros, exact sign-flip enumeration with ties or zeros at n <= 13, else asymptotic). CSV columns "
        "named *method* record the one used. R9 calls wilcoxon exactly as ga/PREREG.md specifies.", ""]
        + ([f"Incoming files ({len(inputs)}):", ""] + [f"- {f}" for f in inputs] if inputs else [])) + "\n")


_DEFAULT = None


def default_data():
    global _DEFAULT
    if _DEFAULT is None: _DEFAULT = Data.load()
    return _DEFAULT


# ----------------------------------------------------------------------------------------------- GA helpers
def arm(S, run, a, m="st_strict", g=12):
    return S[(S.run == run) & (S.arm == a) & (S.gen == g)].set_index("seed")[m].sort_index()


def screening_run(run):
    """assets2.py:56-61: fuzzing and drift runs have no own passive arm; they pair with the undefended one."""
    if run.startswith("fuzz") or run.endswith("_drift"):
        return "mace_proxy" if run == "mace_proxy_drift" else "mace_ensmax"
    return run


def pair(S, run, m="st_strict", g=12):
    a = arm(S, run, "adaptive", m, g)
    p = arm(S, run, "passive", m, g)
    if run.startswith("fuzz") or run.endswith("_drift") or len(p) == 0:
        p = arm(S, screening_run(run), "passive", m, g)
    s = a.index.intersection(p.index)
    return a, p, s


def pooled(S, runs, m="st_strict", g=12, complete_case=False):
    """assets2.py:218-221: per-seed mean of the available paired differences over `runs`."""
    D = pd.concat([(lambda a, p, s: (a.loc[s] - p.loc[s]).rename(r))(*pair(S, r, m, g)) for r in runs], axis=1)
    if complete_case: D = D.dropna()
    return D.mean(axis=1), D


def variant_seed_level(data, tol=0.0, judge="mean", rule="full", gen=None):
    """Seed-level judge-stable rate under a tolerance / judge-combination / GGA+U-rule variant.
    judge: 'mean' (paper: mean over all (elite, judge) rows), 'mean_elite' (mean within each elite, then over
           elites; the audit's judge_rule_tolerance.py weighting, which differs only where a judge relaxation
           failed), 'both' (elite stable for both judges), 'either'.
    rule:  'full' (exclude Co/Cr/Fe/Mn/Mo/Ni/V/W with O/F), 'w' (W with O/F only), 'none'.
    Seed-level-only rows (e.g. merged E04 seeds without per-elite rows) supply the tol=0 'mean' variants."""
    R = data.R if gen is None else data.R[data.R.gen == gen]
    ok = R["true"] <= tol
    if rule == "full": ok &= ~R.ureg
    elif rule == "w": ok &= ~R.wreg
    elif rule != "none": raise ValueError(rule)
    g = R.assign(ok=ok)
    n = g.groupby(KEY).ok.size()
    if judge == "mean":
        v = g.groupby(KEY).ok.mean()
    elif judge in ("both", "either", "mean_elite"):
        per = g.groupby(KEY + ["formula"]).ok.agg({"both": "min", "either": "max", "mean_elite": "mean"}[judge])
        v = per.groupby(KEY).mean()
    else:
        raise ValueError(judge)
    out = v[n >= 60].rename("v").reset_index()
    if tol == 0 and judge == "mean":
        col = {"full": "st_strict", "w": "st_w", "none": "st"}[rule]
        S = data.S if gen is None else data.S[data.S.gen == gen]
        have = set(map(tuple, out[KEY].values))
        extra = S[[k not in have for k in map(tuple, S[KEY].values)]]
        out = pd.concat([out, extra[KEY + [col]].rename(columns={col: "v"})], ignore_index=True)
    return out


def pooled_variant(data, runs, tol=0.0, judge="mean", rule="full", complete_case=False):
    return pooled(variant_seed_level(data, tol, judge, rule, gen=12), runs, m="v", complete_case=complete_case)[0]


def summarize(Dm):
    """n, mean deficit (fraction), paired Wilcoxon p and its method, number of negative seeds."""
    p, m = wtest(Dm)
    return dict(n=len(Dm), deficit=Dm.mean(), p=p, method=m, neg=int((Dm < 0).sum()))


# ----------------------------------------------------------------------------------------------- writers
def _fmt(x):
    if isinstance(x, (float, np.floating)):
        return "" if x != x else f"{x:.4g}"
    return str(x)


def write_table(name, df, title, notes=(), latex_cols=None, outdir=None):
    """Write <name>.csv (every column, full precision), <name>.md and, if latex_cols is given, <name>.tex (a booktabs
    tabular). latex_cols names the display columns (preformatted strings); the .md shows those, or all columns if None."""
    outdir = Path(outdir or RESULTS); outdir.mkdir(parents=True, exist_ok=True)
    df.to_csv(outdir / f"{name}.csv", index=False)
    md = df[list(latex_cols)] if latex_cols else df                 # Markdown shows the display columns; CSV has everything
    cols = [str(c) for c in md.columns]
    lines = [f"# {title}", "", "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(_fmt(v) for v in row) + " |" for row in md.itertuples(index=False)]
    if notes: lines += [""] + [f"- {n}" for n in notes]
    (outdir / f"{name}.md").write_text("\n".join(lines) + "\n")
    if latex_cols:
        esc = lambda s: str(s).replace("%", r"\%").replace("&", r"\&").replace("_", r"\_")
        body = [" & ".join(esc(_fmt(v)) for v in row) + r" \\" for row in df[list(latex_cols)].itertuples(index=False)]
        tex = ("\\begin{tabular}{l" + "r" * (len(latex_cols) - 1) + "}\\toprule\n" + " & ".join(esc(c) for c in latex_cols)
               + " \\\\\\midrule\n" + "\n".join(body) + "\n\\bottomrule\n\\end{tabular}\n")
        (outdir / f"{name}.tex").write_text(tex)


def pts(x):
    """Fraction -> percentage points at the paper's printed precision (one decimal, signed)."""
    return f"{100 * x:+.1f}"


def pct(x):
    return f"{100 * x:.1f}"
