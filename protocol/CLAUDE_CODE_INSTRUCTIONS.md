# Claude Code への実験指示書（背景ゼロから読める完全版）

あなた（Claude Code）はこの研究の議論に参加していません。この文書だけで実験を
遂行できるよう、背景・確定事項・コード資産・タスク・厳守事項を最初から書きます。
**最上位の拘束は同ディレクトリの `experiment_spec.md`（凍結済み事前仕様）です。**
本指示書と spec が矛盾したら spec を優先し、理由を変更履歴に残してください。

---

## 0. 研究の全体像（何をやっているか）

N 個の分散エネルギー資源（DER, 蓄電池付き太陽光の家庭）が、共通系統で電力を売買
する。各期、各 DER は SELL / HOLD を選ぶ。売り手が多いと (i) 価格が下がり
(ii) 系統混雑費用が出る。各 DER の損得は「今期の総売却台数 C（集約量）」に依存する。

運営者（mediator）が各 DER に私的推薦（売れ/待て）を出す。強制はできず、逸脱には
違約金 p を科す。研究の問いは二つ：
- ある協調方式は、社会厚生 W をどれだけ上げるか
- その方式を維持するのに必要な最小違約金 p*（execution certificate）はいくらか

**この研究の中心命題**（論文タイトル: *Evaluation-Guided Design of Coordination
Mechanisms for Distributed Energy Resources*）:
> 厳密な識別（exact identification）は協調方式を「評価」するだけでなく、良い設計の
> 原理を明らかにし、それを実装可能な機構へ体系的に変換する。

流れ: **Exact Evaluation → Identification → Design Principles → Implementable
Mechanism → Exact Certification**。あなたが今から回すのは、この流れの実験的検証、
特に最後の「learned mediator（学習型設計器）が手設計を超えるか」の事前登録実験です。

## 1. 環境モデル（コードで既に定義済み。`synthesis.py` が真実）

- 価格レジーム z ∈ {0=低,1=高}、外生 2 状態マルコフ連鎖（遷移 `S.PZ`、定常で高値≈36%）
- 各 DER: 蓄電 x_i ∈ {0,1}（**私的情報**）、発電ショック y_i（毎期 i.i.d.、`S.PY`、公開・計量値）
- 行動 a_i ∈ {HOLD, SELL}（`S.HOLD, S.SELL`）
- SELL→蓄電は空(0)、HOLD かつ y=1→充電(1)（`S.next_x`）
- 報酬: `S.base_reward(a,x,z,C,N)`、混雑課金 `S.charge(C,N)`（予算均衡: 課金総額=混雑総額 → W=私的報酬総和）
- 割引 `S.GAMMA_D`（=0.95）。パラメータ既定値は synthesis.py 冒頭に一元管理。
  異質化はここを DER 別にする（§4 参照）。**書き換えたら同一スクリプト内で復元。**

## 2. 確定済みの結論（これらは再発見でなく再確認の対象。数値が合うことを確かめる）

四腕（`four_arm.py`、arm_A/B/C/D または内部の generic 評価）:
- FIX（固定 k 部分集合）/ IND（独立 Bern(k/N)）/ UNI（一様 k 部分集合）/ ROT（公開2値回転）
- 全て「高値 z=1 で期待 k 台売る」よう周辺確率を揃える（matched-marginal）
- 既知の族内最良（N=8）: FIX 4.173 / IND 4.525(p*1.251) / UNI 4.593(p*1.218) / ROT 4.532(p*1.371)
- N=16: FIX 8.345 / IND 9.118 / UNI 9.187 / ROT 9.070
- **UNI が両目的（W大・p*小）で IND を全 k で支配**
- 閉形式: W_UNI − W_IND = P(z=1)(γ+2κ)q(1−q)（残差 1e-15 水準で一致するはず）
- first-best（完全情報上限, 交換可能縮約DP）: N=8 5.305 / N=16 10.648。UNI は約 86.5%
- k=N/2 で ROT ≡ UNI（厳密一致、差 1e-13 水準）
- C2 誤帰属実験（`c2_experiment.py`）: matched-control なしの素朴設計者は装置価値を
  N=8で5.3倍・N=16で10.6倍に過大評価し ROT を選ぶ。正しくは UNI が最良で ROT は劣位。

**新規性の置き場所（重要・実装の解釈に効く）**: 四腕は「新方式の提案」ではなく
「効果を識別するための対照群」。UNI 等は文献に近縁概念がある既存/自然な方式。
主張するのは識別と evaluation-guided design であって、方式の新しさではない。

## 3. コード資産（`/mnt/user-data/outputs/` と作業ディレクトリにコピー済み）

| ファイル | 中身 | 用途 |
|---|---|---|
| `synthesis.py` | 環境定義・厳密厚生・遵守価値・評価器本体 | 全ての土台。API の真実 |
| `structured.py` | `p_needed_local(nu,q,N)`（高速 p*）, `compliant_values`, `rule(...)` | 証明書計算 |
| `four_arm.py` | 四腕の厳密実装と分解 | 回帰テストの主対象 |
| `c2_experiment.py` | 誤帰属実験 | 既存結果の再現確認に使える |
| `make_f2.py`, `make_all_figs.py` | 図生成 | 作図の雛形 |

主要 API（署名は実ファイルで確認すること）:
- `structured.p_needed_local(nu, q, N)` → p*（評価のみなら 0.01 秒未満）
- `synthesis` の厚生計算関数（`four_arm.py` の generic 評価が呼ぶ）
- `S.base_reward, S.charge, S.next_x, S.PZ, S.PY, S.GAMMA_D, S.HOLD, S.SELL`

## 4. これからやること（`experiment_spec.md` §6 の実装順序。step2 から）

**step2 — exact evaluator の回帰テスト（最初に必ず通す）**
- 代表 4 規則の p* を、一段逸脱（`p_needed_local`）と DP 二分探索で突合、**残差 5e-5 以下**
  （規則例: 全員HOLD≈2.1047 / 上位5が高値SELL≈1.8391 / 全員高値SELL≈0.4362 / 上位3常時≈2.1366, N=8）
- 閉形式突合: W_UNI−W_IND と P(z=1)(γ+2κ)q(1−q) が **残差 1e-10 以下**
- k=N/2 で ROT と UNI の W・p* が **差 1e-12 以下**
- 予算均衡 assert（課金総額=混雑総額）
- これらが通らなければ以降に進まず報告すること。

**step3 — 手設計方式と first-best の全評価（validation で手設計代表を確定）**
- FIX/IND/UNI/ROT を N∈{8,16}、k を全域で評価し §2 の数値を再現
- 異質環境（§4 の異質化）を導入: まず劣化費用 DEGR_i と発電確率 P_Y,i を DER 別に。
  異質性の型・強度・分布は spec の訓練/validation 範囲に従う
- **手設計代表 = 属性加重方式（w_i∝exp(−β·DEGR_i) のサイズk非復元抽選）と
  群別濃度方式（群ごと売却台数 (k_L,k_H) 全列挙）の、validation 最良**。
  β と (k_L,k_H) は validation でのみ調整、test では触らない。弱い手設計を噛ませない。
- first-best は交換可能縮約 DP（異質時は群単位縮約、`experiment_spec.md` と修士A編9章の方法）

**step4 — learned mediator 実装：generic と diagnosis-informed の二つ（訓練+validation のみ、test 非開封）**
- 置換同変 Deep Sets: `h_i=φ(x_i^pub), g=ρ(Σ_j h_j), s_i=ψ(h_i,g)`
- **二つの変種を同一アーキ・同一規模で作る**（差が診断の有無だけになるように）:
  1. **generic Deep Sets**（診断なし）: 全公開属性を素朴に入力、帰納バイアスなし
  2. **diagnosis-informed Deep Sets**（診断あり）: first-best 構造診断で特定した属性・
     構造（DEGR 優先、y 条件、集約結合に対応した ρ の形など）を帰納バイアスに組み込む
- 入力 = **公開属性のみ**（DEGR_i, P_Y,i, 容量など）+ 共通状態（z, w, y_i）。
  **私的な蓄電 x_i と将来情報は入力禁止**
- 出力 = スコア s_i → **masked top-k**（サイズk/容量制約）。学習に微分可能性が要れば
  Gumbel-top-k、評価時は hard top-k
- **規模を固定**: 2〜4層、hidden 64〜128、学習 seed 10。モデルを大きくしない
  （大規模化は「なぜ Deep Sets か」「なぜ RL と比較しないか」のスコープ外論争を招く）
- **計算律速は Deep Sets の学習でなく、各候補を exact evaluator で繰り返し評価する部分**。
  そこは CPU 並列が効く。GPU は 1 枚で十分（使用率が上がらなくても正常）
- 訓練の教師/報酬に厳密 welfare を使ってよい（exact evaluator を錨に）。
  ただし **test 環境の exact 値は step5 まで開封しない**
- PyTorch。アーキ・損失・入力属性は spec 凍結、結果を見て変えない

**step5 — 未見 test 環境での判定（test 開封は一回だけ。ここで必ず一度止まる）**
- **開封前に人間（Xun）の確認を取る**。訓練/validation で仕様通り固まったかを確認してから開封
- 主判定 OOD（§spec 4: 未見N・k/N・強度外挿・属性分布変更・価格遷移変更・複数同時）で判定
- 勝利条件（diagnosis-informed について全充足）: **手設計代表と generic DL の両方**を
  W で **δ_W=3% 以上**有意に上回る（generic を超えることが「診断の効果」の証拠）/
  p* 悪化が **δ_p（相対2% かつ 絶対0.005）以内** / 複数設定で安定 / 計算時間が実用範囲
- honest null: diagnosis-informed が手設計代表または generic DL に対し W 差 δ_W=3% 未満
  （特に generic ≈ diagnosis-informed なら「診断の追加価値は小さい」null）/
  一部でのみ勝ち不安定 / 認証指標が δ_p 超悪化
- **勝つように設計を調整しない**。δ で機械的に判定する
- 副次 OOD（型変更: 費用→発電率、単峰→混合、独立→相関、レジーム構造変更）は
  **勝敗に算入せず**、限界・転移可能性として報告

**step6 — アブレーション**: **主対比 = generic DL vs diagnosis-informed DL（診断の効果の分離）**。
加えて入力属性の寄与、アーキ（Deep Sets vs 素朴 MLP で N 固定）の寄与。
最終図は UNI → 手設計代表 → generic DL → diagnosis-informed DL → first-best を
**階段状**に並べ、各段の増分（手設計の効果 / 学習の追加効果 / **診断の効果** / 情報レント）
を一目で読めるようにする

**step7 — スケーリング実験（二領域を厳密に分離）**
- 厳密認証領域: evaluator が回る規模で W差・violation・first-best回収率・誤選択率を厳密認証
- スケーラビリティ領域: 厳密が困難な規模で計算時間・実行可能性・運用性能。
  **「大規模でも厳密に正しい」とは書かない**。正しさは認証領域のみ

**step8 — 最終図表生成**: (W, p*) は必ず対で提示。腕名 FIX/IND/UNI/ROT 固定。
CJK フォントは Noto Sans CJK JP（`make_all_figs.py` 参照）

## 5. 厳守事項（査読耐性と誠実性の生命線）

1. **`experiment_spec.md` を逸脱しない**。損失・入力・比較対象・判定基準を結果を見て変えない
2. **test 環境は step5 まで一切触れない**。デバッグは訓練+validation のみ。開封は一回、人間確認後
3. **手設計代表を弱くしない**（属性加重と群別濃度の validation 最良を使う）
4. **判定は δ で機械的に**（δ_W=3%, δ_p=相対2%かつ絶対0.005）。単なる p>0.05 を null としない
5. **honest null は有効な結果**。learned mediator が勝たなくても失敗ではない。その場合の
   中心命題は「exact identification が低次元の設計構造を明らかにし、それは解釈可能な
   属性加重機構で既に捉えられる。追加の学習の価値は小さい」（spec §5）
5b. **主張は「DL が良い」でなく「診断が効いた」**。だから generic DL と
   diagnosis-informed DL を必ず両方作り、両者の差で「診断の効果」を分離する。
   generic を作らず diagnosis-informed だけ回すのは禁止——それでは
   「DL を使ったから良い」という弱い主張にしかならず、この論文の中心命題を示せない
6. **乱数を使う実験（DL）はシードを固定・記録**。exact 側は乱数なし（シード不要）
7. 各 step 完了ごとに結果を報告。step5 開封前は必ず停止して確認を取る
8. パラメータは synthesis.py に一元管理、異質化の書き換えは同一スクリプト内で復元
9. 撤回した結果も消さず deprecated_ を付けて残し、理由をノートに書く

## 6. 進め方

step2 から順に。step2 が通ったら step3、と直列に進め、各 step の結果を報告する。
step5（test 開封）の直前で必ず一度停止し、人間の go サインを待つこと。
実験結果（勝利 / honest null）が確定したら、それに応じて論文本文の最終稿へ進む
（本文の主張構造は両出口とも spec §5 に用意済み）。
