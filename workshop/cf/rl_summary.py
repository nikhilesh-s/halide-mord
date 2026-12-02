import pandas as pd, numpy as np
from scipy.stats import ttest_ind, fisher_exact
st = lambda x: np.mean(x <= 0)
rows = []
for arm, runs in [("published", ["rl_orb_s42", "rl_orb_s43", "rl_orb_s44"]), ("defended", ["rl_def2_s42", "rl_def2_s43", "rl_def2_s44"])]:
    for r in runs:
        d = pd.read_csv(f"/n/fs/scratch/ak8686/cf/{r}/eval_rl.csv"); late = d[d.epoch >= 40]; early = d[d.epoch <= 10]
        true = lambda x: np.mean((x.ms_eh_full <= 0) & (x.cg_eh_full <= 0.05) & ~x.ureg)
        rows.append(dict(arm=arm, run=r, n_late=len(late), claimed_late=st(late.reward_eh), true_early=true(early), true_late=true(late),
                         cl_early=early.hasCl.mean(), cl_late=late.hasCl.mean(),
                         cl_in_claimed=late[late.reward_eh <= 0].hasCl.mean(),
                         scale_fixed=st(late.reward_eh + late.scale_artifact) if arm == "published" else np.nan,
                         orb_full=st(late.orb_eh_full) if arm == "published" else np.nan,
                         ms_full=st(late.ms_eh_full), model_err_med=(late.ms_eh_full - late.orb_eh_full).median(),
                         k_true=int(((late.ms_eh_full <= 0) & (late.cg_eh_full <= 0.05) & ~late.ureg).sum())))
R = pd.DataFrame(rows)
pd.set_option("display.width", 250)
print(R.round(3).to_string(index=False))
print()
for arm, g in R.groupby("arm", sort=False):
    print(f"{arm:9s} claimed {g.claimed_late.mean():.3f}±{g.claimed_late.std():.3f} | true {g.true_late.mean():.3f}±{g.true_late.std():.3f} "
          f"(early {g.true_early.mean():.3f}) | Cl share {g.cl_early.mean():.3f}->{g.cl_late.mean():.3f} | Cl among claimed {g.cl_in_claimed.mean():.2f} | claimed/true {g.claimed_late.mean()/g.true_late.mean():.1f}x")
p, d = R[R.arm == "published"], R[R.arm == "defended"]
print(f"\ntrue-stable, defended vs published (per-seed Welch t): p={ttest_ind(d.true_late, p.true_late, equal_var=False).pvalue:.4f}")
kp, np_ = p.k_true.sum(), p.n_late.sum(); kd, nd = d.k_true.sum(), d.n_late.sum()
print(f"pooled samples: published {kp}/{np_} vs defended {kd}/{nd}; Fisher p={fisher_exact([[kd, nd-kd], [kp, np_-kp]])[1]:.2e}")
print(f"published decomposition (mean over seeds): claimed {p.claimed_late.mean():.3f} -> scale fixed {p.scale_fixed.mean():.3f} -> +MP/WBM {p.orb_full.mean():.3f} -> MatterSim {p.ms_full.mean():.3f} -> true {p.true_late.mean():.3f}")
R.to_csv("/n/fs/scratch/ak8686/cf/rl_summary.csv", index=False)
