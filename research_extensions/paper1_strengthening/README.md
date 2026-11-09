# Paper 1：執行制約つきの設計と構造の理論（Phase 1〜3.7）と投稿候補原稿

2026 年 11 月 5〜7 日の研究の記録とコードです。現在の Paper 1 の投稿候補原稿は [`journal_candidate/`](journal_candidate/) にあります（未投稿）。学生向けの説明は [修士A](../../docs/tutorials/master_A.md)・[修士B](../../docs/tutorials/master_B.md) の教材にあります。

## 何が入っているか

| ディレクトリ | 内容 |
|---|---|
| `journal_candidate/` | **現在の投稿候補原稿**。本文は `tcns/body.tex` の 1 つで、出力は TCNS 版（`tcns/`）と Extended Version（`extended/`、完全な証明）の 2 つ。文献、数値・図の生成 |
| `src/` | 構造の閉形式（`enf.py`、`locus.py`）、Method 1・2（`design.py`）、Method 3 第 2 版（`design35.py`）と **第 3 版**（`design_v3.py`）、50 桁の評価器（`hp_eval.py`）、数値探索（`opt.py`）、実データの較正（`calib.py`）、マルコフ発電の評価器（`markov_eval.py`、Phase 4.2 で中止） |
| `experiments/` | 各段階のスクリプトと事前に固定した計画（`*_protocol.md`）。`results/` に結果 |
| `tests/` | Method 3 第 3 版の回帰テストと、定理 1 の閉形式のテスト |
| `theory/` | 研究記録としての証明（`proofs.md`）、反例（`counterexamples.md`）、適用範囲（`scope_phase36.md`）。査読用の完全な証明は Extended Version（`journal_candidate/extended/`） |
| `reports/` | 各段階の報告と監査（下の表） |
| `data_external/` | 実データの取得スクリプトと派生データ（Phase 4。生データは取得スクリプトで再取得し、ハッシュで照合） |

コードは `research/paper1/src/jr_core.py`（独立な評価器と実現可能性 LP）と `release/`（凍結した定数、手設計方式、保存済みのモデル）を使います。

## 段階と記録

研究の各段階の計画は、評価の前にコミットしてあります。結果が予測と違っても、記録はそのまま残しています。

| 段階 | 内容 | 主な記録 |
|---|---|---|
| Phase 1〜2 | 構造の分析、確認集合 C（開封前に予測を固定し一度開封） | `reports/frontier_structure.md`、`factor_analysis.md`、`confirm_c_results.md`、`revised_scientific_readiness.md` |
| Phase 3 | Method 1・2、確認集合 D（一度だけ評価、H1〜H7 が 8/8） | `experiments/phase3_protocol.md`、`reports/phase3_*.md` |
| Phase 3.5 | 拘束の軌跡の理論（定理 1 など）、Method 3、検証つきの処理（第 2 版）、乱数の反例探索 | `experiments/phase35_protocol.md`、`reports/phase35_*.md` |
| Phase 3.6 | 確認集合 E（26 環境、6 仮説を固定して一度だけ評価。H4 は E17 で不成立） | `experiments/phase36_protocol.md`、`reports/phase36_*.md` |
| Phase 4〜4.2 | 実データ（Ausgrid の太陽光、AEMO NSW1 の価格）。前提 A3 が成り立たず、保証は当てはまらない。4.2 は方針の変更で中止 | `experiments/phase4_protocol.md`、`reports/phase4_*.md`、`phase41_42_status.md` |
| 投稿候補原稿 | 原稿の作成と監査（コミット ee9d027 時点） | `reports/paper1_final_*.md`、`paper1_venue_scope_check.md` |
| Phase 3.7 | Method 3 第 3 版（前提の判定と、全候補の検証つきの退避）、完全な証明の補遺、文献と投稿規定の再確認 | `experiments/p37_method3_v3.py`、`reports/paper1_bib_venue_check_2026-11-07.md`、最上位の `reports/final_submission_readiness.md` |

**現在の評価** は [`reports/paper1_tcns_submission_audit.md`](reports/paper1_tcns_submission_audit.md)（TCNS 投稿候補の投稿前監査、2026-11-08）にあります。上の表の報告と、リポジトリ最上位の `reports/final_submission_readiness.md` は、それぞれの時点の記録です。

## テスト

```sh
release/.venv/bin/python -m pytest -q research_extensions/paper1_strengthening/tests   # 11 本、約 5 秒
```

## 守ること

- `experiments/results/` の既存の結果を上書きしない。新しい計算は新しいファイル名に書く。
- 確認集合 C・D・E は評価済みです。新しい実験の確認に使わず、失敗しても新しい確認集合を作り直して成功を探さない。
- `experiments/p36_evaluate.py` は、保存済みの結果があると実行を拒否します。
- `experiments/audit_c_before_opening.py` は、C を開封する前の監査を記録したスクリプトです。当時のパス（`journal_revision/`）を参照しているので、現在のツリーでは動きません（結果は `results/c_audit_before_opening.json`）。
