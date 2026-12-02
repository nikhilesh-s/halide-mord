"""Write GA batch param files (one 'python args' line per array task) into ood/ga2/."""
G = "/n/fs/scratch/ak8686/ood/ga2"
B = "expB.py --proxy {p} --objective {o} --seed {s}"
D = "expD.py --proxy mace --objective ensmax --verifier fuzz --seed {s}"
L30 = "--gens 30 --checkpoints 0,2,4,8,12,16,20,25,30"
four, eight, gold30 = [], [], []
# ---- 4 GPUs: 12-gen expB runs (~5k relaxations) ----
four += [B.format(p="mace", o="ensmax", s=s) + " --nproc 12" for s in range(11, 21)]                         # fixed-MP ensemble -> 20 seeds
four += [B.format(p="chgnet", o="proxy", s=s) + " --nproc 12" for s in range(10, 20)]                        # CHGNet -> 20 seeds
four += [B.format(p="mace", o="ens", s=s) + " --nproc 12" for s in [3, 4, 5, 6, 8, 9, 10]]                   # mean ensemble -> 10 seeds
for pop in [48, 192]:                                                                                          # search-config robustness
    four += [B.format(p="mace", o="ensmax", s=s) + f" --pop {pop} --tag _pop{pop} --nproc 12" for s in range(5)]
    four += [B.format(p="mace", o="ensmax", s=s) + f" --ref mpwbm --pop {pop} --tag _refwbm_pop{pop} --nproc 12" for s in range(5)]
# ---- 8 GPUs (whole rtx_2080 node): bigger budgets; ordered by importance ----
eight += [B.format(p="mace", o="ensmax", s=s) + " --children 517 --tag _cm --nproc 24" for s in range(10)]   # compute-matched to fuzz (~6.3k evals/arm)
eight += [D.format(s=s) + " --fuzzmode random --tag _rand --nproc 24" for s in range(10)]                      # random-competitor ablation (paired seeds)
eight += [D.format(s=s) + " --nproc 24" for s in range(10, 30)]                                                 # fuzz -> 30 seeds
eight += [B.format(p="mace", o="ensmax", s=s) + f" {L30} --tag _g30 --nproc 24" for s in range(5)]          # 30 generations
eight += [B.format(p="mace", o="ensmax", s=s) + f" {L30} --ref mpwbm --tag _refwbm_g30 --nproc 24" for s in range(5)]
eight += [B.format(p="mace", o="proxy", s=s) + f" {L30} --tag _g30 --nproc 24" for s in range(5)]
eight += [D.format(s=s) + f" {L30} --tag _g30 --stage proxy --nproc 24" for s in range(5)]                  # proxy stage; gold stage below
eight += [D.format(s=s) + f" --fuzzB {b} --tag _B{b} --nproc 24" for b in [8, 48] for s in range(10)]        # fuzz budget sweep
eight += [D.format(s=s) + f" --pop {pop} --tag _pop{pop} --nproc 24" for pop in [48, 192] for s in range(5)]
gold30 += [D.format(s=s) + f" {L30} --tag _g30 --stage gold --nproc 8" for s in range(5)]
for name, L in [("four", four), ("eight", eight), ("gold30", gold30)]:
    open(f"{G}/{name}.txt", "w").write("\n".join(L) + "\n"); print(name, len(L))
