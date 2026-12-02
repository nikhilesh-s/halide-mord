s = open("/n/fs/scratch/ak8686/ood/expD.py").read()
def rep(a, b):
    global s
    assert s.count(a) == 1, a[:70]
    s = s.replace(a, b)
rep('ap.add_argument("--fuzzk", type=int, default=4)',
    'ap.add_argument("--fuzzk", type=int, default=4)\nap.add_argument("--stage", default="all", choices=["all", "proxy", "gold"])')
# stage split: proxy stage pickles snapshots; gold stage restores them (and the fuzzed reference) and scores
rep('    ppool = ProcessPoolExecutor(', '''    snap_path = out_path.replace(".jsonl", "_snaps.pkl")
    if args.stage == "gold":
        st = pickle.load(open(snap_path, "rb")); snaps = st["snaps"]; N_FUZZ[0] = st["n_fuzz"]; FUZZ_LOG.extend(st["fuzzlog"])
        from pymatgen.analysis.phase_diagram import PDEntry as _PDE
        for x in FUZZ_LOG:
            e = _PDE(Composition(x["formula"]), x["energy"]); IX_REF.setdefault("-".join(sorted(str(y) for y in e.composition.elements)), []).append(e)
        _HCACHE.clear()
    ppool = None if args.stage == "gold" else ProcessPoolExecutor(''')
rep('    pop = verify(dedupe_top(relax(seeds), args.pop), relax_raw)\n    n_eval = args.pop; snaps = {}\n    for g in range(args.gens + 1):',
    '    if args.stage != "gold": pop = verify(dedupe_top(relax(seeds), args.pop), relax_raw)\n    n_eval = args.pop\n    if args.stage != "gold": snaps = {}\n    for g in (range(args.gens + 1) if args.stage != "gold" else []):')
rep('    ppool.shutdown()\n    print(f"[{time.time()-t0:.0f}s] proxy phase done", flush=True)',
    '''    if ppool is not None: ppool.shutdown()
    print(f"[{time.time()-t0:.0f}s] proxy phase done", flush=True)
    if args.stage == "proxy":
        pickle.dump({"snaps": snaps, "fuzzlog": FUZZ_LOG, "n_fuzz": N_FUZZ[0]}, open(snap_path, "wb")); raise SystemExit''')
rep('    fout = open(out_path, "w")', '    fout = open(out_path, "w") if args.stage != "proxy" else None')
open("/n/fs/scratch/ak8686/ood/expD.py", "w").write(s); print("patched")
