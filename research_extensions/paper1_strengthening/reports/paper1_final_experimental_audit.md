# Paper 1：実験の最終監査と再現性

> コミット ee9d027 の原稿についての記録です。2026-11-07 の改訂後の評価は、リポジトリ最上位の `reports/final_submission_readiness.md` にあります。

作成 2026-11-06。対象：`journal_candidate/main.tex`。

## 1. 環境の集合と、その役割と履歴

| 集合 | 数 | 決めた時点 | 使い方 | 原稿での扱い |
|---|---|---|---|---|
| 開発（val・d70・e2・e3kN） | 80 | Phase 1〜3 | 方式と条件を開発した | プールの一部（開発用と明記） |
| C | 8 | 開封の前に予測・基準を固定し、一度だけ開封（Phase 2 の後） | 開封後は事後の分析に使った | プールの一部。「一度開封し、その後は事後に使った」と明記 |
| D | 8 | 方式の開発の前に環境を固定し、仮説は開発の後・評価の前に固定 | 一度だけ評価（H1〜H7 が 8/8） | プールの一部 |
| **プール**（上の合計） | 96 | — | $d_L > 0$ の 57 を主結果、$d_L = 0$ の 36 と $d_L < 0$ の 3 を境界・ストレステストとした | 表 III、§VII-E |
| E | 26 | Phase 3.6 で、seed・層・予測・6 仮説・数値の基準をコミット（`c3b6da6`）してから、一度だけ評価 | 独立な確認 | 表 IV・図 4、H4 の失敗（E17）を記載 |
| 乱数 | 1,500（実行可能 1,492） | Phase 3.5 | 緩和問題だけでの反例の探索 | 「探索」と明記した。確認には数えていない |
| Phase 4 の実データ | — | Phase 4 | モデルの外の再生 | §VIII の限界としてだけ書いた。数値は「モデルの条件と違う結果」と明記 |

## 2. チェックリスト

| 項目 | 状態 |
|---|---|
| 原稿の数値は保存済みの結果から再現できる | `journal_candidate/tools/make_numbers.py` が `numbers.tex`・`tab_main.tex`・`tab_E.tex` を、結果ファイルだけから作る（実験は実行しない）。各値の出典は `numbers.json` の `sources` にある。本文中の直接の数値は §4 に一覧を示す |
| 比較の公平さ | すべての方式を、同じ厳密な評価器、同じ $\bar p_{\text{tol}}$、同じ LP の判定で評価した。属性だけ・$y$ だけの方式は格子探索で最良のものを取った（弱い比較対象にしていない）。属性 + $y$ の方式はクラスの最適（`solve_F`）とした |
| 処理系の違い | 表 III の UNI・属性だけ・$y$ だけ・Deep Sets は Phase 3 の処理系 v1（余白 $10^{-9}$）の結果で、Method 1〜3・`solve_F` は v2（余白 $10^{-6}$・二つの評価器）の結果である。余白の違いによる厚生の差は $7\times10^{-7}$ 以下（`analysis_p35.json` の `margin_cost_rel`）。原稿の §VII-A で、Methods 1〜3 と `solve_F` が検証つきの処理系であることを書いた |
| 環境の数と条件 | 表 II（環境の集合）と表 III の $n$ を、生成スクリプトから自動で出した |
| C・D・E の固定と開封の履歴 | 表 II に正しく書いた |
| H4 の失敗の記載 | §VII-D に、E17 のパラメータ、ギャップ、原因（実現可能性による損失）、枝の違いではないこと（中央値の差 $1.9\times10^{-6}$）を書いた |
| 負の劣化費用の環境が主結果に混ざっていないか | 表 III は $d_L > 0$ だけ（`make_numbers.py` の `pos`）。境界の 39 環境は §VII-E で別に報告した |
| E の成功の割合の解釈 | 「一般の確率ではない」と §VII-D に明記した |
| `solve_F` の扱い | 「有限の数値探索で、証明された最適ではない」と明記した。M3 が上回った環境があることを図 4 の注に書いた |
| 捕捉率の分母 | $W_F - W_{\text{hand}} \ge 10^{-3}W_{\text{hand}}$ のときだけ使い、絶対的なギャップも併記した |
| Deep Sets | 保存済みのモデル（再学習なし）。封印された領域と $d_L < 0$ では評価していない（32 環境で評価）。許容値に 32/32 で違反したことを表 III に書いた |

## 3. 図表と結果ファイルの対応

| 原稿 | 内容 | 生成スクリプト | 結果ファイル |
|---|---|---|---|
| 表 I | 結果の状態（仮定） | 手書き（`theory/scope_phase36.md` に対応） | — |
| 表 II | 環境の集合 | 手書き。数は `numbers.tex` | `p35_locus_theory.json`、`p36_E_evaluation.json`、`p35_random_scan.json` |
| 表 III | 方式の比較（$d_L > 0$、57 環境） | `tools/make_numbers.py` → `tab_main.tex` | `p3_compare_{val,d70,e2,e3kN,c}.json`、`p3_d_evaluation.json`、`p35_numerics.json` |
| 表 IV | 確認集合 E | `tools/make_numbers.py` → `tab_E.tex` | `p36_E_evaluation.json` |
| 図 1 | $\Gamma$ 対実際のギャップ | `tools/make_figures.py` → `figures/fig_gamma.pdf` | `p35_locus_theory.json`、`p36_E_evaluation.json` |
| 図 2 | $F(t)$ と $W_{\text{ext}}$・$F^{\text{free}}$ | `experiments/p35_figure.py` → `reports/figures/p35_locus.png`（コピー） | 計算し直す（閉形式と評価器、数秒） |
| 図 3 | $W$–$p^*$ の平面 | `experiments/p3_figure.py` → `reports/figures/p3_w_pstar.png`（コピー） | `p3_compare_{d70,e2,sens}.json`、`e4_frontier_{d70,e2}.json` |
| 図 4 | E、$\mathcal B = \emptyset$ のギャップ | `tools/make_figures.py` → `figures/fig_E.pdf` | `p36_E_evaluation.json` |
| 本文の数値（マクロ `\n…`） | — | `tools/make_numbers.py` → `numbers.tex` | `numbers.json` の `sources` |

## 4. 本文に直接書いた数値（マクロでないもの）

| 数値 | 出典 |
|---|---|
| Method 3 のギャップ $8.1\times10^{-6}$、Method 2 の $1.1\times10^{-4}$、Method 1 の $6.5\times10^{-3}$（§VII-C） | `tab_main.tex`（同じ生成） |
| v1 の違反 $1.7\times10^{-9}$（$N = 60$） | `p3_timing.json`（`M2_meets` = False）と `reports/phase35_numerical_guarantees.md` §1 |
| 13 of 14（$\mathcal B$ が空の 14 環境のうち $d_L \le 0$ が 13） | `numbers.tex` の `devEmptyNonPosN` |
| 実験の定数（$\rho_1 = 2.6$ など） | `vendor_release` の凍結定数（`enf.S`） |
| H2 の基準の数（11、13）、$10^{-4}$、$10^{-5}$ | `results/p36_hypotheses.json` |

## 5. 再現の手順

```sh
# Python は release/.venv（numpy、scipy、mpmath、matplotlib）
cd research_extensions/paper1_strengthening/journal_candidate/tools
python make_numbers.py      # numbers.tex, tab_main.tex, tab_E.tex, numbers.json
python make_figures.py      # figures/*.pdf と、reports/figures からのコピー
cd ..
latexmk -pdf main.tex       # IEEEtran、bibtex
```

結果ファイルを最初から作り直す場合の手順は次のとおり（合計で約 2 CPU 時間）。

```sh
cd research_extensions/paper1_strengthening/experiments
python p3_compare.py all ; python p3_timing.py      # Phase 3（v1、比較対象）
python p35_locus_theory.py ; python p35_random_scan.py ; python p35_numerics.py ; python p35_analyze.py
# E は一度だけ評価するように作ってある（p36_evaluate.py は既存の結果があると実行を拒否する）
```

**依存。**

- Python 3.12、numpy、scipy（HiGHS）、mpmath 1.3.0、matplotlib。
- `research/paper1/src/jr_core.py` と `release/`（凍結）。2026-11-07 までは同じ内容の `journal_revision/src/jr_core.py` と `journal_revision/vendor_release/` を参照していた。
- 保存済みの Deep Sets（`model_diagnosis_seed10.pt`、PyTorch）は表 III の 1 行だけに使う。
- LaTeX は TeX Live の IEEEtran、latexmk。

## 6. 監査で見つけた点

- 図 3 は Phase 3 の図の再利用で、Method 3 を含まない（Method 1・2・`solve_F`）。図の注にそう書いた。$\mathcal B$ が空でない環境なので、Method 2 と Method 3 は同じになる。
- 図 2 のスクリプトは `design35.split_rule` を使う。Phase 3.6 で出力を変えない引数を加えた後のものなので、図の内容は Phase 3.5 の時点と同じである。
