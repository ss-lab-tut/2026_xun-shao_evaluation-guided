# Journal candidate manuscript (Paper 1)

Draft prepared 2026-11-06 on branch `paper1-scientific-strengthening-2026-11`. It does not replace the frozen
manuscripts in `manuscript/` or `journal_revision/submission_candidate/`.

## Build

```sh
# 1. numbers, tables and figures from saved results (no experiment is run)
PY=release/.venv/bin/python          # numpy, scipy, mpmath, matplotlib
cd research_extensions/paper1_strengthening/journal_candidate/tools
$PY make_numbers.py                  # -> ../numbers.tex, ../tab_main.tex, ../tab_E.tex, ../numbers.json
$PY make_figures.py                  # -> ../figures/fig_gamma.pdf, fig_E.pdf (+ copies of two report figures)
# 2. LaTeX (TeX Live, IEEEtran)
cd .. && latexmk -pdf main.tex
```

## Files

| File | Content |
|---|---|
| `main.tex`, `main.pdf` | Manuscript |
| `references.bib` | Bibliography. Entries were checked against publisher, Crossref or arXiv records; unverified fields carry a `% UNVERIFIED` comment |
| `numbers.tex` | LaTeX macros `\n...` generated from the result files |
| `numbers.json` | The same values, with the source of each |
| `tab_main.tex`, `tab_E.tex` | Generated table bodies |
| `figures/` | Figures (two generated here, two copied from `reports/figures`) |
| `tools/` | Generators |

The mapping from every table and figure to its result file is in
`reports/paper1_final_experimental_audit.md` §3.
