# 入力データ（監査の中間結果）

研究コードの一部が読む、既存の監査の出力です。どれも凍結済みの研究（Paper 1）の結果だけから作られたもので、新しい実験の結果ではありません。作成したスクリプトは別の作業領域（`paper2_self_enforcing_ce/audit/`）にあり、このリポジトリには含めていません。

| ファイル | 内容 | 使うスクリプト | SHA-256 |
|---|---|---|---|
| `p1_realizability.json` | 凍結原稿の各点（validation・test の U、U_c、L1、学習した方式）の π と、実現可能性 LP の判定。元の入力は `results/results_step4a.json`、`results_step4a2.json`、`results_step5.json`（ハッシュはファイル内の `meta`） | `p0_2_boundary.py`、`p0_2b_face_sweep_and_p0_5.py`、`audit_relaxed_grid_realizability.py` | `fe0f24fdd67c6c40558eef658d49fc51139c034ee006c5a16a05089036b6f16a` |
| `scaling_audit.json` | 家庭数を増やした環境（`results/results_step7_scaling.json`）の点の π | `p0_2_boundary.py` | `7b755378f8eb1c207765f583b710703dbea5f3aba191666d89eeead112a7358c` |
| `binding_points.json` | 代表環境での、p* を決める情報集合と遵守価値 | `p0_2b_face_sweep_and_p0_5.py` | `9d91f29a9bc56146066197bdf2e94adc828949d04889e72f64ac2c918b1f413e` |

`p1_realizability.json` の判定は、`experiments/audit_relaxed_grid_realizability.py` が `src/jr_core.py` の LP で独立に検証し直しています（validation・test の U の点 16 点すべてで一致）。
