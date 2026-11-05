# 記録：緩和問題の最大点が実現できない環境の数（16/16 と 14/16）

作成 2026-11-05。元の報告書は変更していない。投稿候補原稿は、この数を書いていないので変更不要。

## 何が問題になったか

教材を作る途中（2026-11-05）に、Experiment B の格子の最大点を LP で調べると 14/16 しか実現できない点でなかった。そのため、`residual_risks_and_open_problems.md` O5 の「数値では 16/16 環境で実現できなかった」を誤りと報告した。

確認し直した結果、**この報告は取り違えだった。** 二つの数は、別の 16 点についての数である。

| 対象 | 環境 | 実現できない点の数 | 根拠 |
|---|---|---|---|
| 凍結原稿の $U$ の点（緩和問題の格子最大、$\bar p = \infty$） | validation 8、test 8 | **16/16** | 既存の phase05 の LP 監査（`p1_realizability.json`）。今回 `src/jr_core.py` の LP で再検証し、16 点すべてで一致 |
| Experiment B の格子の最大点（$\bar p = \infty$） | validation 8、D70 8 | **14/16** | `src/jr_core.py` の LP。$N = 30$（$k = 21$、$\Delta = 0.03$・$0.05$）の 2 点は実現可能 |

- O5、`p0_math_final_report.md`（P0-1）、`paper1_submission_audit.md`、`proposition23_revision_plan.md` の「16/16」は、凍結原稿の $U$ の点についての記述で、**正しい**。
- ただし O5 は「どの 16 環境か」を書いていない。Experiment B の 16 環境についての記述と読むと誤りになるので、ここで範囲を明記する。

## N = 30 の 2 環境について

格子が粗いため、格子上の最大点が、たまたま実現可能な範囲に入った。真の緩和上界はそれより大きい。

| 環境 | 格子の最大 | 実現できた値（達成値） | 緩和問題の上界（分枝限定法） |
|---|---|---|---|
| N=30 k=21 Δ=0.03 | 17.71676 | 17.71807 | 17.71944 |
| N=30 k=21 Δ=0.05 | 17.71730 | 17.71868 | 17.71997 |

真の緩和最大点が実現できるかどうかは調べていない（系 1 の適用範囲外。`remaining_issues.md` M3）。

## 検証の再現

```
cd journal_revision
python experiments/audit_relaxed_grid_realizability.py
# -> results/audit_relaxed_grid_realizability.json
#    frozen U points: n = 16, unrealizable = 16, agrees with phase05 = True
#    Experiment B grid maxima: n = 16, unrealizable = 14
```

test の値は LP（$N$、$k$、$\delta_y$）に入るだけで、何かを調整したり選んだりはしていない（報告値の数学的な監査）。CPU 時間は 1 秒未満。
