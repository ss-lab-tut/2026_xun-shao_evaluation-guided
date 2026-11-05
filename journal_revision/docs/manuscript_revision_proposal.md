# 投稿用原稿の修正案（T-EMPR 向け）

作成 2026-11-05。

- **凍結済みの `manuscript/main.tex` は変更していない。** 本書は修正案である。採否は著者が決める。
- 数値は、`reports/p0_math_final_report.md`、`reports/exp_b_c_report.md`、`reports/exp_a_report.md` から取った。
- Experiment A の数値は `reports/exp_a_report.md` による（2026-11-05 確定）。
- 文案は英語で示す。

## 0. 方針

1. **枠組み**（T-EMPR の範囲に合わせる）
   - 主題は、「推薦による DER の協調的な市場参加と、それに必要な執行負担」とする。
   - 厳密評価は、その負担を測る**道具**として位置づける。T-EMPR は、解析手法の開発が主で市場は付随的な論文を範囲外としているためである。
   - p* は、**仮定した執行制度のもとで必要な最小の罰金**である。実際の市場運用の費用とは同一視しない。
2. **数学**
   - 命題 2（評価の縮約）、補題 M（充電の単調性）、命題 3（実現可能性）を置く。
   - 上限は、四つの量（緩和値、証明つきの上界、実現できる値、執行制約つきで実現できる値）に分ける。
3. **事前登録した判定**
   - test の判定、6 つの予測とその的中・外れは、そのまま残す。
   - 事後の監査と開発実験は、本文と表で「post hoc」と明記する。

## 1. Abstract（置き換え案）

```latex
\begin{abstract}
An operator that coordinates household batteries by private recommendations cannot compel
compliance; it can only penalize deviations. We ask how much enforcement a recommendation
scheme needs, and what that requirement does to the welfare the scheme can deliver. For a
class of memoryless, public-information schemes that recommend a fixed number of sales in
the high-price regime, we show that welfare and the minimum per-deviation penalty that makes
compliance optimal depend on a scheme only through four selection marginals, characterize
which marginals an exactly-$k$ scheme can realize, and compute certified bounds on the
realizable welfare--enforcement frontier. Exact evaluation identifies the design lever:
weighting by degradation cost is worth less than $0.03\%$, while conditioning on the public
generation shock is worth $+1.4\%$ to $+3.4\%$ over a tuned hand design in realizable
schemes. The same lever lowers the value of holding a charge and so raises the required
penalty; under the hand design's enforcement level the realizable gain falls to $+0.7\%$ to
$+1.5\%$. In a pre-registered study with a sealed test set, a learned mediator trained on
welfare alone exceeded the enforcement tolerance wherever it cleared the welfare threshold.
\end{abstract}
```

- **根拠**：
  - +1.4〜+3.4% は Experiment B の制約なしの区間（validation と D70）。
  - +0.7〜+1.5% は cap_hand のもとでの区間（validation と D70）。
  - 0.03% は Experiment C の属性のみ（最大 +0.022%）。
  - 学習 mediator は、test の判定表 Table I による。
- 「0 of 8」の表現は、本文に残す。

## 2. Introduction（要点）

- **第 1 段落**：推薦はできるが強制はできない運用者。罰金は、仮定した執行制度の道具である。
- **第 2 段落**：
  - 課題は、W と p* を対で、機構クラス全体について比べることである。
  - シミュレーションでは、δ_p = 0.005 の水準の判定が難しい。Experiment A では、素朴な plug-in の MC の p* の上向きの偏りが、R = 10⁴ でも +0.006 で δ_p を上回った。cap から 0.005 内側の手設計を、R = 10³ で 57〜83% の割合で「超過」と誤判定した。
- **貢献**（言い過ぎを除いた版）：
  1. 評価の縮約（命題 2）と、実現可能性の特徴づけ（命題 3。既知の reduced-form の結果 [Border、CKM] の、この設定への応用であることを明記する）。
  2. 実現できる機構に限った、厚生と執行のフロンティア。証明つきの上界を付ける。
  3. 設計の知識。属性ではなく y への条件付けが余地を生むこと。その余地は、充電を保持することの遵守価値を下げて、必要な罰金を上げること。
  4. 学習の診断。厚生だけの目的では、執行の許容幅を見落とす。
- **削除**：「Welfare and enforceability turn out to be two faces of one number」。
- **代わりの文**：「the lever that buys welfare is the same one that raises the required penalty」。

## 3. Related Work（構成案。番号は `reports/sota_survey_source_EN.md`）

1. **DER・DR の誘因設計と市場**：[26][27][28][7][8][29][30][31]。
   - 罰金で IC を保つ機構 [7][8] と比べると、本研究は最小の罰金を機構ごとに求め、設計の軸にする。
2. **相関均衡・通信均衡・情報設計**：Aumann、Forges、[5][16][15][17][19][20][21]。
   - 推薦型の mediator は既存の概念である [19]。
   - 対称な利用者では mediation の利得が小さいという [21] と対比する。本研究では、利得は公開の衝撃への条件付けから生じる。
3. **服従の値段**：[39] k-implementation、[38] steering、[35][36] 後悔の尺度とその証明、[3] 自己拘束。
   - 本研究の p* は、それらの「動的で、私的な状態が行動で変わるゲームでの、逸脱 1 回ごとの版」と位置づける。
4. **reduced form**：[22][23][25]。命題 3 はその応用である。
5. **学習による機構設計と、DER の学習制御**：[35][37][41][6][14]、Hutchinson et al. 2024（既存の文献リストにあり、実在を確認済み）。

## 4. Model

- **機構クラスの定義**：z = 0 では全員に HOLD を推薦すること、w が各期独立であること（A3）を明記する。
- **(iii) matched-marginal** は (ii) から従うので、注記にする。
- **記号**：価格を ρ_z、周辺確率を π_{g,y}、混雑の係数を η、割引因子を γ_d とする（衝突を解消する）。
- **定義の文**（追加）：

```latex
$W$ is the stationary (undiscounted) average welfare per period under compliance; $p^*$ is
the smallest penalty, charged per observed deviation, for which no one-shot deviation from
the recommendation is profitable against the discounted ($\gamma_d=0.95$) compliant
continuation value. Information sets that occur with probability zero impose no obedience
constraint. $p^*$ is a requirement under an assumed enforcement regime, not an operating
cost incurred by the market.
```

## 5. Exact Evaluation（置き換え案の骨子）

- **Proposition 1（文言）**：「a map to a distribution over size-$k$ selections」とする。
- **Proposition 2（評価の縮約）**：
  - 前提 A1–A5 を、命題の中に書く。
  - 証明は `docs/proposition23_proofs.md` §1 による。
  - 「the constraint delimits which π are attainable」は削除する。
- **Lemma 1（充電の単調性。新規）**：w_g は (s, a) の関数で、s を固定すると a について非減少である。
  - 系：緩和問題の最適点は π_{g,1} を最小にし、実現可能性の必要条件に反する。
- **Proposition 3（実現できる周辺確率）**：LP の形で述べ、構成（系統丸め）と N = 2 の反例を付ける。
  - Remark：Border 型の 32 本の条件は必要条件である。十分性は [CKM] から従うと考えられ、数値でも一致した。
- **Remark（境界）**：
  - 成分が 0 や 1 のとき、対応する情報集合は現れない。
  - p_g は角 π_g = (1, 1) で不連続になる。
  - 報告したすべての点で、影響はなかった。
- **Ceilings → Bounds**：四つの量を定義する。
  - 区間演算による分枝限定法と、浮動小数点の丸めを吸収する幅を明記する。
  - 「exact up to the stated grid resolution」は削除する。
- **First-best → full-information reference policy**：
  - 割引最適な方策の定常平均であることを書く。
  - 平均報酬で最適な値との差（≤ 0.013%）を脚注にする。
- **評価器の検証**：
  - 一段逸脱と DP の突合（同質の N = 8）。
  - 独立な結合連鎖での照合（N = 4, 6。≤ 1.4e-14）。
  - 構成した機構の Monte Carlo（Experiment A と B）。

## 6. Results（主な変更）

1. **Table（新規）**：validation と D70 について、実現できる余地を、制約なしと cap_hand のもとで区間で示す。緩和値も併記する（Experiment B の表）。
2. **Figure（新規）**：実現できるフロンティア（`figures/exp_b_frontier.png` を清書したもの）。
3. **Table（新規）**：アブレーション（Experiment C）。全条件で W と p* を併記する。
4. **§V-C の書き換え**：

```latex
In every mechanism and environment we evaluate, $p^*$ is set by the same temptation: a
charged DER, in the high regime, recommended \textsc{hold}, deviating to \textsc{sell}; the
binding group is mechanism-dependent. The immediate gain is the same for every mechanism in
the class, because the aggregate is pinned at $k$. The difference is the discounted
compliance value of holding a charge, $\gamma_d\,\mathbb{E}[V_f(1)-V_f(0)]$, which
$y$-conditioning lowers---from $0.6460$ under the hand design to $0.5517$ under the
diagnosis-informed mediator in a representative environment.
```

5. **§VI-E（外れた予測）**：

```latex
In all four test environments the maximizer of $U_c$ is realizable (Proposition 3) and we
construct the mechanism explicitly (post hoc). A post-hoc development experiment that moves
only the concentration to $k/N\approx 0.70$, keeping heterogeneity and the price process at
their validation values, gives a realizable certified gain of only $+1.1\%$ to $+1.5\%$; the
$>3\%$ certified headroom seen in test therefore cannot be attributed to concentration alone.
```

6. **§VI-B**：「99.49% of U」に、U は緩和値なので、実現できる最大値に対する到達率はこれ以上である、と注記する。
7. **§VII Scalability**：「both class ceilings are exact」「+3.096% throughout」を、`paper1_corrections/proposed_revisions.md` §8 の文に置き換える。
8. **Exact vs Monte Carlo（新しい節または段落）**：`reports/exp_a_report.md` §5 の文案を使う。
   - 要点：
     - MC-W（10⁶ 期）の誤差 0.04〜0.07% は、属性の効果（< 0.03%）と上界の幅（≤ 0.02pp）より大きい。
     - MC-p* は、R = 10⁴ でも δ_p を超えて上向きに偏る。
     - 厳密評価は 1 回 0.1 ms で、MC より 10⁴ 倍以上速い。
   - 主張は「素朴な plug-in の MC では判定できない」に限る。改良した MC との比較はしていないと明記する。

## 7. Discussion（新規。T-EMPR の主題）

- **トレードオフの機序（物理と経済）**：
  - y = 0 の台を先に売らせると、充電した電池を「自分の発電がない期」にしか収益化できなくなる。
  - そのため、充電を保持する遵守の価値が下がり、売り逃げの誘惑に対して必要な罰金が上がる。
- **規制上の含意**：
  - 必要な罰金の水準（約 1.2〜1.7）は、高価格期の売電価格（2.6）の半分以上である。
  - 推薦型の協調で厚生の余地を使うほど、執行制度への要求が大きくなる。
  - 執行の許容幅を手設計の水準に固定すると、実現できる余地は約半分以下になる（+3.3% → +1.1〜1.5%）。
- **公開情報だけで設計できる方式の限界**：
  - x を観測しない限り、余地は緩和値に届かない（命題 3・補題 M）。
  - N が大きいほど、その差は縮む。

## 8. Limitations（明記する）

- 二値の SoC。
- 固定の k。
- 記憶なし（履歴への依存は考えない）。
- x は私的。
- 2 群で、各群は同じ大きさ。
- 合成パラメータ（実データでの検証はない）。
- 単独の逸脱だけを考える（共謀は考えない）。
- 逸脱はすべて観測されるという執行の仮定。
- first-best は参照値であって、上界ではない。
- D70 と test の差の要因は特定していない。

## 9. Conclusion（置き換え案の要点）

- 「quantified that headroom exactly」を、「bounded the realizable headroom to within 0.02 percentage points」に改める。
- 学習 mediator の結論（厚生だけを目的にすると執行を見落とす）は維持する。
- 「a mechanism that is both better and certifiable exists there」は、test 環境の事実として維持する。k/N への一般化はしない。

## 10. Reproducibility

- 追加分のコード、結果、宣言のパスを記す（`journal_revision/`）。
- 事後の解析であることを明記する。
- test は開封済みで、今回の追加では使っていない。
