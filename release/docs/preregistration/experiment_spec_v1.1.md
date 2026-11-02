# 事前実験仕様書（learned mediator study）
**凍結日: ____　凍結者: Xun Shao　status: 実装前に確定・以後変更は変更履歴に明記**

本仕様は learned mediator の評価を事前登録するものである。実装・デバッグ中に
損失・入力属性・比較対象・判定基準を変更しない。変更する場合は理由と日付を
変更履歴に残し、その旨を論文に開示する。

---

## 1. 学習器（learned mediator）の役割

- **目的**: exact evaluator の近似ではない。公開属性から、状態依存の実装可能な
  割当規則を生成すること。
- **入力**: 各 DER の公開属性（劣化費用 DEGR_i、発電確率 P_Y,i、容量など）と
  共通状態（価格レジーム z、共有信号 w、各 DER の発電実現 y_i）。
- **出力**: 各 DER の選択スコア s_i。
- **選択**: masked top-k（サイズ k 固定 / 容量制約を満たす）。学習に微分可能性が
  必要なら Gumbel-top-k、評価時は hard top-k。
- **禁止**: 非公開情報（私的な蓄電 x_i）と将来情報は入力に使わない。
- **アーキ**: 置換同変な Deep Sets 型　h_i = φ(x_i^pub), g = ρ(Σ_j h_j),
  s_i = ψ(h_i, g)。可変 N・置換同変を満たすこと（集約結合構造に対応）。
  generic と diagnosis-informed は**同一アーキで、入力属性の選択と帰納バイアスのみ
  が異なる**（規模・層数・hidden は揃え、差が診断の有無だけになるようにする）。
- **規模の固定**: 2〜4 層、hidden 64〜128。モデルを大きくしない——大規模化は
  「なぜ Deep Sets か」「なぜ RL と比較しないか」というスコープ外論争を招く。
  計算律速は Deep Sets の学習ではなく各候補を exact evaluator で繰り返し評価する
  部分であり、そこは CPU 並列が効く。GPU は 1 枚で十分。
- **exact evaluator の用途**: 訓練後の評価と認証にのみ使用。訓練の報酬/損失に
  厳密 welfare を教師として使ってよいが、test 環境の exact 値は最終評価まで開封しない。

## 2. 比較対象（すべて matched-marginal / Var(C)=0 で揃える）

固定の比較列（実験前に確定、結果を見て追加・強化しない）:
- FIX（固定部分集合）
- UNI（一様 k 部分集合）
- ROT（公開 2 値信号の回転）
- **手設計代表 = 属性加重方式 と 群別濃度方式 の両方を含め、その中の最良**
  - 属性加重: w_i ∝ exp(−β·DEGR_i) のサイズ k 非復元抽選、β は validation で
    厚生最大化する単一パラメータ探索のみ。test では β を触らない。
  - 群別濃度: 群ごとの売却台数 (k_L, k_H) を validation 上で全列挙して最良。
  - **手設計代表は「両者の validation 最良」を採る**。弱い手設計を噛ませて
    learned mediator を勝たせることをしない（honest null を弱めないため）。
- **generic Deep Sets**（診断なし）: 全公開属性を素朴に入力、first-best 診断からの
  帰納バイアスを与えない置換同変 Deep Sets
- **diagnosis-informed Deep Sets**（診断あり）: first-best 構造診断で特定した属性・
  構造（例: DEGR 優先、y 条件、集約結合に対応した ρ の形）を帰納バイアスとして
  組み込んだ置換同変 Deep Sets
- first-best upper bound（評価上限、実装方式ではない）

**寄与分解（階段状に読む）**: UNI → 手設計代表 → generic DL → diagnosis-informed DL
→ first-best の順に並べ、各段の増分を分離する。
- UNI → 手設計代表 = 手設計の効果
- 手設計代表 → diagnosis-informed = 学習の追加効果
- generic DL ↔ diagnosis-informed DL = **診断の効果（この論文の中心）**
- 各方式 → first-best = 情報レント（到達しきれない残差）
この分解により「DL を使ったから良い」でなく「exact identification で得た設計原理を
学習器に組み込んだから良い（evaluation-guided）」を実験的に分離して主張する。

## 3. 勝利条件と honest null 条件（δ を先に固定）

**実質的同等性の閾値**:
- welfare: δ_W = **+3%**（同質環境の相関装置価値 1.5% の物差しの倍。
  異質性の主張が意味を持つ下限として以前合意した値）。
- enforcement: p* の**悪化許容 = 相対 2% 以内 かつ 絶対差 0.005 以内**（δ_p、厳しい方を適用）を「非悪化」とする。

**勝利**（diagnosis-informed DL について、下記を全て満たす）:
1. 主判定 OOD 環境（§4）で、**手設計代表と generic DL の両方**を welfare で
   δ_W = 3% 以上、統計的に有意に上回る（generic を超えることが「診断の効果」の証拠）。
2. incentive violation / certificate failure を悪化させない（p* 増加が δ_p = 相対2%以内 かつ 絶対0.005以内）。
3. 複数の異質性設定・状態遷移設定で優位が安定して維持される。
4. 計算時間が実用範囲内（スケーラビリティ領域で運用可能）。

**honest null**（下記のいずれか）:
- diagnosis-informed の主判定 OOD 平均 welfare 差が、手設計代表または generic DL に
  対して δ_W = 3% 未満（実質的同等）。特に **generic ≈ diagnosis-informed** なら
  「診断の追加価値は小さい」という null。
- 一部環境でのみ勝ち、主判定 OOD 全体では安定しない。
- welfare 向上と引き換えに認証指標（p*・violation）が δ_p（相対2% かつ 絶対0.005）を超えて悪化する。

（単なる p>0.05 を null としない。実質的同等性 δ_W で判定する。）

## 4. データ分割（環境パラメータ単位。軌跡のランダム分割はしない）

- **訓練環境 / validation 環境 / 完全未見 test 環境** を、環境パラメータ単位で分割。
- **主判定 OOD（勝敗に算入）= 同一の問題構造を保った外挿**:
  - 未見の DER 数 N
  - 未見の k/N
  - 異質性「強度」の範囲外（同じ型のまま強度を外挿）
  - 公開属性分布の尺度・分散・混合比の変更
  - 価格遷移確率の変更
  - 上記の複数パラメータの同時変更
  ここで §3 の勝利条件を判定する。問いは「同じ協調問題クラスの中で、未見の規模・
  強度・分布に対し learned mediator が手設計を上回る実用的価値を持つか」。
- **副次判定 OOD（勝敗に算入しない・限界と転移可能性の評価）= 生成構造そのものの変更**:
  - 費用異質性 → 発電率異質性 への変更
  - 単峰分布 → 群構造・混合分布 への変更
  - 属性独立 → 属性相関 への変更
  - 価格レジーム構造の変更
  - 理由: 型変更まで主判定に入れると、問いが「未知の生成機構への分布外汎化」に
    変わり、本論文の中心（evaluation-guided design）でなく domain generalization の
    課題になる。主張を不必要に膨らませないため、副次に置き限界として正直に報告する。

## 5. 二つの出口（実験前に両方の中心命題を確定）

**diagnosis-informed DL が明確に勝つ場合**（手設計と generic DL の両方を超える）:
> Exact identification yields design principles that, when embedded into a learned
> mediator, improve coordination beyond both fixed hand-designed rules and a
> diagnosis-agnostic learner — the gain comes from the identified principles, not
> from learning capacity per se.

**honest null の場合**:
> Exact identification reveals a low-dimensional design structure already captured
> by an interpretable attribute-weighted mechanism; neither a diagnosis-agnostic
> nor a diagnosis-informed learner adds material value. The evaluator itself
> explains why additional learning is unnecessary here.

honest null でも弱くない。「なぜ複雑な学習が不要なのかを exact evaluator で示した」
という明確な知見になる。

## 6. 実装順序（この順で進め、test は最終評価の一回だけ開封）

1. 本仕様の凍結（本ファイル）
2. exact evaluator の回帰テスト（既存の 4 規則突合・閉形式突合）
3. 手設計方式と first-best の全評価（validation で手設計代表を確定）
4. learned mediator 実装（訓練 + validation のみ、test 非開封）
5. 未見 test 環境での勝利／honest-null 判定（**test 開封は一回だけ**）
6. アブレーション: **主対比 = generic DL vs diagnosis-informed DL（診断の効果の分離）**。
   加えて入力属性の寄与、アーキの寄与（Deep Sets vs 素朴 MLP を N 固定で）
7. スケーリング実験（厳密認証領域 / スケーラビリティ領域の二分）
8. 最終図表生成

**運用の縛り**: test 環境は実装・デバッグ中に一切触れない。デバッグは訓練+validation のみ。
test は step 5 の最終評価で一度だけ開封し、その結果で §3・§5 の分岐を確定する。

---
（この仕様は前回までの合意——公開情報のみ・集約結合クラス・matched control・
二領域評価（exact-certified / scalability）——と整合。矛盾が出たら本仕様を優先し、
理由を変更履歴に残す。）

---

## Version History

    v0.x  Internal drafting only. Not considered preregistered.
    v1.0  Frozen before implementation. Governs all reported experiments.
    v1.1  Procedural clarification only (step 4 split into 4a diagnostic
          quantification / 4b learning); no change to comparisons,
          thresholds, or test protocol. Dated before step-4 execution.

The comparison set (§2), the decision thresholds δ_W and δ_p (§3), the data split and
the test protocol (§4) are unchanged from v1.0.
