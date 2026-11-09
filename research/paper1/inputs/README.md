# 入力データ（監査の中間結果）

研究コードの一部が読む、既存の監査の出力です。どれも凍結済みの研究（Paper 1）の結果だけから作られたもので、新しい実験の結果ではありません。作成したスクリプトは別の作業領域（`paper2_self_enforcing_ce/audit/`）にあり、このリポジトリには含めていません。

| ファイル | 内容 | 使うスクリプト | SHA-256 |
|---|---|---|---|
| `p1_realizability.json` | 凍結原稿の各点（validation・test の U、U_c、L1、学習した方式）の π と、実現可能性 LP の判定。元の入力は `results/results_step4a.json`、`results_step4a2.json`、`results_step5.json`（ハッシュはファイル内の `meta`） | `p0_2_boundary.py`、`p0_2b_face_sweep_and_p0_5.py`、`audit_relaxed_grid_realizability.py` | `fe0f24fdd67c6c40558eef658d49fc51139c034ee006c5a16a05089036b6f16a` |
| `scaling_audit.json` | 家庭数を増やした環境（`results/results_step7_scaling.json`）の点の π | `p0_2_boundary.py` | `7b755378f8eb1c207765f583b710703dbea5f3aba191666d89eeead112a7358c` |
| `binding_points.json` | 代表環境での、p* を決める情報集合と遵守価値 | `p0_2b_face_sweep_and_p0_5.py` | `9d91f29a9bc56146066197bdf2e94adc828949d04889e72f64ac2c918b1f413e` |

次の 4 つは、2026 年 7〜8 月の事前登録研究（旧研究）の凍結結果の写しです。現在の例題とスクリプトが読むので、旧研究を main から外したとき（2026-11-09）に、旧 `results/` からここへ移しました。中身は変えていません。SHA-256 は、タグ `paper1-pre-cleanup-2026-11` の凍結ハッシュ表 `provenance/PAPER1_SUBMISSION_SHA256.txt` の値と一致します。

| ファイル | 旧パス | 内容 | 使うもの | SHA-256 |
|---|---|---|---|---|
| `results_step3a_four_arm.json` | `results/results_step3a_four_arm.json` | FIX・IND・UNI・ROT の評価 | 教材の例題 ex4 | `e5ed97b429a0cc6845baaccd4bf5f4dd183de5f4dfbbac4986860eb7c0ca55b9` |
| `results_step4b.json` | `results/results_step4b.json` | 学習した方式の validation の結果 | `experiments/exp_a_mc.py`（Experiment A） | `2b67bef785578f938d2f1408b859ee5a4a30bf86469b8300bf1c723e7394264c` |
| `results_step5.json` | `results/results_step5.json` | test の一度だけの評価 | 教材の例題 ex6 | `003fd61b38618dbbce4c191920406f7c2579fa9cf411132edc6ad8b04d0eb85e` |
| `step5_out.txt` | `results/logs/step5_out.txt` | test の評価の実行ログ（教材の $U_c$ の改善 +3.13〜+3.46% の出典） | 教材の数値の出典 | `77c423ee3b300a26a3b2ff8a6fc4cb93650acac5fcbd375ef3a2b3e53cc2593f` |

上の表の「元の入力」に挙がっている `results_step4a.json`、`results_step4a2.json`、`results_step7_scaling.json` は、タグ `paper1-pre-cleanup-2026-11` から取り出せます（ルートの README の Historical Research Archive）。

`p1_realizability.json` の判定は、`experiments/audit_relaxed_grid_realizability.py` が `src/jr_core.py` の LP で独立に検証し直しています（validation・test の U の点 16 点すべてで一致）。
