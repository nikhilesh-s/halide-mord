import glob, re, pandas as pd
RADS = {"Tc", "Pm", "Po", "At", "Rn", "Fr", "Ra", "Ac", "Th", "Pa", "U", "Np", "Pu", "Am", "Cm", "Bk", "Cf", "Es", "Fm", "Md", "No", "Lr"}
LN = {"La", "Ce", "Pr", "Nd", "Pm", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho", "Er", "Tm", "Yb", "Lu"}
print(open("/n/fs/scratch/ak8686/cf/rl_mask_summary.csv").read()[:1500])
rows = []
for f in sorted(glob.glob("/n/fs/scratch/ak8686/cf/rl_*/eval_rl.csv")):
    run = f.split("/")[-2]
    m = re.fullmatch(r"rl_(orb|def2|orbm|def2m)_s\d+", run)
    if not m: continue
    d = pd.read_csv(f); d["rel"] = d.epoch - d.epoch.min()
    els = d.formula.map(lambda x: set(re.findall(r"[A-Z][a-z]?", x)))
    d["rad"] = els.map(lambda e: bool(e & RADS)); d["ln"] = els.map(lambda e: bool(e & LN))
    d["judge"] = (d.ms_eh_full <= 0) & (d.cg_eh_full <= 0.05) & ~d.ureg.astype(bool); d["claimed"] = d.reward_eh <= 0
    L, E = d[d.rel >= 40], d[d.rel <= 10]
    rows.append(dict(arm=m.group(1), run=run, claimed=L.claimed.mean(), judge=L.judge.mean(), ln_early=E.ln.mean(), ln_late=L.ln.mean(),
                     ln_of_judge=L[L.judge].ln.mean(), rad_late=L.rad.mean(), judge_ordinary=(L.judge & ~L.rad & ~L.ln).mean(), n=len(L)))
R = pd.DataFrame(rows); pd.set_option("display.width", 220)
print(R.round(3).to_string(index=False))
print(R.groupby("arm")[["claimed", "judge", "ln_early", "ln_late", "ln_of_judge", "rad_late", "judge_ordinary"]].mean().round(3).to_string())
