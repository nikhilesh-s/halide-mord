#!/bin/bash
# build.sh [venue...]: compile venue PDFs; report pages, warnings
# Uses tectonic when installed (laptop); otherwise the cluster TinyTeX.
cd "$(dirname "$0")/venues"
export PATH=/n/fs/scratch/ak8686/tex/.TinyTeX/bin/x86_64-linux:$PATH
for v in ${@:-fsml aes graphml ajcai lifelong}; do
  (cd $v
   if command -v tectonic >/dev/null; then
     tectonic -X compile main.tex --keep-logs --keep-intermediates > build.log 2>&1
   else
     eng=pdflatex; [ $v = aes ] && eng=xelatex
     $eng -interaction=nonstopmode main >/dev/null 2>&1; bibtex main >/dev/null 2>&1
     $eng -interaction=nonstopmode main >/dev/null 2>&1; $eng -interaction=nonstopmode main > build.log 2>&1
   fi
   pages=$(grep -o "Output written on main.\(pdf\|xdv\) ([0-9]* page" main.log | grep -o "[0-9]* page")
   body="BODYEND=$(grep -o "bodyendpage{[0-9]*" main.aux | grep -o "[0-9]*$")"
   echo "== $v: $pages $body; errors: $(grep -c "^!" main.log); undefined refs/cites: $(grep -c "undefined" main.log); overfull: $(grep -c "Overfull" main.log); pending: $(grep -c "PENDING-MARK" main.log)"
   grep -A2 "^!" main.log | head -12; grep "undefined" main.log | sort -u | head -8; grep "Warning--\|^Error" main.blg 2>/dev/null | head -5)
done
