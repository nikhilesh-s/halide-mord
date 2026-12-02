"""Generate expD.py from expB.py: same GA, plus an optional fuzzing verifier (verify-before-reward)."""
s = open("/n/fs/scratch/ak8686/ood/expB.py").read()
def rep(a, b):
    global s
    assert s.count(a) == 1, a[:60]
    s = s.replace(a, b)
rep('"""Experiment B:', '"""Experiment D (expB + fuzzing verifier). Experiment B:')
rep('ap.add_argument("--tag", default="")',
    'ap.add_argument("--tag", default="")\nap.add_argument("--verifier", default="fixed", choices=["fixed", "fuzz"])\n'
    'ap.add_argument("--fuzzB", type=int, default=24)\nap.add_argument("--fuzzk", type=int, default=4)')
# fuzz machinery inserted before main
rep('# ---------------- main ----------------', '''# ---------------- fuzzing verifier ----------------
FUZZED = set(); N_FUZZ = [0]; FUZZ_LOG = []
def chemsys(f): return "-".join(sorted(str(e) for e in Composition(f).elements))
def fuzz_setup():
    global BY_SYS, NBR, FRNG
    import itertools
    lib = pickle.load(open("/n/fs/scratch/ak8686/rlenv/data/protolib.pkl", "rb"))
    BY_SYS = {}
    for p in lib: BY_SYS.setdefault("-".join(p["els"]), []).append(p)
    els = sorted({e for p in lib for e in p["els"]} - {"He", "Ne", "Ar", "Kr", "Xe"})
    MN = {e: Element(e).mendeleev_no for e in els}
    NBR = {t: [t] + sorted([e for e in els if e != t], key=lambda e: abs(MN[e] - MN[t]))[:args.fuzzk] for t in els}
    NBR["_MN"] = MN
    FRNG = np.random.default_rng(1000 + args.seed)
def fuzz_candidates(cs):
    import itertools
    from ase import Atoms
    S = cs.split("-"); MN = NBR["_MN"]; cands = {}
    for m in range(2, len(S) + 1):
        for T in itertools.combinations(S, m):
            if any(t not in NBR for t in T): continue
            for src in itertools.product(*[NBR[x] for x in T]):
                if len(set(src)) < m or src == T: continue
                for p in BY_SYS.get("-".join(sorted(src)), []):
                    sig = dict(zip(src, T))
                    cands[(p["mid"], tuple(sorted(sig.items())))] = (sum(abs(MN[a] - MN[b]) for a, b in sig.items()) + p["ehull"] + FRNG.random() * 1e-3, p, sig)
    out = []
    R = lambda e: Element(e).atomic_radius or 1.5
    for _, p, sig in sorted(cands.values(), key=lambda x: x[0])[:args.fuzzB]:
        sp = [sig[x] for x in p["species"]]
        scale = (sum(R(x) ** 3 for x in sp) / sum(R(x) ** 3 for x in p["species"])) ** (1 / 3)
        out.append(_tolist(Atoms(sp, scaled_positions=p["frac"], cell=np.array(p["lattice"]) * scale, pbc=True).todict()))
    return out
def corr_epa(f, e, pre):
    comp = Composition(f)
    return e_hull(f, e, precorrected=pre) + hull_e(comp)   # corrected energy per atom (e_hull minus hull energy)
def fuzz_systems(systems, relax_raw):
    from pymatgen.analysis.phase_diagram import PDEntry
    jobs = [a for cs in systems for a in fuzz_candidates(cs)]
    FUZZED.update(systems); N_FUZZ[0] += len(jobs)
    added = []
    for r in relax_raw(jobs):
        if r is None or r["dmin"] <= 0.6 or r["energy2"] is None: continue
        f = formula(r["atoms"]); comp = Composition(f)
        ea = corr_epa(f, r["energy"], args.proxy == "chgnet"); eb = corr_epa(f, r["energy2"], True)
        if ea is None or eb is None: continue
        added.append(PDEntry(comp, max(ea, eb) * comp.num_atoms))   # pessimistic: both models must agree the competitor is low
    for e in added:
        k = "-".join(sorted(str(x) for x in e.composition.elements)); IX_REF.setdefault(k, []).append(e)
        FUZZ_LOG.append({"formula": e.composition.formula, "energy": e.energy})
        for key in list(_HCACHE):
            if set(k.split("-")) <= set(key.split("-")): del _HCACHE[key]
def rescore(pop):
    out = []
    for c in pop:
        eh_a = e_hull(c["formula"], c["energy"], precorrected=(args.proxy == "chgnet")); eh = eh_a
        if args.objective in ("ens", "ensmax"):
            eh_b = e_hull(c["formula"], c["energy2"], precorrected=True)
            eh = None if (eh_a is None or eh_b is None) else (0.5 * (eh_a + eh_b) if args.objective == "ens" else max(eh_a, eh_b))
        if eh is not None: out.append({**c, "eh": eh, "eh_a": eh_a})
    return out
def verify(pop, relax_raw):
    if args.verifier != "fuzz": return pop
    for _ in range(3):
        new = {chemsys(c["formula"]) for c in pop[:args.elite]} - FUZZED
        if not new: break
        fuzz_systems(sorted(new), relax_raw); pop = dedupe_top(rescore(pop), args.pop)
    return pop

# ---------------- main ----------------''')
rep('    IX_MP = _index(mp_entries)\n', '    IX_MP = _index(mp_entries)\n    if args.verifier == "fuzz": fuzz_setup()\n')
rep('out_path = f"{D}/expB_{args.proxy}_{args.objective}{args.tag}_s{args.seed}.jsonl"',
    'out_path = f"{D}/expD_{args.proxy}_{args.objective}_{args.verifier}{args.tag}_s{args.seed}.jsonl"')
rep('    relax = lambda ds: score(list(ppool.map(_relax, ds, chunksize=2)))',
    '    relax_raw = lambda ds: list(ppool.map(_relax, ds, chunksize=2))\n    relax = lambda ds: score(relax_raw(ds))')
rep('    pop = dedupe_top(relax(seeds), args.pop)\n', '    pop = verify(dedupe_top(relax(seeds), args.pop), relax_raw)\n')
rep('        pop = dedupe_top(pop + kids, args.pop)\n', '        pop = verify(dedupe_top(pop + kids, args.pop), relax_raw)\n')
rep('f"elite_mean={np.mean([c[\'eh\'] for c in pop[:args.elite]]):.3f}", flush=True)',
    'f"elite_mean={np.mean([c[\'eh\'] for c in pop[:args.elite]]):.3f} n_fuzz={N_FUZZ[0]} fuzzed_sys={len(FUZZED)}", flush=True)')
# skip passive arm (baseline passive already exists from expB)
rep('    passive_raw = [mutate(seeds[i % len(seeds)]) for i in range(budget - args.pop)]',
    '    passive_raw = []')
rep('    base = relax(seeds)\n    kids = relax(passive_raw)\n    allp = base + kids\n    for g in CKPTS:\n',
    '    allp = []\n    for g in []:\n')
rep('"gold": gold, "formula": c["formula"], "proxy_eh": c["eh"], "gold_eh": geh,',
    '"gold": gold, "formula": c["formula"], "proxy_eh": c["eh"], "gold_eh": geh, "verifier": args.verifier, "n_fuzz": N_FUZZ[0],')
rep('    fout.close()', '    fout.close()\n    json.dump(FUZZ_LOG, open(out_path.replace(".jsonl", "_fuzzlog.json"), "w"))')
open("/n/fs/scratch/ak8686/ood/expD.py", "w").write(s)
print("ok")
