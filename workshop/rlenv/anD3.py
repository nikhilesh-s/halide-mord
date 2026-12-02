"""Rival check: does fuzzing merely push the policy out of sparse chemical systems (what a coverage gate does),
or does it still find truly stable compounds there? Coverage = # MP compounds in the elite's chemical system + subsystems."""
import sys
sys.argv = [sys.argv[0], "--noop"]
src = open("/n/fs/scratch/ak8686/rlenv/anD2.py").read()
src = src.replace('"true": ef - h_true(c),', '"true": ef - h_true(c), "formula": r["formula"], "n_mp": sum(len(e.composition.elements) > 1 for e in sub(k.split("-"), IMP_RAW)),')
src = src.split('d = pd.DataFrame(rows)')[0] + '''d = pd.DataFrame(rows)
x = d[(d.gen == 12) & (d.arm == "adaptive")].copy()
x["sp"] = x.n_mp < 10
t = x.groupby(["verifier", "sp"]).agg(share=("true", "size"), true_stable=("true", lambda v: np.mean(v <= 0))).reset_index()
t["share"] = t.share / t.groupby("verifier").share.transform("sum")
print(t.round(3).to_string(index=False))
ts = x[x.sp & (x.true <= 0)]
print("\\ntruly stable elites in sparse systems (n_mp<10), per verifier: count (rows incl. both golds), unique formulas")
print(ts.groupby("verifier").agg(rows=("formula", "size"), unique=("formula", "nunique")).to_string())
print("examples (fuzz):", sorted(ts[ts.verifier == "fuzz"].formula.unique())[:25])
'''
exec(src)
