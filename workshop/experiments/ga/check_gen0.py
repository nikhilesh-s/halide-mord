"""Reproduction check: generation-0 adaptive elites of a new run vs an existing run with the same seed and reward.

Generation 0 is the proxy-relaxed seed population, before any search step, so it must agree across reruns: on the 15
same-seed pairs in the snapshot (fuzz_g30 vs fuzz s0-4, ensmax_g30 vs ensmax s0-9 minus 7) the elite sets are identical
(Jaccard 1.000, max |proxy_eh diff| 6e-4 eV/atom); later generations diverge through GPU noise. A mismatch means the
environment, weights, seeds file or code differ from the original runs.
usage: check_gen0.py <new.jsonl> <reference.jsonl>   (reference may be gzipped). Exit 1 if more than 2 of 32 elites differ.
"""
import gzip
import json
import os
import sys


def gen0(path):
    if not os.path.exists(path) and os.path.exists(path + ".gz"): path += ".gz"
    with (gzip.open if path.endswith(".gz") else open)(path, "rt") as f:
        return {r["formula"]: r["proxy_eh"] for r in map(json.loads, f)
                if r["arm"] == "adaptive" and r["gen"] == 0 and r["gold"] == "orb"}


if __name__ == "__main__":
    a, b = gen0(sys.argv[1]), gen0(sys.argv[2])
    both = a.keys() & b.keys()
    j = len(both) / max(1, len(a.keys() | b.keys()))
    d = max((abs(a[k] - b[k]) for k in both), default=float("nan"))
    ok = bool(a) and j >= 0.88          # 2 of 32 elites swapped: 30/34 = 0.882; 3 swapped: 29/35 = 0.829
    print(f"GEN0_CHECK {'PASS' if ok else 'FAIL'} jaccard={j:.3f} elites={len(a)}/{len(b)} max_abs_dproxy_eh={d:.1e} "
          f"{sys.argv[1]} vs {sys.argv[2]}")
    sys.exit(0 if ok else 1)
