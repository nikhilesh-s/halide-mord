ROOT = __import__("os").environ.get("ROOT") or str(__import__("pathlib").Path(__file__).resolve().parents[5])  # repo root
# Build OOD_DIR trees for assets2.py local mode: base (unchanged figstate) and merged (+E01/E02/E03 rows; E05 excluded, as merge_new.py).
import gzip, pickle, glob, os, sys
import pandas as pd
P2 = f"{ROOT}/workshop/ood/paper2"; OUT, DST = sys.argv[1], sys.argv[2]
d = pickle.load(gzip.open(f"{P2}/gen/figstate.pkl.gz"))
cols = d["R"].columns
for tag, extra in [("base", []), ("merged", ["E04/E01", "E04/E02", "E04/E03"])]:
    root = f"{DST}/{tag}"; os.makedirs(f"{root}/paper2/gen", exist_ok=True)
    R = d["R"]
    if extra:
        new = pd.concat([pd.read_csv(f) for e in extra for f in sorted(glob.glob(f"{OUT}/{e}/*.rows2.csv.gz"))])
        key = ["run", "seed"]
        dup = new[key].drop_duplicates().merge(R[key].drop_duplicates(), on=key)
        print(tag, "new runs:", new.groupby("run").seed.unique().to_dict(), "overlap with figstate:", len(dup))
        R = pd.concat([R, new], ignore_index=True)
    pickle.dump(dict(R=R), gzip.open(f"{root}/paper2/gen/figstate.pkl.gz", "wb"))
    d["L"].to_csv(f"{root}/locality.csv", index=False)
    if d["LM"] is not None: d["LM"].to_csv(f"{root}/locality_multi.csv", index=False)
