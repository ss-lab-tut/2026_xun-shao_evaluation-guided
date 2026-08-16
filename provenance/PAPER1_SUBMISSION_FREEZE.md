# Paper 1 — current state manifest

**Evaluation-Guided Design of Coordination Mechanisms for Distributed Energy Resources**
IEEE Trans. Smart Grid, 6 pages, single author.

## ⚠ STATUS: SUBMISSION PENDING — this is not a frozen submission

Three items in `manuscript/main.tex` are explicitly unfinished and were left alone by this
organisation pass, because completing them is authorship, not tidying:

| line | open item |
|---|---|
| 17 | `\thanks{Author affiliation and funding to be completed.}` |
| 80 | `[Citations to be completed.]` — the §II citation set |
| 491 | `[repository URL to be completed]` — the Reproducibility paragraph |

`manuscript/draft.md` marks the same two author-input items as **[XUN]**. Until they are
resolved this manifest records *the current state*, not a submitted one. Paper 3's
`submitted-2026-08-12` tag has no counterpart here, and should not be invented.

## What is hashed

54 files, 2,073,063 bytes. Verify with:

```
cd paper1_evaluation_guided
shasum -a 256 -c provenance/PAPER1_SUBMISSION_SHA256.txt
```

The set was chosen from paper 1's **own** provenance, not by analogy with paper 3: the
`## Number trace` table in `manuscript/draft.md` names every result file a claim rests on, and
those are the evidence entries below.

## Where paper 1's deeper provenance already lives

This manifest is a top-level index. The detailed record was already written and is better:

- `release/docs/provenance.md` — the release commit `9b537a5`, the two specification versions
  with git blob and SHA-256, and the four evaluator assets certified byte-identical to the
  versions that produced the reported results (`synthesis.py`, `structured.py`, `four_arm.py`,
  `c2_experiment.py`).
- `release/docs/reproduction.md` — how to re-run.
- `protocol/` — the frozen specification, the execution protocol with pre-unsealing
  predictions, and the dated change log.
- `manuscript/draft.md` — the number trace and a self-check on scope and verb discipline.

`release/` is at commit `79915ffd82f1` and is a self-contained citation artifact with its own
`CITATION.cff` and `LICENSE`. **Its internal structure was not touched by this pass** and must
not be: reorganising it would break the thing it exists to be.


## The manuscript (3)

| path | bytes | sha256 | mtime |
|---|---|---|---|
| `manuscript/draft.md` | 28,352 | `bedb5ae5dde21244…` | 2026-07-27 00:05 |
| `manuscript/main.pdf` | 635,037 | `d100bc23d6658886…` | 2026-08-13 02:36 |
| `manuscript/main.tex` | 36,312 | `7f0073504b187bcc…` | 2026-08-13 02:36 |

## Figures (4)

| path | bytes | sha256 | mtime |
|---|---|---|---|
| `manuscript/figures/fig1_test_frontier.png` | 279,416 | `4a070945fbb96182…` | 2026-07-26 23:28 |
| `manuscript/figures/fig2_ladder.png` | 111,927 | `50f4001c183b3191…` | 2026-07-26 23:28 |
| `manuscript/figures/figS1_prediction_vs_outcome.png` | 54,833 | `b571e64bf6cf76db…` | 2026-07-26 23:28 |
| `manuscript/figures/fig_step4b_frontier.png` | 325,991 | `6a7dc0d3c5e8ce51…` | 2026-07-26 22:10 |

## Canonical evidence — the files the number trace names (10)

| path | bytes | sha256 | mtime |
|---|---|---|---|
| `results/frozen_hand_design.json` | 1,129 | `5087856b86cef15c…` | 2026-07-26 18:46 |
| `results/model_diagnosis_seed10.pt` | 142,261 | `701280787f893264…` | 2026-07-26 21:51 |
| `results/model_generic_seed10.pt` | 142,165 | `92185089cb61f199…` | 2026-07-26 21:51 |
| `results/results_step3a_four_arm.json` | 9,377 | `e5ed97b429a0cc68…` | 2026-07-26 18:38 |
| `results/results_step4a.json` | 4,896 | `f126c2d107de4feb…` | 2026-07-26 19:01 |
| `results/results_step4a2.json` | 12,621 | `9ae5e39817e9092b…` | 2026-07-26 19:04 |
| `results/results_step4b.json` | 5,301 | `2b67bef785578f93…` | 2026-07-26 21:51 |
| `results/results_step4b_robust.json` | 12,186 | `471323a258c01adf…` | 2026-07-26 22:04 |
| `results/results_step5.json` | 10,240 | `003fd61b38618dbb…` | 2026-07-26 22:48 |
| `results/results_step7_scaling.json` | 3,753 | `35715b0fcb67f042…` | 2026-07-27 00:02 |

## Raw run logs (9)

| path | bytes | sha256 | mtime |
|---|---|---|---|
| `results/logs/step3a_out.txt` | 3,302 | `5d07eabc7c9d9bf2…` | 2026-07-26 18:38 |
| `results/logs/step3bc_out.txt` | 3,171 | `f9bfc02ee780d733…` | 2026-07-26 18:46 |
| `results/logs/step4a2_out.txt` | 4,635 | `e610cf054338871e…` | 2026-07-26 19:04 |
| `results/logs/step4a_out.txt` | 3,772 | `00d5f51c5ab217d9…` | 2026-07-26 19:01 |
| `results/logs/step4a_supp_out.txt` | 7,028 | `cdd0c52efd9e68c3…` | 2026-07-26 19:03 |
| `results/logs/step4b_out.txt` | 6,818 | `7d6b786b71ba5a12…` | 2026-07-26 21:51 |
| `results/logs/step4b_robust_out.txt` | 2,516 | `d1d78a22b7f9adc7…` | 2026-07-26 22:04 |
| `results/logs/step5_out.txt` | 7,204 | `77c423ee3b300a26…` | 2026-07-26 22:48 |
| `results/logs/step7_out.txt` | 4,058 | `b1ce9cc84a47c438…` | 2026-07-27 00:02 |

## The code exactly as run (23)

| path | bytes | sha256 | mtime |
|---|---|---|---|
| `code_as_run/analysis/c2_experiment.py` | 5,764 | `9d569915b2470562…` | 2026-07-26 18:22 |
| `code_as_run/analysis/env_split.py` | 4,091 | `5b4c4c1d430af162…` | 2026-07-26 22:23 |
| `code_as_run/analysis/firstbest.py` | 11,324 | `a3cd09de8caf14d4…` | 2026-07-26 22:23 |
| `code_as_run/analysis/four_arm.py` | 6,649 | `fac8fe2583711a1b…` | 2026-07-26 18:22 |
| `code_as_run/analysis/hetero.py` | 13,299 | `cb6c035a3c414fb5…` | 2026-07-26 22:23 |
| `code_as_run/analysis/make_paper_figs.py` | 6,700 | `53b2a763b7c0f178…` | 2026-07-26 23:28 |
| `code_as_run/analysis/seal.py` | 3,853 | `7f9db36e8347f0ad…` | 2026-07-26 22:18 |
| `code_as_run/analysis/step2_regression.py` | 5,055 | `5ebffe4ebe4620ca…` | 2026-07-26 18:25 |
| `code_as_run/analysis/step3a_four_arm_sweep.py` | 2,882 | `8a3a725e49350055…` | 2026-07-26 18:36 |
| `code_as_run/analysis/step3bc_validation.py` | 9,458 | `e86b1cb9acd154fe…` | 2026-07-26 18:46 |
| `code_as_run/analysis/step4a2_frontier.py` | 8,069 | `6c2f8e99d7efc5f6…` | 2026-07-26 19:03 |
| `code_as_run/analysis/step4a_diagnosis.py` | 14,916 | `aec30b59914a18c0…` | 2026-07-26 22:23 |
| `code_as_run/analysis/step4a_supp_lowprice.py` | 3,897 | `5c92d39bda70dd1e…` | 2026-07-26 19:01 |
| `code_as_run/analysis/step4b_binding.py` | 5,567 | `2109539926331ade…` | 2026-07-26 21:40 |
| `code_as_run/analysis/step4b_deepsets.py` | 13,122 | `ac341b7bc97997db…` | 2026-07-26 22:23 |
| `code_as_run/analysis/step4b_figure.py` | 3,219 | `1ae4d6304c89510a…` | 2026-07-26 22:10 |
| `code_as_run/analysis/step4b_robust.py` | 4,436 | `0e16a3d881813031…` | 2026-07-26 21:52 |
| `code_as_run/analysis/step4b_run.py` | 9,231 | `052b1561878f3317…` | 2026-07-26 21:51 |
| `code_as_run/analysis/step5_run.py` | 12,823 | `41aef964f71a9407…` | 2026-07-26 22:43 |
| `code_as_run/analysis/step7_scaling.py` | 5,615 | `19444e1d0159cf16…` | 2026-07-26 23:59 |
| `code_as_run/analysis/structured.py` | 4,292 | `72b3a9a0dff051c1…` | 2026-07-26 18:22 |
| `code_as_run/analysis/synthesis.py` | 11,348 | `45b73eb4b6b54bae…` | 2026-07-26 18:22 |
| `code_as_run/analysis/verify_seal.py` | 4,842 | `52ba19a9e8b41dcf…` | 2026-07-26 22:24 |

## Preregistration and audit trail (5)

| path | bytes | sha256 | mtime |
|---|---|---|---|
| `protocol/CHANGELOG_spec.md` | 12,977 | `e05d5c5d773586fd…` | 2026-07-27 08:01 |
| `protocol/CLAUDE_CODE_INSTRUCTIONS.md` | 12,692 | `4dc60f533a2eabb2…` | 2026-07-26 06:40 |
| `protocol/experiment_spec.md` | 9,513 | `d7dbc4ed8995853a…` | 2026-07-26 06:40 |
| `protocol/step5_protocol.md` | 5,988 | `ef9ee5d7a024c864…` | 2026-07-26 22:37 |
| `protocol/step5_reconciliation.md` | 3,140 | `4af55e5eb7d3c759…` | 2026-07-27 08:01 |

## Deliberately not hashed

- `release/` — it carries its own provenance and its own git history; hashing it from outside
  would create a second, weaker authority.
- `vendor/` — supplied assets, including `unused_assets/`, which is provided code this study
  did not use. Eight of those files contain `/home/claude/...` absolute paths and do not run
  here; they are kept as received.
- `tutorial/` — supplied background documents.
- `build/` — LaTeX intermediates. Generated, and moved out of `manuscript/` by this pass so that
  the manuscript directory holds only sources and the compiled PDF.
