# Paper 1 — Evaluation-Guided Design of Coordination Mechanisms for Distributed Energy Resources

**STATUS: SUBMISSION PENDING.** IEEE Trans. Smart Grid, 6 pages, single author (Xun Shao).
The experimental programme is complete — preregistration frozen, test set opened once, judgment
applied mechanically — and the manuscript is drafted. It is **not submitted**, and three items
inside it are deliberately unfinished; see *Before submitting*.

## What this project is

Whether a coordination mechanism for distributed energy resources can be designed by evaluating
candidates exactly rather than by learning one. The conclusion is an **honest null** for the
learned mediator as specified, with one preregistered prediction refuted on test. Both are
reported in `manuscript/main.pdf` §VI — the null is the result, not a failure to get one.

## Where things are

| | |
|---|---|
| `manuscript/` | **the current manuscript.** `main.tex`, `main.pdf` (6 pages, IEEEtran), `figures/`, and `draft.md` — the prose source of record, which carries the number trace and a self-check |
| `release/` | **the public repository.** Clean, tested, self-contained, with its own `CITATION.cff`, `LICENSE` and git history. This is what gets pushed and archived at Zenodo on acceptance. |
| `code_as_run/analysis/` | the code exactly as it ran when the reported results were produced. Superseded by `release/` for *use*, kept because `results/` came from these files |
| `results/` | the reported result files and `logs/` — the raw run logs every number traces back to |
| `protocol/` | preregistration and audit trail: the frozen specification, the execution protocol with its pre-unsealing predictions, and the dated change log |
| `provenance/` | the current-state hash manifest for this paper |
| `vendor/` | the original supplied asset tarball, its README, and `unused_assets/` — provided code this study did not use |
| `tutorial/` | supplied background documents |

## Reproduction

Use `release/`, **not** `code_as_run/`. See `release/docs/reproduction.md`.

```
cd release && python -m pytest -q          # 22 tests
```

`release/` puts its own `src/` on the path and resolves every file from `__file__`, so it runs
from anywhere. `code_as_run/analysis/` is history: one of its scripts still writes to
`/home/claude/...` and will not run here.

## Provenance

Three records, in increasing depth:

1. `provenance/PAPER1_SUBMISSION_SHA256.txt` — 54 files hashed: the manuscript, its figures, the
   evidence the number trace names, the raw logs, the code as run, and the protocol.
   `shasum -a 256 -c` it from this directory.
2. `manuscript/draft.md` §*Number trace* — every claim in the text against the file it comes
   from.
3. `release/docs/provenance.md` — the release commit, both specification versions with git blob
   and SHA-256, and the four evaluator assets certified byte-identical to the versions that
   produced the reported results.

## Before submitting

Three items are open **in the manuscript text** and need author input, not editing help:

- `main.tex:17` — author affiliation and funding
- `main.tex:80` — the §II citation set
- `main.tex:491` — the repository URL in the Reproducibility paragraph

Also outstanding, from the original working notes: `release/LICENSE` is MIT by default and needs
confirmation; `CITATION.cff` wants an ORCID and a DOI; the README badge URL is unset.

Once those are closed, freeze the state the way paper 3 was frozen — tag it, hash it, and record
what was sent.

## Do not

- Restructure `release/` internally. It is a citation artifact with its own history; tidying it
  would break the thing it exists to be.
- Treat `code_as_run/` as runnable. It is the record of what ran, not a way to run it.
- Re-run experiments to "check" a number. Every reported figure traces to a stored file, and
  `results/logs/` holds the raw output it came from.
