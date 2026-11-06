# 2026年11月の教材更新：変更点と参照一覧

**2026年11月・Paper 1 Journal Strengthening反映版**

## 1. 更新内容の要約

- 修士A・B の教材を、旧版への継ぎ足しではなく、最初から書き直しました。
- 本文の基準を Markdown（[master_A.md](master_A.md)、[master_B.md](master_B.md)）にしました。Word 版と確認用 PDF は [build_docs.py](build_docs.py) で Markdown から生成します。日本語の本文は、両者で一字一句同じであることを確かめてあります。
- 各章を「具体例 → なぜ問題か → 考え方 → 数式 → 結果 → 分かったこと」の順に並べ、章末に「この章で分かったこと」を置きました。
- 例題 7 本（[examples/](examples/)）と図 2 枚（[figures/](figures/)）を加えました。どれも `main` ブランチの `release/` と保存済みのモデル・結果だけで動きます。
- リンクの検査（[check_links.py](check_links.py)）と、GitHub の描画 API による数式の検査を行いました（数式はすべて数式として描画され、意図しない強調はありません）。
- 旧版の Word 教材（修士A 編・修士B 編・共通編）は、いったん `tutorial/archive/` に移した後、リポジトリの整理（2026 年 11 月）で削除しました（§5）。

## 2. 旧教材から変えた重要事項

| 旧版の記述 | 新版 | 理由 |
|---|---|---|
| 論文を 2 本（論文①：修士A、論文②：修士B）に分ける | 共著論文 1 本（Paper 1）、修士論文 2 本 | 研究の現状 |
| $U$ ・ $U_c$ は「クラスの厳密な上限」「認証付き上限」 | 緩和問題の最大。実現できないことがある。改善は実現可能な機構の達成値と数値上界の区間で語る | 実現可能性（Proposition 2）と Experiment B |
| 「命題 2（4 次元縮約）」 | 原稿の Proposition 1。前提 A1〜A5 を明記 | 投稿候補原稿の番号 |
| なし | 実現可能性（Proposition 2、N = 2 の反例、LP、系統丸め）、補題 M（Lemma 1）、系 1 | 2026-11 の監査で追加 |
| 遵守価値の例 0.6460 → 0.5732 | 0.6460 → 0.5517（どちらも実現可能な方式） | 0.5732 は実現できない点の値 |
| first-best は上界 | 完全情報の参照方策（上界ではない） | 平均報酬で最適な値ではない |
| 上界は「厳密」 | 数値的に計算した上界（外向き丸めなし、証明つきではない） | 数学の最終監査 |
| Border 型の条件 | 必要条件だけを主張。十分性は未証明 | 同上 |
| 厳密評価の必要性は主張だけ | Experiment A の結果（素朴な MC と比べた条件と範囲）で説明。MC 全般は否定しない | Experiment A |
| 修士B の課題：異質環境の設計（H1） | すでに共著論文で実施済み。結果（属性は効かず、y が効く）を教材の中心に | 研究の現状 |
| test の 0/8 | 「方式が存在しない」ではなく「厚生だけの学習が選ばなかった」。 $k/N \approx 0.70$ の 4 環境で実現可能な $U_c$ を確認 | 事後の LP 監査 |
| D70 の記述なし | 事後の開発環境（未見の test ではない）と明記。事前の予想（HB2）は 0/8 で外れた | Experiment B |
| Paper 2（M_NB）の言及なし／課題化の恐れ | 現時点で成功しておらず、M_NB の開発は終了。修士の課題には含めない | 研究の現状 |

## 3. 研究結果とコードへの参照一覧

### `main` ブランチにあり、例題で再現できるもの

| 教材の数値 | 出典 | 例題 |
|---|---|---|
| 2 軒の例：W = 0.700 / 1.133 / 1.012、p* = 1.875 / 0.953 / 0.694 | `release/src/evaluator.py` で計算 | ex0 |
| 2 軒の例の分解：今期の得 1.475、将来の損 0.522 | 同上（価値 $V$ は `_der_eval` の `Vf`） | （本文で手計算） |
| 全員 HOLD：p* = 2.1047 | `release/src/regression.py` の基準値 | ex1 |
| N = 14, k = 9, Δ = 0.05 の UNI・属性のみ・y のみ | `release/src/design_class.py` で計算 | ex2 |
| N = 2 の反例：t* = 0.25 | 例題内の LP（scipy） | ex3 |
| FIX・IND・UNI・ROT（N = 8, k = 5） | `results/results_step3a_four_arm.json` | ex4 |
| Deep Sets：diagnosis 8.2999 / 1.3772、generic 7.6664 / 1.2228 | `release/artifacts/model_*_seed10.pt` | ex5 |
| test の判定、 $U_c$ の改善 +3.13〜+3.46% | `results/results_step5.json`、`results/logs/step5_out.txt` | ex6 |
| 手設計（β* = 1.0、0.55）、+0.009%、99.9986%、−8%、6/8、99.49%、94.86% など | 凍結原稿 `manuscript/main.tex` §V・§VI と `results/` | — |

### `research/paper1/`（2026 年 11 月の研究コードと結果）

| 教材の内容 | ファイル（[`research/paper1/`](../../research/paper1/) の下） |
|---|---|
| 実現可能性 LP、系統丸め、Border 型の不等式、独立な評価器 | `src/jr_core.py` |
| 上界（分枝限定法） | `src/jr_bounds.py` |
| Experiment A の数値 | `results/exp_a.json`（`experiments/exp_a_mc.py`） |
| Experiment B・C の数値 | `results/exp_b_merged.json`、`results/exp_c.json`（`experiments/exp_b_frontier.py`、`exp_c_ablation.py`） |
| 境界での $p^{\ast}$ の跳び（0.67〜0.98）、保存点 88 点 | `results/p0_2_boundary.json`、`results/p0_2b_p0_5.json` |
| 遵守価値 0.6460・0.5517 | `results/p0_2b_p0_5.json` |
| y のみの線で、v < 0.304 が実現できないこと（教材の図） | `src/jr_core.py` の LP で確認（2026-11-05） |
| validation・test の $U$ の点が実現できない（8/8・8/8） | `inputs/p1_realizability.json`（`experiments/audit_relaxed_grid_realizability.py` で再検証） |
| Experiment B の格子の最大点（14/16 が実現できない） | `results/audit_relaxed_grid_realizability.json` |

### 投稿候補原稿のブランチにあるもの（未 push）

ブランチ `journal-strengthening-2026-11` の `journal_revision/` の下にあります。利用する場合は、指導教員にアクセス方法を確認してください。

| 教材の内容 | ファイル |
|---|---|
| Proposition 1・2、Lemma 1、Corollary 1、Remark 1 | `submission_candidate/main.tex` §IV、`docs/proposition23_proofs.md` |
| 数学の監査（上界の保証の範囲、境界の扱い） | `reports/final_mathematical_check.md` |
| Experiment A・B・C の報告 | `reports/exp_a_report.md`、`reports/exp_b_c_report.md` |
| 数値の出典の一覧 | `reports/manuscript_number_trace.md` |

## 4. 「16/16」と「14/16」について

緩和問題の格子最大点が実現できない環境の数は、対象によって違います。教材では両方を区別して書きました（修士A 9.2 節）。

| 対象 | 環境 | 実現できない点 |
|---|---|---|
| 凍結原稿の $U$ の点 | validation 8、test 8 | 16/16 |
| Experiment B の格子の最大点 | validation 8、D70 8 | 14/16（ $N = 30$ の 2 点は格子が粗く、たまたま実現可能） |

既存の監査報告書の「16/16」は前者についての記述で、正しいものです（2026-11-05 に LP で再検証）。最初の教材作成時に、これを後者と取り違えて「誤り」と報告しましたが、その報告のほうが誤りでした。LP による検証は [`research/paper1/experiments/audit_relaxed_grid_realizability.py`](../../research/paper1/experiments/audit_relaxed_grid_realizability.py) と、その結果 `research/paper1/results/audit_relaxed_grid_realizability.json` です。範囲を明記した記録は、投稿候補原稿のブランチの `journal_revision/reports/note_2026-11-05_relaxed_maximizer_counts.md` にあります。元の報告書と投稿候補原稿は変更していません。

## 5. 旧版の扱い

修士A 編・修士B 編・共通編の旧 Word 教材は、リポジトリの整理（2026 年 11 月）で削除しました。Git の履歴（コミット 81d94b0 の `tutorial/archive/`）から取り出せます。共通編にも、 $U$ ・ $U_c$ を厳密な上限とする説明や 0.6460 → 0.5732 の比較など、新しい教材と食い違う説明があるため、研究の参照には使わないでください。必要な基礎は修士A・B の教材に含めてあります。
