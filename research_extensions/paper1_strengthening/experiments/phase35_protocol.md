# Phase 3.5 の作業記録（理論・数値保証・監査・SOTA）

作成 2026-11-06。Phase 3 のコミット `2fe1adb` から始めた。

## 1. 範囲と制約

- 既存の結果、凍結した記録、原稿、教材は変更しない。
  - Phase 3 の `src/design.py` と結果ファイルは変更していない。D の評価は `design.py` のハッシュに結びついている。
  - 新しいコードは、新しいファイルに置いた：`src/locus.py`、`src/design35.py`、`src/hp_eval.py`、`experiments/p35_*.py`。
- Deep Sets の学習、Phase 4、原稿の書き直しはしない。release の封印は解除しない。
- 確認集合 C・D は開封済みである。新しい未見の確認集合は**作っていない**。Phase 3.5 の数値はすべて、開発環境・開封済みの環境・新しい乱数の環境（探索用）での結果であり、事前登録した確認ではない。
- `p35_random_scan.py` の乱数の 1,500 環境（seed 20261106）は、反例を探すための開発用の探索である。仮説の確認には数えない。

## 2. 実行したもの

| スクリプト | 内容 | 結果 |
|---|---|---|
| `p35_locus_theory.py` | 命題 8・9、系 5・6、定理 2、命題 11 と、条件 (C1')・(C2')・(L)・(S) の 96 環境での確認 | `p35_locus_theory.json` |
| `p35_random_scan.py` | 乱数の 1,500 環境での反例探し | `p35_random_scan.json` |
| `p35_numerics.py` | v2（余白 1e-6、独立な高精度の再評価、フォールバック）での M1・M2・M3・M3opt・F。96 環境と、規模の 6 環境（N = 10〜60） | `p35_numerics.json` |
| `p35_audit.py` | $d_L$ の分類と、Phase 3 の結果の再集計 | `p35_audit.json` |
| `p35_analyze.py` | v2 の集計 | `analysis_p35.json` |

## 3. 変更記録

- 2026-11-06：`src/design35.py` の `split_rule(variant="opt")` で、$\overline{\mathcal B}$ で切った $t^*$ が実行不可能なとき均衡配分に戻る処理を加えた。乱数の環境で見つけた例（`theory/counterexamples.md` §9.4）による。
  - この変更は、`p35_numerics.py` の実行を始めた**後**に入れた。
  - 96 環境と規模の環境ではこの場合は起きていない（`M3opt` の `info` に `opt_infeasible_used_tb` がない）。したがって結果は変わらない。
  - 参照用の変種で、採用する方式（M3）には影響しない。

## 4. 計算時間

累計は `reports/phase35_final_assessment.md` §6 に記す。
