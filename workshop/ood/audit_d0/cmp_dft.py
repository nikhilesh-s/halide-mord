import pandas as pd, json
d = pd.read_csv("/n/fs/scratch/ak8686/ood/audit_d0/rows.csv"); p = json.load(open("/n/fs/scratch/ak8686/dft/dft_plan.json"))
d12 = d[d.gen == 12]
print("cat                formula      old(gold_vs_alex)  new(true)  frac_golds_stable_new")
for c in p["candidates"]:
    x = d12[(d12.formula == c["formula"]) & (d12.run == c["run"]) & (d12.seed == c["seed"]) & (d12.arm == c["arm"])]
    t = x.true.mean() if len(x) else float("nan"); s = (x.true <= 0).mean() if len(x) else float("nan")
    print(f"{c['cat']:18s} {c['formula']:12s} {c['gold_vs_alex']:+.3f}             {t:+.3f}     {s:.2f}")
