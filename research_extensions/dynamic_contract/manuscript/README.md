# Dynamic dispatch manuscript

Compile the journal-style manuscript with IEEEtran, amsmath and graphicx. The review PDF uses an author placeholder. The PDF and source are accompanied by a cover-letter draft. No journal submission has been made.

## Reproduce

Use Python 3.12 with the supplied requirements. From this directory, with the adjacent study.py, public_update.py, capped_dispatch.py and cap_refinement.py:

    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
    python -m pip install -r requirements.txt
    python experiment.py
    python matched.py
    python checks.py
    python analysis.py
    pdflatex main.tex
    pdflatex main.tex

The first script generates 324 regional rows, the second 48 same-information control rows. The figure and paired contrasts can be regenerated using the supplied CSVs alone. A region is the unit of the paired intervals. For the additional matched contrasts, subtract the hold or reroute regional value from update5 for the same seed at hi=0.85 and compute the two-sided paired Student interval with 23 degrees of freedom.

## Interpretation

A owns fixed-policy incentive feasibility and the all-state household audits. B owns the public update and choice of recipient under the cap. The baseline repair comparison uses identical link information, margin, price cap and regional draws. All-set obedience is an empirical finding for the committed five-yen design. The independent PR 10 review covered an earlier implementation. The new spot checks use value iteration on shared physical kernels and test scalar versus vector margins. They do not constitute an independent reconstruction of those kernels.

## Author decisions before external submission

Confirm target venue and corresponding author, full author order, contributions, affiliations, funding and competing interests. Review the assisted-generation disclosure and the overlap with Paper 1, including any parallel submissions. Confirm the supplement distribution arrangement for this private repository and author approval of the final proofs, numbers and cover letter. The institutional and authorship declarations require the authors' own information. For a longer journal article, the unresolved comparison is the gap to globally optimal joint dispatch and payments on ACK-informative districts. The exact result in this manuscript is for a fixed dispatch policy only.
