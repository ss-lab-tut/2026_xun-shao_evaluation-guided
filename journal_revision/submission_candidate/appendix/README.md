# 証明と数値検証の対応表

T-EMPR は補足資料を受け付けない。そのため、原稿に必要な証明は、すべて本文と付録 A・B（`main.tex`）に入れた。長い版の証明と数値の検証は、次のファイルにある。

| 原稿 | 本文の証明 | 長い版 | 数値の検証 |
|---|---|---|---|
| Proposition 1（評価の縮約） | §IV-A、付録 A | `docs/proposition23_proofs.md` §1 | `results/p0_1.json`（release との一致、結合連鎖 N = 4, 6） |
| Lemma 1（充電の単調性） | §IV-B | 同 §2 | 3000 点で違反 0 件（P0-1） |
| Corollary 1 | §IV-B | 同 §2（系 M1） | Experiment B：緩和の格子最大点が実現できない |
| Proposition 2（実現可能性） | §IV-C | 同 §4・§5 | `p0_1.json`（N = 2 の反例）、`exp_b_constructions_verified.json`、`sc_bnb_incumbent_audit.json` |
| Remark 1（Border 型の条件。必要性のみ） | §IV-C | 同 §5 | `p0_1.json`、`p0_1b_border_balance.json`（851 点で不一致 0 件） |
| 境界での p* | §IV-D | 同 §3 | `p0_2_boundary.json`、`p0_2b_p0_5.json` |
| 上界の計算 | §IV-E、付録 B | `src/jr_bounds.py` の docstring | `exp_b_merged.json`（bnb_R、bnb_F） |
| Full-information reference | §IV-F | `reports/p0_math_final_report.md` P0-4 | `p0_4_first_best.json` |

監査の結果（保証の範囲、主張しないこと）は `reports/final_mathematical_check.md` にある。
