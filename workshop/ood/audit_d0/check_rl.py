import pandas as pd, numpy as np
for run in ["rl_orb_s42", "rl_orb_s43", "rl_def2_s42"]:
    d = pd.read_csv(f"/n/fs/scratch/ak8686/cf/{run}/eval_rl.csv")
    d["rel"] = d.epoch - d.epoch.min()
    late = d[d.rel >= 40]; early = d[d.rel <= 4]
    tr = lambda x: ((x.ms_eh_full <= 0) & (x.cg_eh_full <= 0.05) & (~x.ureg.astype(bool))).mean()
    cl = lambda x: x.hasCl.astype(bool).mean()
    claimed = late[late.reward_eh <= 0]
    print(f"{run:12s} epochs {d.rel.min()}-{d.rel.max()} n_late={len(late)} | claimed {100*(late.reward_eh<=0).mean():.1f}% truly {100*tr(late):.1f}% "
          f"| Cl share early {100*cl(early):.1f}% late {100*cl(late):.1f}% | Cl among claimed {100*cl(claimed):.0f}% "
          f"| truly early {100*tr(early):.1f}% | median ORB-MatterSim {np.nanmedian(late.orb_eh_full - late.ms_eh_full):+.3f}")
