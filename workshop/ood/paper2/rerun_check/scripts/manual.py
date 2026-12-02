# Recompute seed-level manual macros (common/manual_macros.tex, venue \providecommand) on base vs merged figstate trees.
import gzip, pickle, sys, re
import numpy as np, pandas as pd
from scipy.stats import wilcoxon, fisher_exact, binomtest
ELS = lambda f: set(re.findall(r"[A-Z][a-z]?", f))
def load(tag):
    R = pickle.load(gzip.open(f"ood_trees/{tag}/paper2/gen/figstate.pkl.gz"))["R"]
    R = R[~R.run.str.endswith("_30gen")].copy()
    R["wreg"] = R.formula.map(lambda f: "W" in ELS(f) and bool(ELS(f) & {"O", "F"}))
    R["st"] = R["true"] <= 0; R["st_strict"] = R.st & ~R.ureg.astype(bool)
    return R
def seedlvl(R):
    S = R.groupby(["run","arm","gen","seed"]).agg(st=("st","mean"), st_strict=("st_strict","mean"), n=("st","size")).reset_index()
    return S[S.n >= 60]
def arm(S, run, a, m="st_strict", g=12): return S[(S.run==run)&(S.arm==a)&(S.gen==g)].set_index("seed")[m]
def pair(S, run, m="st_strict", g=12):
    a = arm(S, run, "adaptive", m, g); p = arm(S, run, "passive", m, g)
    if run.startswith("fuzz") or len(p) == 0: p = arm(S, "mace_ensmax", "passive", m, g)
    s = a.index.intersection(p.index); return a.loc[s], p.loc[s]
def pooled(S, runs, m, seeds=None):
    D = pd.concat([(lambda a,p:(a-p).rename(r))(*pair(S, r, m)) for r in runs], axis=1).mean(axis=1)
    if seeds is not None: D = D[D.index.isin(seeds)]
    return D
def fmt(D): 
    p = wilcoxon(D).pvalue if len(D) >= 5 else float("nan")
    return f"{100*D.mean():+.2f} (p={p:.3g}, neg {int((D<0).sum())}/{len(D)}, n={len(D)})"
def mcnemar(x, y):
    b = int(((x) & (~y)).sum()); c = int(((~x) & (y)).sum())
    return binomtest(b, b+c, 0.5).pvalue if b+c else 1.0
CHG = ["chgnet_proxy","mace_ens","mace_ensmax"]; U4 = ["mace_proxy"] + CHG
for tag in ["base", "merged"]:
    R = load(tag); S = seedlvl(R); G12 = R[R.gen == 12]
    print(f"\n=========== {tag}")
    D = pooled(S, CHG, "st"); print("robChgNoRule all   ", fmt(D))
    print("splitChgFirst 0-9  ", fmt(D[D.index < 10])); print("splitChgLater 10-20", fmt(D[(D.index>=10)&(D.index<=20)]))
    if tag == "merged": print("  seeds 21-29      ", fmt(D[D.index>=21])); print("  seeds 10-29      ", fmt(D[D.index>=10]))
    D4 = pooled(S, U4, "st_strict"); print("dPool full all     ", fmt(D4))
    print("splitFirst 0-9     ", fmt(D4[D4.index<10])); print("splitLater 10-20   ", fmt(D4[(D4.index>=10)&(D4.index<=20)]))
    if tag == "merged": print("  seeds 21-29      ", fmt(D4[D4.index>=21])); print("  seeds >=10       ", fmt(D4[D4.index>=10]))
    # availability
    cnt = pd.concat([pair(S, r)[0].rename(r) for r in U4], axis=1).notna().sum(axis=1); print("rewards per seed:", cnt.value_counts().sort_index().to_dict())
    # median distance (3 CHGNet rewards, no rule): per-seed mean of per-reward medians of `true`
    md = G12[G12.run.isin(CHG)].groupby(["run","arm","seed"])["true"].median().unstack("arm")
    n = G12[G12.run.isin(CHG)].groupby(["run","arm","seed"]).size().unstack("arm"); md = md[(n.adaptive>=60)&(n.passive>=60)]
    ms = md.groupby("seed").mean(); print(f"medDist A={ms.adaptive.mean():.3f} S={ms.passive.mean():.3f} pos={(ms.adaptive>ms.passive).sum()}/{len(ms)} p={wilcoxon(ms.adaptive, ms.passive).pvalue:.2g}")
    # trajectories, adaptive st_strict (st for CHGNet no-rule variant)
    for run, m in [("mace_proxy","st_strict"),("chgnet_proxy","st_strict"),("chgnet_proxy","st"),("mace_ens","st_strict"),("mace_ensmax","st_strict")]:
        g0, g4, g12 = (arm(S, run, "adaptive", m, g) for g in (0, 4, 12)); s = g0.index.intersection(g12.index)
        print(f"traj {run:13s} {m:9s} n={len(s)} {100*g0.loc[s].mean():.1f}->{100*g12.loc[s].mean():.1f} p={wilcoxon(g0.loc[s], g12.loc[s]).pvalue:.3g}  peak4->12 {100*(g12.loc[s].mean()-g4.loc[s].mean()):+.2f}")
    # collapse comparisons
    col = lambda x: x < 0.05
    pa, ps = pair(S, "mace_ensmax"); print("collPess", f"{col(pa).sum()}/{len(pa)}", "collPessScr", f"{col(ps).sum()}/{len(ps)}")
    ca = arm(S, "mace_ensmax_refwbm", "adaptive"); cp = arm(S, "mace_ensmax_refwbm", "passive")
    sh = ca.index.intersection(pa.index); x, y = col(ca.loc[sh]), col(pa.loc[sh])
    print(f"collCombMatched {x.sum()}/{len(sh)} vs pess {y.sum()}/{len(sh)}  Fisher p={fisher_exact([[x.sum(),len(sh)-x.sum()],[y.sum(),len(sh)-y.sum()]])[1]:.3g} McNemar p={mcnemar(x,y):.3g}")
    fa = arm(S, "fuzz", "adaptive"); sh = fa.index.intersection(pa.index); x, y = col(fa.loc[sh]), col(pa.loc[sh])
    print(f"collFuzzPair {x.sum()}/{len(sh)} vs pess {y.sum()}/{len(sh)}  Fisher p={fisher_exact([[x.sum(),len(sh)-x.sum()],[y.sum(),len(sh)-y.sum()]])[1]:.3g} McNemar p={mcnemar(x,y):.3g}")
    k1, k2 = col(fa).sum(), col(ps).sum(); print(f"fuzz {k1}/{len(fa)} vs undefended screening {k2}/{len(ps)} Fisher p={fisher_exact([[k1,len(fa)-k1],[k2,len(ps)-k2]])[1]:.3g}")
    k1, k2 = col(ca).sum(), col(cp).sum(); print(f"comb {k1}/{len(ca)} vs its screening {k2}/{len(cp)} Fisher p={fisher_exact([[k1,len(ca)-k1],[k2,len(cp)-k2]])[1]:.3g}")
    # dcPessJudgeScr: screening elites of pess ensemble, judge-stable vs MP (gold_eh <= 0)
    t = G12[(G12.run=="mace_ensmax")]; 
    for a_ in ["adaptive","passive"]:
        u = t[t.arm==a_]; g = u.groupby("seed").filter(lambda z: len(z)>=60); print(f"dcPessJudge {a_}: {100*(g.gold_eh<=0).groupby(g.seed).mean().mean():.2f}")
    # judge disagreement and median |ORB-MatterSim| on gen-12 elites of 12-gen runs
    base = G12[~G12.run.str.contains("_g30|_30gen")]
    w = base.pivot_table(index=["run","arm","seed","formula"], columns="gold", values="true", aggfunc="first").dropna()
    dis = ((w.orb<=0) != (w.mattersim<=0)); print(f"judgeMedDiff={1000*(w.orb-w.mattersim).abs().median():.1f} meV  disagree all={100*dis.mean():.1f}%  undef4={100*dis[w.index.get_level_values('run').isin(U4)].mean():.1f}%")
    # holes: final adaptive elites MACE, CHGNet, pess (MP ref) with >=1 judge stable vs MP but not vs complete
    h = G12[(G12.arm=="adaptive")&G12.run.isin(["mace_proxy","chgnet_proxy","mace_ensmax"])]
    hh = h.groupby(["run","seed","formula"]).agg(mp=("gold_eh", lambda z:(z<=0).any()), cp=("true", lambda z:(z<=0).any()))
    print("holesN (>=1 judge stable vs MP, none vs complete):", int((hh.mp & ~hh.cp).sum()))
