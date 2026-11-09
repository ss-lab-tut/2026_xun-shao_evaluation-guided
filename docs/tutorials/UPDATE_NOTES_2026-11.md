# 教材の更新記録と数値の出典

**2026年11月7日版**

## 1. 更新の記録

| 日付 | 内容 |
|---|---|
| 2026-11-05 | 修士A・B の教材を Markdown で書き直し、Word と PDF を Markdown から生成するようにした。例題 7 本と図 2 枚を加えた。2026 年 7 月版の Word 教材は削除した。 |
| 2026-11-07 | Paper 1 の投稿候補原稿（Phase 3〜3.7）に合わせて改訂した。修士A に執行制約の構造・定理 1・証明の読み方・数値検証の方法を、修士B に群間の余裕・拘束範囲 B・均衡配分と最適配分・Method 3・構成と検証・合成の環境での評価を加え、Deep Sets を研究の経緯に移した。例題 7（ex7_method3.py）と図 1 枚を加えた。 |

以前の版は Git の履歴から取り出せます（2026-11-05 版はコミット f677c36 の `docs/tutorials/`）。2026 年 7 月版には、今は成り立たない説明（2 本の論文の計画、 $U$ ・ $U_c$ を厳密な上限とする説明など）が含まれるので、研究の参照には使わないでください。

## 2. 教材で正した主な点

| 以前の説明 | 現在の説明 | 根拠 |
|---|---|---|
| 論文を 2 本に分ける | 共著論文 1 本（Paper 1）、修士論文 2 本 | 研究の方針 |
| $U$ ・ $U_c$ は「クラスの厳密な上限」 | 緩和問題の最大で、実現できないことがある | Proposition 2、Experiment B |
| 遵守価値の比較 0.6460 → 0.5732 | 0.6460 → 0.5517（どちらも実現可能な方式） | 0.5732 は実現できない点の値 |
| first-best は上界 | 完全情報の参照方策（上界ではない） | 数学の監査 |
| 上界は「厳密」 | 数値的に計算した上界（証明つきではない） | 数学の監査 |
| 誘惑を等しくする配分が最適 | 均衡配分と最適配分は一般に違う。 $\mathcal B$ が空でなければ損失は $\Gamma$ 以下、空なら大きく外れることがある | 定理 1・2、Proposition 8、Corollary 1 |
| 実行可能な配分が区間であることは数値の確認だけ | 条件 1 のもとで証明（Lemma 4） | 補遺 |
| 手設計方式に戻せば安全 | 手設計方式も同じ検証を通す候補の一つ（Method 3 第 3 版） | `p37_method3_v3.json` |
| Deep Sets による学習が研究の中心 | 研究の経緯と比較の対象。現在の設計方式は Method 3 | 投稿候補原稿 |

## 3. 教材の数値の出典

### 例題で再現できるもの

| 教材の数値 | 出典 | 例題 |
|---|---|---|
| 2 軒の例：W = 0.700 / 1.133 / 1.012、p* = 1.875 / 0.953 / 0.694 | `release/src/evaluator.py` で計算 | ex0 |
| 全員 HOLD：p* = 2.1047 | `release/src/regression.py` の基準値 | ex1 |
| N = 14, k = 9, Δ = 0.05 の UNI・属性のみ・y のみ | `release/src/design_class.py` で計算 | ex2 |
| N = 2 の反例：t* = 0.25 | 例題内の LP（scipy） | ex3 |
| FIX・IND・UNI・ROT（N = 8, k = 5） | `research/paper1/inputs/results_step3a_four_arm.json`（旧 `results/` の写し） | ex4 |
| Deep Sets：diagnosis 8.2999 / 1.3772、generic 7.6664 / 1.2228 | `release/artifacts/model_*_seed10.pt` | ex5 |
| test の判定、 $U_c$ の改善 +3.13〜+3.46% | `research/paper1/inputs/results_step5.json`、`step5_out.txt`（旧 `results/` の写し） | ex6 |
| B 第 9.4・10.3 節の配分と厚生、 $\sigma$ | `research_extensions/paper1_strengthening/src/`（`locus.py`、`design35.py`、`design_v3.py`）で計算 | ex7 |

### 保存済みの結果から取ったもの

| 教材の内容 | ファイル |
|---|---|
| 実現可能性 LP、系統丸め、独立な評価器、上界 | `research/paper1/src/jr_core.py`、`jr_bounds.py` |
| Experiment A・B・C | `research/paper1/results/exp_a.json`、`exp_b_merged.json`、`exp_c.json` |
| 境界での $p^{\ast}$ の跳び、遵守価値 0.6460・0.5517 | `research/paper1/results/p0_2_boundary.json`、`p0_2b_p0_5.json` |
| 緩和問題の格子最大点の実現可能性（凍結原稿の $U$ の点 16/16、Experiment B の格子 14/16） | `research/paper1/inputs/p1_realizability.json`、`research/paper1/results/audit_relaxed_grid_realizability.json` |
| 定理 1 の数値確認、 $\Gamma$ （82/82）、 $t_b$ と $t^{\ast}$ の差 | `research_extensions/paper1_strengthening/experiments/results/p35_locus_theory.json` |
| 主な比較の表（57 環境）、検証の結果 | 同 `p35_numerics.json`、`p3_compare_*.json`（原稿の Table III と同じ生成） |
| 乱数の探索（ $\mathcal B$ 空 44%、capture 最小 0.095） | 同 `p35_random_scan.json` |
| 確認集合 E（H1〜H6、E17） | 同 `p36_E_evaluation.json`、`p36_hypotheses.json` |
| Method 3 第 3 版の確認（128 環境で同一、72 環境、ストレステスト） | 同 `p37_method3_v3.json` |
| 実データの記録 | `research_extensions/paper1_strengthening/reports/phase4_*.md` |

原稿の本文の数値は、`research_extensions/paper1_strengthening/journal_candidate/tools/make_numbers.py` が上のファイルから生成し、各値の出典を `journal_candidate/numbers.json` に記録しています。教材の数値は、それと同じ値を使っています。
