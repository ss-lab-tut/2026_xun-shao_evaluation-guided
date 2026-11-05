# Paper 1 の研究コード（2026年11月 Journal Strengthening）

Paper 1（"Evaluation-Guided Design of Coordination Mechanisms for Distributed Energy Resources"）の 2026 年 11 月の数学監査と追加実験（P0、Experiment A・B・C）のコード、テスト、結果です。修士A・B の研究と、Paper 1 の再現に使います。

- 学生向けの説明は [修士A の教材](../../docs/tutorials/master_A.md)（実現可能性・上界・Experiment A）と [修士B の教材](../../docs/tutorials/master_B.md)（Experiment B・C）にあります。
- 元の研究（事前登録した研究）のコードは [`release/`](../../release/) です。このコードは `release/src/` の評価器と、`release/artifacts/` の保存済みのモデル・手設計を読み込んで使います。`release/` は変更していません。

## 何が入っているか

| ディレクトリ | 内容 |
|---|---|
| `src/jr_core.py` | 独立に書いた厳密評価器（Proposition 1）、実現可能性 LP と系統丸めによる構成（Proposition 2）、Border 型の不等式、結合連鎖による検証 |
| `src/jr_bounds.py` | 分枝限定法による上界（記号計算した閉形式と区間の囲い込み。倍精度で、外向き丸めはしない） |
| `src/jr_sim.py` | Monte Carlo のための、家庭 N 軒の系のシミュレータ（Experiment A） |
| `experiments/` | P0・Experiment A・B・C と監査のスクリプト（下の表） |
| `results/` | 2026-11-05 に実行した結果。教材と投稿候補原稿の数値はここから取っている |
| `inputs/` | 既存の監査の出力（出典とハッシュは [`inputs/README.md`](inputs/README.md)） |
| `tests/` | 研究コードのテスト（12 本、約 1 秒） |
| `docs/execution_declaration.md` | 実験の前に固定した条件と判定基準（実行宣言） |

## 準備とテスト

```bash
cd release
python -m venv .venv
.venv/bin/pip install -r ../research/paper1/requirements.txt   # release/ の依存 + sympy
.venv/bin/python -m pytest -q                                 # release/ のテスト 22 本
cd ../research/paper1
../../release/.venv/bin/python -m pytest -q tests             # 研究コードのテスト 12 本
```

## スクリプトと計算時間

どのスクリプトも、このディレクトリ（`research/paper1/`）からの相対パスで入出力を決めるので、どこから実行しても動きます。**実行すると `results/` の同名のファイルを上書きします。** 保存済みの結果と比べるときは `git diff`、元に戻すときは `git checkout -- results/` を使ってください。自分の新しい実験の出力は `thesis_<自分の名前>/` に書いてください。

| スクリプト | 内容 | 出力 | CPU 時間の目安 |
|---|---|---|---|
| `p0_1_reduction_and_realizability.py` | Proposition 1 の検証（release との一致、結合連鎖）、N = 2 の反例、Border と LP の比較 | `p0_1.json` | 約 40 秒 |
| `p0_1b_border_balance.py` | 凸結合と境界の近くでの Border と LP の比較 | `p0_1b_border_balance.json` | 約 1 分 |
| `p0_2_boundary.py` | 保存点の境界での p* の扱い | `p0_2_boundary.json` | 数秒 |
| `p0_2b_face_sweep_and_p0_5.py` | 全面の掃引（p* の跳び）、遵守価値 | `p0_2b_p0_5.json` | 数秒 |
| `p0_3_bounds.py` | validation の U・U_c と上界（分枝限定法） | `p0_3_bounds.json` | 約 40 分 |
| `p0_4_first_best.py` | 完全情報の参照方策と平均報酬最適値（相対価値反復） | `p0_4_first_best.json` | 約 10 秒 |
| `exp_b_frontier.py [val\|d70\|all] [開始 終了]` | Experiment B：実現可能なフロンティアと上界 | `exp_b_<which>.json` | 全 16 環境で約 4 時間 |
| `exp_b_merge.py` | Experiment B の結果の結合 | `exp_b_merged.json` | 1 秒未満 |
| `exp_b_verify_constructions.py` | 構成した機構がちょうど k 台を選ぶかの検査 | `exp_b_constructions_verified.json` | 数十秒 |
| `audit_bnb_incumbents.py` | 分枝限定法の暫定解 192 点の再評価 | `sc_bnb_incumbent_audit.json` | 約 10 秒 |
| `audit_relaxed_grid_realizability.py` | 緩和問題の最大点が実現できるかの LP 監査（16/16 と 14/16） | `audit_relaxed_grid_realizability.json` | 1 秒未満 |
| `exp_c_ablation.py` | Experiment C：属性・発電 y・Deep Sets の比較（学習はしない） | `exp_c.json` | 約 15 秒 |
| `exp_a_mc.py` | Experiment A：厳密評価と Monte Carlo の比較 | `exp_a.json`、`exp_a.log` | 約 6 時間 |
| `report_tables_bc.py` | Experiment B・C の表と図 | `table_exp_b.md`、`table_exp_c.md`、`figures/exp_b_frontier.png` | 数秒 |

順序の制約：`exp_b_merge.py` は `exp_b_frontier.py` の後、`exp_c_ablation.py`・`exp_a_mc.py`・`audit_*.py`・`report_tables_bc.py` は `exp_b_merged.json` の後です。保存済みの `exp_b_merged.json` があるので、Experiment B をやり直さなくても後の段は動きます。

## 守ること

- **test 環境は開封済みです。** 新しい実験の test として使いません。test の値は、報告値の数学的な監査（LP による実現可能性の確認など）にだけ使っています。封緘の仕組みは `release/src/seal.py` にあります。
- **D70 は事後の開発環境です**（test の結果を見た後に作った。未見の test ではない）。定義は `docs/execution_declaration.md` §3。
- 判定基準は `docs/execution_declaration.md` で実行前に固定しました。結果を見てから変えていません。

## ここに含めていないもの

- 投稿候補原稿（`journal_revision/submission_candidate/`）と、その数値・図を作るツール。
- 研究の報告書（`journal_revision/reports/`）と、証明の長い版（`journal_revision/docs/proposition23_proofs.md`）。
- `vendor_release/`（`release/` とバイト単位で同じ写しだったので、代わりに `release/` を参照しています）。

これらはブランチ `journal-strengthening-2026-11` にあり、投稿前のため GitHub には push していません。必要な場合は指導教員にアクセス方法を確認してください。証明の要点は修士A の教材の第 5〜8 章にあります。

## journal_revision/ からの変更

コードの計算内容は変えていません。変えたのは次の点だけです。

- パス：`vendor_release/` → リポジトリの `release/`。自分の PC の絶対パス → `results/`（凍結済みの結果）と `inputs/`。
- `submission_candidate/tools/audit_bnb_incumbents.py` を `experiments/` に移した。
- `report_tables_bc.py`：`figures/` がなければ作る。
- `tests/` と `requirements.txt` と、この README を追加した。
