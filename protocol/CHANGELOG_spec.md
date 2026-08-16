# 事前仕様（experiment_spec.md）の変更履歴

事前登録の趣旨により、仕様の解釈・具体化・変更はすべてここに日付付きで記録する。
論文にも開示する。

---

## 2026-07-26 — step4 を 4a（診断の定量化）/ 4b（学習）に分割

**変更**: spec §6 の step4「learned mediator 実装」の内部を二段に具体化する。

- **step4a — 診断の定量化（exact evaluator のみ、DL なし）**
  公開情報（公開属性 + y_i + 共有信号 w）を使う実装可能機構クラスの**厳密上限**を、
  step3(c) と同じ分離可能性の手法で解く。問い: この上限は UNI／手設計代表を
  δ_W = 3% 超えられるか。
- **step4b — learned mediator**
  step4a の結果で分岐する。
  - 余地がある（上限が手設計を δ_W 超）→ spec §2/§6 どおり generic Deep Sets と
    diagnosis-informed Deep Sets を同一規模で実装し、両者の差で診断の効果を測る。
  - 余地がない（上限が手設計と δ_W 以内）→ exact evaluator による honest null の確定。
    DL は「余地がないことの追認」として最小限回し、null は exact 側の結果で主張する。

**理由**: step3(c) で、最適化済みの手設計クラス（サイズ k 固定・公開属性のみ・
周辺確率が z のみに依存）が**クラス最適の 99.9986%** に達し、UNI 比の利得が
+0.009% にとどまることが厳密に示された。属性加重で取れる余地は原理的にほぼゼロ
（低費用群への集中は蓄電枯渇→空売りで C_BUY を払う損が劣化費用差を圧倒する）。
したがって learned mediator に余地があるとすれば y_i 条件と共有信号 w の構造に
限られる。spec §6 step4 が diagnosis-informed の帰納バイアスとして挙げる
「y 条件」の有無こそが診断の実体であり、その定量化を学習の前に置く。

**逸脱ではない理由**: 判定基準（δ_W = 3%, δ_p = 相対2% かつ 絶対0.005）、比較列、
入力属性、test 非開封、二変種を必ず両方作る方針は一切変更していない。step4 の
内部順序を具体化しただけである。honest null の場合でも spec §5 の null 命題を
そのまま使う（それを exact 側で強めた形で主張する）。

**評価環境**: step4a は validation 環境でのみ評価する。test は封緘のまま。

---

## 2026-07-26 — 【自己申告】test 領域のパラメータでの first-best 値を偶発的に観測した

**事実**: step5 の計算実行可能性を確かめる目的で first-best（群単位縮約 DP）の実行時間を
計測した際、パラメータに test 領域の値を使ってしまい、次の値を観測した。

    N=20, Δ=0.08, δy=0.075, 価格遷移は **train の PZ**: first-best = 13.5171 (5.9s)
    N=24, Δ=0.08, δy=0.075, 価格遷移は **train の PZ**: first-best = 16.2287 (18.5s)

**観測していないもの**: test 環境における UNI・手設計代表・generic/diagnosis DL・U・U_c の
いかなる値も観測していない。test の価格遷移 PZ（[[0.75,0.25],[0.30,0.70]]）を使った値、
および Δ=0.10 の値も観測していない。したがって上記は厳密には test 環境の値ではなく、
「test 領域に入るパラメータでの上限値」である。

**影響評価**: first-best は比較対象ではなく評価上限であり、凍結対象のいずれの決定にも
入っていない。観測時点で以下はすべて凍結済みだった。
  - 手設計代表 (β*=1.0, ρ*=0.55) … step3 で確定・frozen_hand_design.json
  - generic / diagnosis-informed の重み … model_*_seed10.pt
  - 判定閾値 (δ_W=3%, δ_p=相対2% かつ 絶対0.005) … spec §3
  - 環境分割 … env_split.py
観測後にこれらを一切変更していない。よって「test を見て設計を調整した」事実はない。

**処置**: 本件を論文に開示する。実行時間計測には今後 test 領域外のパラメータ
（例 N=18, Δ=0.05）を使う。封緘ゲート（env_split.test_envs）は迂回していないが、
ゲートは環境リストにしか掛かっておらず、パラメータを直接渡す経路を塞いでいなかった。

---

## 2026-07-26 — 封緘ゲートの穴を修正（値レベル封緘 seal.py の導入）

**変更**: 上記自己申告への処置として `seal.py` を追加し、封緘を二重化した。

- 従来: 封緘は `env_split.test_envs()`（環境リストの取得口）にしか掛かっていなかった
- 追加: **値レベル**のゲート。test 専用の値
  （N∈{20,24} / DEGR∈{0.00,0.02,0.18,0.20} / P_Y∈{0.425,0.575} / test の PZ）に
  触れた時点で `seal.SealError` を送出する
- 計測点: `env_split.attributes`, `firstbest.solve_homogeneous / solve_two_group /
  solve_full_unreduced`, `hetero.eval_sizek / eval_independent / eval_fixed`,
  `step4a_diagnosis.group_eval`, `step4b_deepsets.torch_group_eval`
- manifest は `env_split._TEST` から自動導出（値の二重管理をしない）

**設計判断**: 「test 環境との完全一致照合」ではなく「test 専用の値への接触」を検査する。
理由は、当該 slip が N=20/24・Δ=0.08・δy=0.075 を使いつつ価格遷移 PZ は train のもの
だったため、完全一致照合では捕捉できなかったからである。保守側に倒し、train/validation の
値とは一切衝突しないことを確認した。

**検証**（`verify_seal.py`）: slip の再現を含む 12 経路を遮断、train/validation の 16 経路は
誤検知ゼロ、封緘状態は維持。挿入後の回帰確認として step2 が 11/11 合格、hetero 自己テストが
四腕一致、凍結成果物（手設計代表・DL 重み）の再現差 0.00e+00、first-best 同質が
5.3048 / 10.6476 を再現することを確認済み。

**開封手順**: `env_split.test_envs(unseal=True, reason=...)` が両ゲートを同時に解除する
（理由の明示は必須）。

---

## 2026-07-26 — step5 の解釈規則を開封前に凍結（自己申告 2 への処置）

diagnosis-informed が Δ を識別できない（入力正規化の帰結）ことへの解釈規則 R1〜R3 を
`step5_protocol.md` §4b に追記した。要旨:
- R1: 強度外挿での成績を「強度への頑健性」の証拠に使わない（Δ 不変なので自明）。
  「強度情報なしで y 条件構造のみで到達できる水準」の証拠としてのみ引用する
- R2: Δ を正しく反映する量（U, U_c, 手設計代表）との乖離は Δ 不変性の帰結として解釈し、
  限界に開示する
- R3: 主判定は δ_W / δ_p のみで行い、強度外挿での相対順位変化を追加の証拠にしない

設計・重み・閾値は一切変更していない。

---

## 2026-07-26 — step5 実行（test 開封、一回のみ）

**開封**: `env_split.test_envs(unseal=True, reason="step5 final evaluation, authorized by Xun")`
を 1 回だけ実行。開封前の封緘状態「封緘中」、開封後「開封済み」をログに記録
（`step5_out.txt`）。凍結成果物（β*=1.0, ρ*=0.55, model_*_seed10.pt, 閾値, 環境分割）は
開封後に一切変更していない。

**判定**: 勝利条件 **不充足**。8 test 環境のうち、条件#1（δ_W=3%）と条件#2（δ_p）を
**同時に満たす環境は 0/8**。honest null（spec §3 の第3条件「W 向上と引き換えに認証指標が
δ_p 超で悪化」に該当）。

**事前予測（§4）との照合: 6 件中 2 件的中、4 件乖離。** 乖離を以下に明記する。

1. 【乖離・重要】「U_c は手設計代表を δ_W=3% 超えない」→ **反証**。test では
   **4/8 環境で U_c が δ_W を超えた**（最大 +3.456%、いずれも k/N≈0.70）。
   validation（N∈{10,14}, k/N≦0.64）では最大 +1.37% だったため、この副命題は
   **規模・k/N の外挿で成立しない**。
2. 【乖離】「diagnosis が δ_p を全環境で超過」→ 実測 5/8。低 k/N では δ_p を満たす。
3. 【乖離】「diagnosis が手設計代表を +1〜+3.5%」→ 実測 +1.19〜+4.33%（上振れ）。
4. 【乖離】「generic は不安定（-4.1〜+0.6%）」→ 実測 **-6.27〜-4.57% で一貫して悪い**。
   未見規模では不安定ではなく系統的に劣化する。
5. 【的中】diagnosis は U の 99% 超に到達（99.66〜99.92%）。
6. 【的中】結論は honest null。

**判定の構造（k/N で完全に分離）**:
- 低 k/N（0.29〜0.30）: diagnosis は δ_p を満たすが ΔW=+1.19〜+1.45% で **#1 不充足**
- 高 k/N（0.70〜0.71）: diagnosis は ΔW=+4.32〜+4.33% だが Δp*=+0.132〜+0.141 で **#2 不充足**

**中心命題への影響（要再協議）**: 「律速は執行である／認証を満たす限りクラス上限は
手設計を δ_W 超えられない」という validation 由来の文言は **test で支持されない**。
高 k/N では δ_p を満たす公開情報機構が手設計を +3.13〜+3.46% 上回って存在する（U_c）。
learned mediator がそれを取り逃したのは、凍結された損失が **厚生のみを最適化し認証を
無視する**ためで、実際 4 環境すべてで認証を壊す側（p* > cap）に着地した。
したがって honest null は「**この仕様の学習器について**」であって「クラスについて」ではない。
Abstract・中心命題の確定文言は再協議とする（本文には未記載のままにしてある）。

---

## 2026-07-27 — 凍結中心命題・Abstract 二文の改訂（test による反証を受けて）

**凍結時の文言（v1.0 / spec §5 の null 分岐）**:
> Exact identification reveals a low-dimensional design structure already captured by an
> interpretable attribute-weighted mechanism; neither a diagnosis-agnostic nor a
> diagnosis-informed learner adds material value. The evaluator itself explains why
> additional learning is unnecessary here.

validation 時点でこれを「律速は執行である／認証を満たす限りクラス上限は手設計を δ_W
超えられない」の形に具体化する方向で合意していた。

**改訂の理由（test による反証）**: step5 で、開封前に凍結した予測
「U_c は手設計代表を δ_W=3% 超えない」が**反証された**。test の 4/8 環境（いずれも
k/N≈0.70）で U_c が手設計を +3.13〜+3.46% 上回る（`results/results_step5.json` 行 3,4,7,8）。
すなわち δ_p を満たす公開情報機構で手設計を 3% 超上回るものが**存在する**。
したがって上記の文言は 2 点で test に支持されない。
- 「学習の追加価値がない」は不正確: diagnosis-informed は +1.19〜+4.33% を実際に得ている
  （ただし δ_p と両立しない）。
- 「律速は執行」は不正確: 認証済み領域に手設計より良い解が存在し、学習器はそれを
  取り逃した。律速は執行そのものではなく、**目的関数が認証を含まないこと**である。

**改訂後の文言（本文で使用、スコープ限定つき）**:
- Abstract 二文目: *"Within the studied class of memoryless, public-information,
  fixed-size mechanisms, exact identification finds a design principle that attribute
  weighting cannot supply — conditioning on the public generation shock — and the same
  exact machinery then shows that the welfare it buys is paid for in enforcement, so that a
  learned mediator trained on welfare alone satisfies the welfare and certification criteria
  jointly in none of the unseen test environments."*
- 中心命題（§VI-E / §VIII）: honest null は **この仕様の学習器・この目的関数について**
  であってクラスについてではない。認証済み領域に手設計を上回る機構が高 k/N で存在し、
  厚生のみを目的とする学習器がそれを取り逃した。これは否定的結果ではなく設計指示である。

**逸脱ではない理由**: 判定基準（δ_W, δ_p）、比較列、入力属性、環境分割、test プロトコルは
一切変更していない。改訂したのは、凍結時に「両出口を用意する」と定めていた出口文言の
うち、test 実測が支持する形への確定である。反証された予測は隠さず §VI-E と
Reproducibility の予測対照表に記載した。

**照合**: 本改訂の根拠となる test 数値は `results/results_step5.json` および
`results/logs/step5_out.txt` に一次記録があり、本文 Table I・§VI-E・Table II の全数値が
そこから導出されることを 2026-07-27 に機械照合済み（`protocol/step5_reconciliation.md`）。
