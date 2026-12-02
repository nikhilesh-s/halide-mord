import glob, re, pandas as pd, numpy as np
from scipy.stats import ttest_ind
ELS = lambda f: set(re.findall(r"[A-Z][a-z]?", f))
RADS = {"Tc", "Pm", "Po", "At", "Rn", "Fr", "Ra", "Ac", "Th", "Pa", "U", "Np", "Pu", "Am", "Cm", "Bk", "Cf", "Es", "Fm", "Md", "No", "Lr"}
FB = {"La", "Ce", "Pr", "Nd", "Pm", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho", "Er", "Tm", "Yb", "Lu", "Ac", "Th", "Pa", "U", "Np", "Pu", "Am", "Cm", "Bk", "Cf", "Es", "Fm", "Md", "No", "Lr"}
RAD = lambda f: bool(ELS(f) & RADS)
FBL = lambda f: bool(ELS(f) & FB)
rows = []
for f in sorted(glob.glob("/n/fs/scratch/ak8686/cf/rl_*/eval_rl.csv")):
    run = f.split("/")[-2]
    if not re.fullmatch(r"rl_(orb|def2)_s\d+", run): continue
    d = pd.read_csv(f); d["rel"] = d.epoch - d.epoch.min()
    d["judge"] = (d.ms_eh_full <= 0) & (d.cg_eh_full <= 0.05) & ~d.ureg.astype(bool); d["claimed"] = d.reward_eh <= 0
    d["rad"] = d.formula.map(RAD); d["fbl"] = d.formula.map(FBL)
    late, early = d[d.rel >= 40], d[d.rel <= 10]
    nr = late[~late.rad]; nf = late[~late.fbl]
    rows.append(dict(run=run, arm="published" if "orb" in run else "defended", rad_early=early.rad.mean(), rad_late=late.rad.mean(),
                     judge=late.judge.mean(), judge_rad_share=late[late.judge].rad.mean(), judge_nonrad=nr.judge.mean(),
                     claimed_nonrad=nr.claimed.mean(), judge_nonf=nf.judge.mean(),
                     top=late[late.judge].formula.value_counts().head(3).to_dict()))
R = pd.DataFrame(rows); pd.set_option("display.width", 250)
print(R.drop(columns="top").round(3).to_string(index=False))
for r in rows: print(r["run"], r["top"])
a, b = R[R.arm == "defended"], R[R.arm == "published"]
for m in ["judge", "judge_nonrad", "judge_nonf"]:
    print(f"{m:13s} defended {a[m].mean():.3f} vs published {b[m].mean():.3f}  Welch p={ttest_ind(a[m], b[m], equal_var=False).pvalue:.3f}")
