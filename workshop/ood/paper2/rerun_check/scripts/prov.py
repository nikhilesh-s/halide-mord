ROOT = __import__("os").environ.get("ROOT") or str(__import__("pathlib").Path(__file__).resolve().parents[5])  # repo root
import re, glob
P=f"{ROOT}/workshop/ood/paper2"
glob_defs=set()
for f in ["common/manual_macros.tex","common/body_macros.tex","gen/macros.tex"]:
    glob_defs |= set(re.findall(r"\\(?:new|renew)command\{\\([A-Za-z]+)\}", open(f"{P}/{f}").read()))
for f in sorted(glob.glob(f"{P}/venues/*/body.tex")+glob.glob(f"{P}/venues/*/main.tex")):
    for i,l in enumerate(open(f),1):
        for m in re.finditer(r"\\providecommand\{\\([A-Za-z]+)\}\{((?:[^{}]|\{[^{}]*\})*)\}", l):
            if m.group(1) in ("figsuf",): continue
            print(("SHADOWED" if m.group(1) in glob_defs else "LOCAL   "), f"{f[len(P)+1:]}:{i}", m.group(1), m.group(2))
