import re, glob
defined = set()
for f in ["gen/macros.tex", "common/manual_macros.tex"]:
    defined |= set(re.findall(r"\\(?:newcommand|providecommand|renewcommand)\{\\([A-Za-z]+)\}", open(f).read()))
used = set()
for f in glob.glob("common/*.tex") + glob.glob("common/*/*.tex") + glob.glob("venues/*/body.tex"):
    if f.endswith(("macros.tex", "defs.tex")): continue
    used |= set(re.findall(r"\\([A-Za-z]+)", open(f).read()))
# candidate project macros: camelCase-ish names starting with a lowercase prefix we use
pref = ("st","p","ph","n","coll","u","d","ci","x","eq","nfuzz","dc","sh","loc","ln","pop","long","dose","cf","dft","holes","lnp","pCm","pFuzz","pSel","pColl")
std = set("""begin end section subsection paragraph label ref eqref cite citep citet emph textit textbf input includegraphics caption centering
toprule midrule bottomrule setlength tabcolsep tablefont tabsep item footnote url href mathrm frac sum le ge in mathcal left right quad qquad
underbrace varepsilon theta kappa delta star text max min log leq geq ensuremath appendix fi else ifvaes ifvfsml ifvgml ifvajcai ifshowdeffig
linewidth figlocwidth Ehull EhullR EhullT GGAU eV mathbb rightarrow cdot times pm approx sim mu lambda alpha beta infty hat dots ldots
noindent textsc textrm textsf sqrt hline multicolumn cmidrule vspace hspace small footnotesize scriptsize enumerate itemize TabFloat FigFloat
nolinkurl texttt mbox S AA alpha sigma epsilon one mathbf operatorname cap cup setminus not neq bigl bigr Big big prime pi""".split())
missing = sorted(u for u in used - defined - std - {"providecommand", "newcommand", "renewcommand"} if u.startswith(pref) and not u.startswith(("pmod",)))
open("common/fallback_macros.tex", "w").write("% auto-generated: placeholders for numbers not yet available\n" +
    "".join(f"\\providecommand{{\\{m}}}{{\\textbf{{??}}}}\n" for m in missing))
print("fallbacks:", missing)
