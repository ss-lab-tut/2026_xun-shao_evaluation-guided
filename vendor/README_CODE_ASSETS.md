# コード資産一式（Claude Code へ渡す実体）

指示書 §3 が参照するコード資産の実体です。指示書は Claude.ai サンドボックスの
`/mnt/user-data/outputs/` を指していましたが、それは別環境のパスでした。この一式を
Claude Code の作業ディレクトリに展開して使ってください。

## 依存
- Python 3、numpy、scipy のみ（DL の step4 で torch を追加）
- `pip install numpy scipy`（scipy 未インストールとのことなので必須）
- 検証環境: numpy 2.4.4 / scipy 1.17.1（近いバージョンで可）

## 核心3ファイル（step2 の回帰テストの土台。これが「真実」）
- `synthesis.py` — 環境定義・厳密厚生・遵守価値・評価器本体。API の真実
- `structured.py` — `p_needed_local(nu,q,N)`（高速 p*）, `compliant_values`, `rule(...)`
- `four_arm.py` — 四腕 FIX/IND/UNI/ROT の厳密実装（arm_A/B/C/D）と generic 評価

## 動作確認済み（このマシンで実行し §2 の数値を再現）
    import four_arm as F
    F.arm_C(8,5)  -> W≈4.593, p*≈1.218   (UNI, N=8, k=5)
    F.arm_B(8,5)  -> W≈4.525, p*≈1.251   (IND)
    F.arm_D(8,5)  -> W≈4.520, p*≈1.317   (ROT)
    F.arm_A(8,6)  -> W≈4.173               (FIX 族内最良は k=6 付近。全 k を走査すること)
- step2 の残差突合（5e-5 / 1e-10 / 1e-12）は、これら実装に対して行う。
- **新規に書き直さないこと**。Claude Code の当初の判断（推測で書くと「再確認」でなく
  「別実装」になり §2 の数値と一致しても意味が担保されない）は正しい。この実体を使う。

## step5 の C2 再現に使える
- `c2_experiment.py` — 誤帰属実験（naive vs matched-control）。既存結果の再現確認用

## 作図の雛形
- `make_f2.py`, `make_all_figs.py`, `make_figure.py` — CJK フォント Noto Sans CJK JP 前提

## その他（前段階の派生。step2〜8 では基本使わないが参考として同梱）
- margin_grid / safety_margin / min_enforcement / three_tier / v3_state_dependent /
  stabilized_v2 / audit_stabilized / false_negative_decomp / factored_market /
  final_algorithm / toy_ce_transfer / verify_toy / synth_run / run_chunk /
  compliance_toy / riml_auto_margin
  （learned mediator の step4 は新規実装。上記は流用せず、核心3ファイルの API を叩く）

## パス注記
指示書・spec 中の `/mnt/user-data/outputs/` は無視し、この一式を置いた実ディレクトリを
基準にしてください。指示書の他の内容（step 手順・δ 判定・test 非開封・二変種など）は
すべて有効です。
