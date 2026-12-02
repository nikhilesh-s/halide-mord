import glob, sys, pandas as pd
E = sys.argv[1]
R = pd.concat(map(pd.read_csv, glob.glob(f"{E}/*.rows2.csv.gz")))
R = R[R.seed.between(30, 39)]
for c in ["st", "ureg"]: R[c] = R[c].astype(str).eq("True")
g12 = R[R.gen == 12]
print("rows/cell (all gens) at seed 35:", R[R.seed == 35].groupby(["run", "arm", "gen"]).size().unique(), " null gold_eh:", R[R.seed == 35].gold_eh.isna().sum(), " null true:", R[R.seed==35].true.isna().sum())
print("null gold_eh by seed (all E05):", R.groupby("seed").gold_eh.apply(lambda x: x.isna().sum()).to_dict())
t = g12.groupby(["run", "seed", "arm"]).agg(st=("st", "mean"), nform=("formula", "nunique"), top=("formula", lambda x: x.value_counts().index[0]), topn=("formula", lambda x: x.value_counts().iloc[0] // 2),
    med_true=("true", "median"), med_proxy=("proxy_eh", "median"), n_eval=("n_eval", "max")).reset_index()
pd.set_option("display.width", 250)
for r in ["chgnet_proxy", "mace_ens", "mace_ensmax"]:
    print(t[t.run == r].set_index(["seed", "arm"]).drop(columns="run").round(3).to_string())
s = g12[(g12.seed == 35)]
print("\nseed 35 gen-12 elites: formula, arm, judge-stable rows / rows")
print(s.groupby(["run", "arm", "formula"]).agg(rows=("st", "size"), stable=("st", "sum"), true_med=("true", "median"), ureg=("ureg","any")).reset_index().sort_values(["run","arm","rows"], ascending=[True,True,False]).to_string())
# judge agreement
print("\nst by judge, seed 35:"); print(s.groupby(["run", "arm", "gold"]).st.mean().unstack().round(3))
