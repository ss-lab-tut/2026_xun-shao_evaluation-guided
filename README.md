# Paper 1 — Evaluation-Guided Design of Coordination Mechanisms for Distributed Energy Resources

Lab-internal, private. One joint journal paper (Xun Shao, Ryoichi Inoue, Shinken Takekawa,
Go Hasegawa; the author list in `manuscript/main.tex`). Two master's theses are written from it,
one per student, and each needs its own contribution.

The question: can a coordination mechanism for household batteries (DERs) be designed by
evaluating candidates exactly — social welfare W and the smallest penalty p* that makes
every household follow its recommendation — rather than by learning one?

## はじめに（学生向け）

1. **研究の概要を読む**：この README と、教材の第 0 章。
2. **教材を選ぶ**（どちらも単独で読めます。Word 版と PDF 版もあります）
   - [修士A：分散エネルギー協調メカニズムの厳密評価と実現可能性解析](docs/tutorials/master_A.md)
   - [修士B：厳密評価に基づく分散エネルギー協調メカニズムの設計と学習](docs/tutorials/master_B.md)
   - Word・PDF・例題の一覧と作り方：[docs/tutorials/README.md](docs/tutorials/README.md)
3. **コードを取得して準備する**
   ```bash
   git clone https://github.com/ss-lab-tut/2026_xun-shao_evaluation-guided.git
   cd 2026_xun-shao_evaluation-guided/release
   python -m venv .venv
   .venv/bin/pip install -r ../research/paper1/requirements.txt   # release/ の依存 + sympy
   .venv/bin/python -m pytest -q                                 # 22 passed
   cd ..
   ```
4. **例題を実行する**（7 本。数値は教材の本文と一致します）
   ```bash
   release/.venv/bin/python docs/tutorials/examples/ex0_two_homes.py
   ```
5. **最新の研究結果を見る**：[research/paper1/](research/paper1/README.md)（2026 年 11 月の数学監査と Experiment A・B・C のコード、テスト 12 本、結果）

自分の実験の出力は `thesis_inoue/` または `thesis_takekawa/` に書いてください。共有の `results/` と `research/paper1/results/` は上書きしません。

## Status of the paper

- `manuscript/` is the **frozen record of the preregistered study** (IEEEtran, 6 pages, written
  for IEEE Trans. Smart Grid, never submitted). Its result is an honest null for the learned
  mediator as specified (0 of 8 test environments), with one preregistered prediction refuted on
  test. It is evidence, not a draft: do not edit it.
- The November 2026 audit found that the original U and U_c are relaxed values, not exact
  class ceilings, and added the realizability analysis and Experiments A–C. The code and results
  are in `research/paper1/`; the tutorials explain them.
- The journal revision of the manuscript is prepared on a separate branch that is not on GitHub
  (it is unsubmitted). Ask the supervisor if you need it.

## Where things are

| | |
|---|---|
| `docs/tutorials/` | **the current tutorials** (master's A and B): Markdown source, Word, PDF, the seven worked examples, figures, and the build and link-check scripts |
| `research/paper1/` | **the current research code**: independent exact evaluator, realizability LP and explicit construction, branch-and-bound upper bounds, Monte Carlo comparison, audits, tests, results, reproduction steps |
| `release/` | **the citable release of the preregistered study.** Clean, tested, self-contained, with its own `CITATION.cff`, `LICENSE` and git history (merged in unchanged). `research/paper1/` imports its evaluator |
| `manuscript/` | the frozen manuscript: `main.tex`, `main.pdf`, `figures/`, and `draft.md` (prose source of record, with the number trace) |
| `results/` | the reported result files and `logs/` — the raw run logs every number of the frozen study traces back to |
| `code_as_run/analysis/` | the code exactly as it ran when `results/` was produced. Superseded by `release/` for use |
| `protocol/` | preregistration and audit trail: the frozen specification, the execution protocol with its pre-unsealing predictions, and the dated change log |
| `provenance/` | the freeze record and its 54-file hash manifest, the citation audit, and the pre-submission fix note |
| `vendor/` | the code assets supplied at the start of the study, as received (`der_code_assets.tar.gz` and its README) |
| `thesis_inoue/`, `thesis_takekawa/` | each student's own drafts, experiments and results |

The two model checkpoints and `frozen_hand_design.json` exist in both `results/` and
`release/artifacts/` with identical bytes: the first copy is hashed in the freeze manifest, the
second belongs to the citable release.

## Reproduction

- The preregistered study: use `release/`, **not** `code_as_run/`. See `release/docs/reproduction.md`.
- The November 2026 results: see `research/paper1/README.md` (which scripts to run, CPU times,
  and what was re-run from a fresh clone).

```bash
cd release && .venv/bin/python -m pytest -q                                   # 22 tests (release/)
cd ../research/paper1 && ../../release/.venv/bin/python -m pytest -q tests    # 12 tests
```

`release/` puts its own `src/` on the path and resolves every file from `__file__`, so it runs
from anywhere. `code_as_run/analysis/` is history: one of its scripts still writes to
`/home/claude/...` and will not run here.

## Provenance

Three records, in increasing depth:

1. `provenance/PAPER1_SUBMISSION_SHA256.txt` — 54 files hashed: the manuscript, its figures, the
   evidence the number trace names, the raw logs, the code as run, and the protocol.
   `shasum -a 256 -c provenance/PAPER1_SUBMISSION_SHA256.txt` from this directory.
2. `manuscript/draft.md` §*Number trace* — every claim in the frozen text against the file it
   comes from.
3. `release/docs/provenance.md` — the release commit, both specification versions with git blob
   and SHA-256, and the four evaluator assets certified byte-identical to the versions that
   produced the reported results.

Files removed in the November 2026 clean-up (the 2026-07 Word tutorials and the loose copies of
the supplied scripts) remain in the git history; see the clean-up pull request for the list.

## Do not

- Restructure `release/` internally. It is a citation artifact with its own history; tidying it
  would break the thing it exists to be.
- Edit or move anything listed in the freeze manifest (`manuscript/`, `results/`,
  `code_as_run/analysis/`, `protocol/`).
- Treat `code_as_run/` as runnable. It is the record of what ran, not a way to run it.
- Use the test environments of the preregistered study for a new experiment. They were opened
  once; see `research/paper1/README.md`.
