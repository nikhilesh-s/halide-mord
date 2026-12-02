UA="Mozilla/5.0"
g() { curl -sL -A "$UA" --retry 3 -o "$2" "$1" && echo "ok $2 $(stat -c%s $2)"; }
g https://ndownloader.figshare.com/files/64706751 data/wbm-summary.csv.gz
g https://ndownloader.figshare.com/files/48241624 data/ppd-mp.pkl.gz
g https://ndownloader.figshare.com/files/40387775 data/mp-elemental-refs.json.gz
cd /n/fs/scratch/ak8686/mbd
for f in models/*/*.yml; do
  n=$(basename $f .yml)
  u=$(python3 -c "import re,sys; t=open(\"$f\").read(); m=re.search(r\"discovery:.*?pred_file:.*?url:\s*(\S+)\", t, re.S); print(m.group(1).replace(\"figshare.com/files\",\"ndownloader.figshare.com/files\") if m else \"\")")
  [ -n "$u" ] && (cd /n/fs/scratch/ak8686/ood && g $u preds/$n.csv.gz) &
done; wait
cd /n/fs/scratch/ak8686/ood; g https://ndownloader.figshare.com/files/53161835 data/wbm-init-structs.jsonl.gz
