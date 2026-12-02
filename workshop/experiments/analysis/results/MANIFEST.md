# Manifest

Data: repo snapshot.
E05 (R9): absent; R9 not run.

python 3.13.13, numpy 2.5.3, pandas 3.0.6, scipy 1.18.1.

Wilcoxon signed-rank: zero_method='wilcox'; method passed explicitly by lib.wilcoxon_method (scipy 1.18's 'auto' rule: exact without ties or zeros, exact sign-flip enumeration with ties or zeros at n <= 13, else asymptotic). CSV columns named *method* record the one used. R9 calls wilcoxon exactly as ga/PREREG.md specifies.

