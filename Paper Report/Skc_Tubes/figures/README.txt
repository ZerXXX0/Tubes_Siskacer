Figures used by the report (all column width, 3.5 in):

  cm_taskA.pdf        Task A confusion matrices, DT and AE (Opt-F1)   -> sections/04-results.tex
  per_category.pdf    detection rate per attack category, DT vs AE    -> sections/04-results.tex
  top10_features.pdf  top-10 features, DT (Gini) and AE (permutation) -> sections/04-results.tex

They are drawn by make_figures.py from the numbers printed in
G10_Autoencoder_Full.ipynb (seed 42). If the notebook is re-run and its
numbers change, update the values in make_figures.py and run:

  python make_figures.py

A missing file shows a red placeholder box instead of breaking the build.
