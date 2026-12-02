# For Anish: what we need from you on ionic

## What Nik and Arnav finished (6 Oct)

- **Arnav: full audit of the paper** (anishesg/matsci-rl#1).
  - Every number was traced to the repo.
  - Findings: 6 claims to change (A1–A6), 20 number or wording fixes (B1–B20) and a fix outline (`OUTLINE.md`).
- **Arnav: venue shortlist.** It's in #1 (`venues/SHORTLIST.md`).
- **Nik: deadline list** (anishesg/matsci-rl#2).
- **Nik: this PR.** It contains:
  - 12 cluster jobs that rerun exactly what the audit asks for, with one-command submits, preflight checks and controls;
  - 197 local tests;
  - every re-analysis that needs no new compute, already done in `analysis/results/`. It reproduces the audit's numbers and adds the robustness, matched-seed and complete-case tables the paper needs.
  - Each part was built by one agent and checked by a second, independent reviewer. A final review checked the package against the CS guide's ionic rules.

## Urgent: the two-week scratch purge

`/n/fs/scratch` deletes files older than two weeks every night (CS guide, storage page). The September inputs in
`/n/fs/scratch/ak8686` date from 27–30 Sep, so they could start disappearing around **11–14 Oct**:

- `ood/env.tar`
- `uvpython/`
- `qeenv/`
- `cache/`
- `cf/` (checkpoints)
- `CrystalFormer/`
- the hulls and the DFT outputs

**Today, copy them somewhere that isn't purged** (project space or another non-scratch disk). If you copy them, set
`DATA_ROOT` to the copy. Keep in mind that the env was built for `/n/fs/scratch/ak8686/uvpython`, so the safest plan is
also to submit Priority 1 before 11 Oct.

## What you need to do

1. **Log in.**
   - `ssh <csid>@cycles.cs.princeton.edu`. You need your **CS account**, which is not your NetID, and Duo. Off campus,
     use the VPN.
   - Join the `ionic-users` list for maintenance notices. Jobs can be held in the week before maintenance.
2. **Check the cluster.** Run:

   ```bash
   sinfo -o "%P %l"                                   # partition "all" must allow 7-00:00:00 (E10)
   sinfo -N -o "%N %c %m %G" | grep a5000 | head      # A5000 nodes and gres name
   sacctmgr show assoc user=$USER format=account,partition
   ```

   - If you have a group account, add `-A <group> -p <group>` to the submit commands, since `./submit.sh` passes extra
     sbatch flags through. Otherwise, the scripts use `-p all`, as in September.
   - For email notices, add `--mail-type=END,FAIL --mail-user=<csid>@cs.princeton.edu`. CS only mails on-campus
     addresses.
3. **Get the code.**

   ```bash
   git clone git@github.com:anishesg/matsci-rl.git ~/matsci-rl
   cd ~/matsci-rl
   git checkout experiments-ionic
   cd workshop/experiments
   ```

4. **Run the preflights on the login node.** They are light: they only check files, with no compute. Each must end with
   `PREFLIGHT OK`. If one prints `PREFLIGHT FAILED`, send us the missing list.

   ```bash
   bash ga/preflight.sh
   bash cfrl/preflight.sh
   bash dft/preflight.sh
   ```

5. **Submit Priority 1.** This is about 32 allocated A5000 GPU-hours plus the DFT, and it is what the 18–19 Oct papers
   need.
   - E01 asks for 3 A5000s per task and E02/E03 ask for 2, the GPU layout of the original runs.
   - Every job prints the GPU(s) it got and stops at once if a card has less VRAM than it needs.
   - The arrays are throttled so we never hold more than ~10 A5000s at once.

   ```bash
   ./submit.sh E08 --array=10      # control: re-judges an original RL run, must print EVAL_CONTROL_MATCH
   J1=$(./submit.sh E01); J2=$(./submit.sh E02); J3=$(./submit.sh E03)
   ./submit.sh E04 --array=1-18,49%16 --dependency=afterok:$J1:$J2:$J3   # 49 = audit control, must print AUDIT_CONTROL_MATCH
   j6=$(./submit.sh E06)
   ./submit.sh E08 --array=0-1 --dependency=afterok:$j6
   ./submit.sh E09
   ./submit.sh E10                 # CPU only, up to 7 days
   ```

   If either control prints MISMATCH, stop and tell us: the cluster setup differs from September.

6. **Submit Priority 2 when the GPUs are free.** This is about 46 more GPU-hours.
   - E05 is a preregistered replication. `ga/PREREG.md` is committed in this PR, and E05 refuses to start if it has
     changed.

   ```bash
   J5=$(./submit.sh E05); ./submit.sh E04 --array=19-48%16 --dependency=afterok:$J5
   j7=$(./submit.sh E07); ./submit.sh E08 --array=2-9 --dependency=afterok:$j7
   ./submit.sh E11
   ./submit.sh E12
   ```

7. **Check and send back.**
   - Check each job with `sacct -j <jobid> -o JobID,State,Elapsed,MaxRSS,AllocTRES%40`.
   - Outputs land in `/n/fs/scratch/$USER/matsci-rerun/<ID>/`, which is also purged after two weeks.
   - Send that folder to us within a few days, **without** `cache/` or the RL policy checkpoints (`epoch_*.pkl`), e.g.
     `tar --exclude=cache --exclude='epoch_*.pkl' -czf rerun.tgz -C /n/fs/scratch/$USER matsci-rerun`.
   - We run `analysis/merge_new.py` on it and regenerate the tables.

## Good to know

- **Dry run:** `DRY_RUN=1 ./submit.sh E01` prints the sbatch line without submitting.
- **VRAM:** every job's VRAM need is in its header, the README table and above. A trace of actual use goes to
  `vram_trace.csv` next to its outputs.
- **Failed tasks:** `afterok` never releases if a task fails. In that case:
  1. Resubmit only the failed index, e.g. `./submit.sh E02 --array=4`.
  2. Cancel the stuck dependent job.
  3. Chain the dependent job again.
- **Per-family details** are in each folder's `README.md`: `ga/`, `cfrl/`, `dft/` and `analysis/`.
