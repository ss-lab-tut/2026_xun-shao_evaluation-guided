# 2026年11月の教材更新：変更点と参照一覧

**2026年11月・Paper 1 Journal Strengthening反映版**

## 1. 更新内容の要約

- 修士A・B の教材を、旧版への継ぎ足しではなく、最初から書き直しました。
- 本文の基準を Markdown（[master_A.md](master_A.md)、[master_B.md](master_B.md)）にしました。Word 版と確認用 PDF は [build_docs.py](build_docs.py) で Markdown から生成します。日本語の本文は、両者で一字一句同じであることを確かめてあります。
- 各章を「具体例 → なぜ問題か → 考え方 → 数式 → 結果 → 分かったこと」の順に並べ、章末に「この章で分かったこと」を置きました。
- 例題 7 本（[examples/](examples/)）と図 2 枚（[figures/](figures/)）を加えました。どれも `main` ブランチの `release/` と保存済みのモデル・結果だけで動きます。
- リンクの検査（[check_links.py](check_links.py)）と、GitHub の描画 API による数式の検査を行いました（数式はすべて数式として描画され、意図しない強調はありません）。
- 旧版の Word 教材は [`tutorial/archive/`](../../tutorial/archive/) に移しました。

## 2. 旧教材から変えた重要事項

| 旧版の記述 | 新版 | 理由 |
|---|---|---|
| 論文を 2 本（論文①：修士A、論文②：修士B）に分ける | 共著論文 1 本（Paper 1）、修士論文 2 本 | 研究の現状 |
| $U$・$U_c$ は「クラスの厳密な上限」「認証付き上限」 | 緩和問題の最大。実現できないことがある。改善は実現可能な機構の達成値と数値上界の区間で語る | 実現可能性（Proposition 2）と Experiment B |
| 「命題 2（4 次元縮約）」 | 原稿の Proposition 1。前提 A1〜A5 を明記 | 投稿候補原稿の番号 |
| なし | 実現可能性（Proposition 2、N = 2 の反例、LP、系統丸め）、補題 M（Lemma 1）、系 1 | 2026-11 の監査で追加 |
| 遵守価値の例 0.6460 → 0.5732 | 0.6460 → 0.5517（どちらも実現可能な方式） | 0.5732 は実現できない点の値 |
| first-best は上界 | 完全情報の参照方策（上界ではない） | 平均報酬で最適な値ではない |
| 上界は「厳密」 | 数値的に計算した上界（外向き丸めなし、証明つきではない） | 数学の最終監査 |
| Border 型の条件 | 必要条件だけを主張。十分性は未証明 | 同上 |
| 厳密評価の必要性は主張だけ | Experiment A の結果（素朴な MC と比べた条件と範囲）で説明。MC 全般は否定しない | Experiment A |
| 修士B の課題：異質環境の設計（H1） | すでに共著論文で実施済み。結果（属性は効かず、y が効く）を教材の中心に | 研究の現状 |
| test の 0/8 | 「方式が存在しない」ではなく「厚生だけの学習が選ばなかった」。$k/N \approx 0.70$ の 4 環境で実現可能な $U_c$ を確認 | 事後の LP 監査 |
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
| test の判定、$U_c$ の改善 +3.13〜+3.46% | `results/results_step5.json`、`results/logs/step5_out.txt` | ex6 |
| 手設計（β* = 1.0、0.55）、+0.009%、99.9986%、−8%、6/8、99.49%、94.86% など | 凍結原稿 `manuscript/main.tex` §V・§VI と `results/` | — |

### 投稿候補原稿のブランチにあるもの（未 push）

ブランチ `journal-strengthening-2026-11`、コミット 900d756、`journal_revision/` の下：

| 教材の内容 | ファイル |
|---|---|
| Proposition 1・2、Lemma 1、Corollary 1、Remark 1 | `submission_candidate/main.tex` §IV、`docs/proposition23_proofs.md` |
| 数学の監査（上界の保証の範囲、境界の扱い） | `reports/final_mathematical_check.md` |
| Experiment A の数値 | `reports/exp_a_report.md`、`results/exp_a.json` |
| Experiment B・C の数値 | `reports/exp_b_c_report.md`、`results/exp_b_merged.json`、`results/exp_c.json` |
| 数値の出典の一覧 | `reports/manuscript_number_trace.md` |
| 境界での $p^{\ast}$ の跳び（0.67〜0.98）、保存点 88 点 | `results/p0_2_boundary.json`、`results/p0_2b_p0_5.json` |
| 遵守価値 0.6460・0.5517 | `results/p0_2b_p0_5.json` |
| y のみの線で、v < 0.304 が実現できないこと（教材の図） | `src/jr_core.py` の LP で確認（2026-11-05） |
| validation・test の $U$ の点が実現できない（8/8・8/8） | `paper2_self_enforcing_ce/audit/phase05/out/p1_realizability.json` |
| Experiment B の格子の $U$ の点（14/16 が実現できない） | `results/exp_b_merged.json` を `src/jr_core.py` の LP で確認（2026-11-05） |

## 4. 教材作成中に見つかった、既存の報告書との差

- `journal_revision/reports/residual_risks_and_open_problems.md` O5 は「数値では 16/16 環境で（緩和の最適点が）実現できなかった」としていますが、Experiment B の格子の最大点を LP で調べると 14/16 でした。$N = 30$ の 2 環境では格子が粗く、格子上の最大点がたまたま実現可能な範囲に入っていました（真の緩和上界はそれより大きい）。教材では 14/16 と書きました。投稿候補原稿の本文にはこの数を書いていないので、原稿の修正は要りません。
