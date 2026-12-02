import csv
for r in csv.DictReader(open("/n/fs/scratch/ak8686/dft/dft_verdicts.csv")):
    if r.get("dft_dE"):
        print("%-26s %-12s dE=%8s dE_anion=%8s gold=%7s conv=%-5s %s" % (r["cat"], r["formula"], r["dft_dE"][:7], (r.get("dE_anion") or "")[:7], r["gold_eh"][:6], r.get("converged", ""), r.get("products", "")[:55]))
