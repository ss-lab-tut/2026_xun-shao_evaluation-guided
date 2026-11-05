# Paper 1 — Evaluation-Guided Design of Coordination Mechanisms for Distributed Energy Resources

**STATUS: SUBMISSION PENDING.** IEEE Trans. Smart Grid, 6 pages, single author (Xun Shao).
The experimental programme is complete — preregistration frozen, test set opened once, judgment
applied mechanically — and the manuscript is drafted. It is **not submitted**, and three items
inside it are deliberately unfinished; see *Before submitting*.

## Tutorials (for the master's students)

Two self-contained tutorials in Japanese, updated in November 2026 (Paper 1 Journal
Strengthening edition):

- [修士A：分散エネルギー協調メカニズムの厳密評価と実現可能性解析](docs/tutorials/master_A.md)
- [修士B：厳密評価に基づく分散エネルギー協調メカニズムの設計と学習](docs/tutorials/master_B.md)

Word and PDF versions, the worked examples and how to rebuild them are listed in
[docs/tutorials/README.md](docs/tutorials/README.md).

## Research code (Paper 1, November 2026)

The code, tests and results of the November 2026 mathematical audit and additional experiments
(P0, Experiments A, B, C) are in [research/paper1/](research/paper1/README.md): an independent
exact evaluator, the realizability LP and explicit construction, branch-and-bound upper bounds,
the Monte Carlo comparison, and the audits. It reuses `release/` without modifying it.

```
cd release && .venv/bin/python -m pytest -q                         # 22 tests (release/)
cd ../research/paper1 && ../../release/.venv/bin/python -m pytest -q tests   # 12 tests
```

The submission-candidate manuscript and the research reports are not in this branch.

## This repository

Lab-internal, private. One journal paper, written by Xun Shao, Ryoichi Inoue, Shinken Takekawa
and Go Hasegawa (the author list in `manuscript/main.tex`; the "single author" line above
predates it). Two master's theses are written from it, one per student, and each needs its own
contribution.

| | |
|---|---|
| everything outside `thesis_*/` | **shared.** The paper, the evaluator, the stored evidence. Do not overwrite canonical results — a new experiment writes to a new path |
| `thesis_inoue/` | Inoue's thesis: drafts, own experiments, own results |
| `thesis_takekawa/` | Takekawa's thesis: drafts, own experiments, own results |

Keeping each student's own work under their own directory is what lets a thesis committee see,
from the tree alone, which results are whose.

The local directory `paper1_evaluation_guided/` this was built from is the frozen record as of
2026-08; work continues here.

## What this project is

Whether a coordination mechanism for distributed energy resources can be designed by evaluating
candidates exactly rather than by learning one. The conclusion is an **honest null** for the
learned mediator as specified, with one preregistered prediction refuted on test. Both are
reported in `manuscript/main.pdf` §VI — the null is the result, not a failure to get one.

## Where things are

| | |
|---|---|
| `manuscript/` | **the current manuscript.** `main.tex`, `main.pdf` (6 pages, IEEEtran), `figures/`, and `draft.md` — the prose source of record, which carries the number trace and a self-check |
| `release/` | **the public repository.** Clean, tested, self-contained, with its own `CITATION.cff`, `LICENSE` and git history (merged into this repository unchanged). This is what gets published and archived at Zenodo on acceptance. |
| `code_as_run/analysis/` | the code exactly as it ran when the reported results were produced. Superseded by `release/` for *use*, kept because `results/` came from these files |
| `results/` | the reported result files and `logs/` — the raw run logs every number traces back to |
| `protocol/` | preregistration and audit trail: the frozen specification, the execution protocol with its pre-unsealing predictions, and the dated change log |
| `provenance/` | the current-state hash manifest for this paper |
| `vendor/` | the original supplied asset tarball, its README, and `unused_assets/` — provided code this study did not use |
| `tutorial/archive/` | the 2026-07 Word tutorials (A, B and overview), kept for reference only and superseded by `docs/tutorials/` |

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
