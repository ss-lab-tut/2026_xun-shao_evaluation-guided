# リポジトリの最終整理（2026-11-07）

研究ブランチ `paper1-scientific-strengthening-2026-11` で行った整理の記録です。作業の前に `origin/main`（PR #1〜#3 を含む f677c36）をこのブランチにマージしました（衝突なし）。push・PR・main へのマージはしていません。

## 1. 分類の結果

| 分類 | 対象 | 判断の根拠 |
|---|---|---|
| **PROTECT** | `manuscript/`、`results/`、`code_as_run/`、`protocol/`、`provenance/` | 凍結ハッシュ表（54 ファイル）の対象と、その記録。変更なし。照合は 54/54 |
| **PROTECT** | `release/` | 事前登録研究の引用用の成果物（独自の Git 履歴）。変更なし |
| **PROTECT** | `research_extensions/paper1_strengthening/experiments/`（計画・結果）、`theory/`、`reports/phase*`、`data_external/` | 事前登録の記録、C・D・E の開封前後の記録、失敗した仮説と反例、Phase 4 の実データ分析、原稿の数値の根拠。既存の結果ファイルは 1 つも上書きしていない |
| **PROTECT** | `research/paper1/`（コード・入力・結果・テスト） | Experiment A・B・C の再現用コードと一次結果。コードは変更なし |
| **KEEP** | `vendor/`（受け取ったコード資産の原本と README）、`thesis_inoue/`、`thesis_takekawa/` | 原本の資産、各学生の作業場所 |
| **UPDATE** | `README.md`、`docs/tutorials/`（教材 2 冊の Markdown・Word・PDF、README、更新記録、リンク検査）、`research/paper1/README.md`、`journal_candidate/`（原稿、README） | 現行文書を最新の研究に合わせた |
| **新規** | `research_extensions/paper1_strengthening/README.md`、`src/design_v3.py`、`experiments/p37_method3_v3.py` と結果、`tests/`、`journal_candidate/supplement.tex`・`.pdf`、`docs/tutorials/examples/ex7_method3.py`、`figures/locus_two_regimes.png`、この `reports/` | |
| **移動（内容は不変）** | `journal_revision/reports/`（14 件）→ `research/paper1/reports/`、`journal_revision/docs/` の 4 件 → `research/paper1/docs/`、`journal_revision/figures/exp_b_frontier.png` → `research/paper1/reports/figures/` | 2026 年 11 月前半の監査・計画の一次記録。消さずに、同じ時期のコードと結果の隣に置いた |
| **DELETE** | 下の §2 | 重複、または最新版で置き換えた旧文書 |
| **REVIEW** | §5 | 判断の根拠が足りないもの |

## 2. 削除したもの

| 削除したもの | 件数 | 理由 |
|---|---|---|
| `journal_revision/src/`（jr_core・jr_bounds・jr_sim） | 3 | `research/paper1/src/` と同一（jr_core は release へのパスの 1 行だけ違う）。研究コードの参照先を `research/paper1/src/` に変えた |
| `journal_revision/experiments/` | 13 | `research/paper1/experiments/` と、パスの書き換えだけが違う写し（`research/paper1/README.md` に変更点の記録あり） |
| `journal_revision/results/` | 22 | `research/paper1/results/` とバイト単位で同一（`diff -r` で確認） |
| `journal_revision/vendor_release/` | 16 | `release/src/` と `release/artifacts/` とバイト単位で同一。研究コードの参照先を `release/` に変えた |
| `journal_revision/submission_candidate/` | 17 | 2026-11-05 の旧投稿候補原稿とその生成ツール。現在の投稿候補原稿 `journal_candidate/` で置き換えた。凍結対象ではなく、他の現行ファイルから参照されていない。証明は新しい補遺に完全な形で入れた |
| `journal_revision/docs/00_execution_declaration.md` | 1 | `research/paper1/docs/execution_declaration.md` とバイト単位で同一 |
| `journal_revision/README.md`、`.gitignore` | 2 | ディレクトリの廃止に伴う |
| `journal_candidate/build.log` | 1 | LaTeX の生成物（`.gitignore` を追加） |

合計 75 ファイル。どれも Git の履歴（f677c36 以前、ee9d027）から取り出せます。削除の前後で、研究コードのテスト（研究コード 12 本、Method 3 第 3 版 8 本）と、保存済みの結果との一致（Method 3 第 2 版を同じ環境で再計算して差 0）を確かめました。

**正式な現行版は次の 1 つずつです。**

- 投稿候補原稿：`research_extensions/paper1_strengthening/journal_candidate/main.tex`（と補遺 `supplement.tex`）
- 修士A の教材：`docs/tutorials/master_A.md`（Word・PDF はここから生成）
- 修士B の教材：`docs/tutorials/master_B.md`（同上）

`manuscript/` の 6 ページの原稿は、凍結した事前登録研究の記録で、編集の対象ではありません。

## 3. 更新したファイルと、正した古い説明

| ファイル | 変えたこと |
|---|---|
| `README.md` | 古い状態（IEEE Trans. Smart Grid・単著・SUBMISSION PENDING・6 ページの原稿が現行）を削除。研究目的、成果、現行の原稿・教材・コードの場所、再現、記録、投稿状況（投稿候補・未投稿）を書いた |
| `docs/tutorials/master_A.md` | 執行制約の構造、定理 1、証明の読み方、数値検証の方法、Phase 3〜3.7 の結果、新しい原稿の対応表を追加。未 push のブランチを参照する記述を削除。旧原稿の「Corollary 1」の呼び方を整理 |
| `docs/tutorials/master_B.md` | 群間の余裕、拘束範囲 B、均衡配分と最適配分（図と数値例）、B が空の場合と Method 3、構成と検証（第 3 版）、合成の環境での評価（E、E17、実データの限界）を追加。Deep Sets を研究の経緯（第 13 章）に移した |
| `docs/tutorials/README.md`、`UPDATE_NOTES_2026-11.md`、`check_links.py` | 例題 8 本、図、出典、リンク検査の対象 |
| `research/paper1/README.md` | 「投稿候補原稿と報告書は未 push のブランチにある」という記述を、移した記録の一覧に置き換えた |
| `journal_candidate/README.md` | 現行の原稿が 1 つであること、状態（未投稿）、補遺、組み立て |
| `research_extensions/paper1_strengthening/src/enf.py`、`common.py` | 参照先を `journal_revision/` から `research/paper1/src/` と `release/artifacts/` に変更（内容は同一。再計算で一致を確認） |
| `reports/paper1_final_*.md`（4 件） | 冒頭に「ee9d027 時点の記録」と現在の評価の場所を追記。本文は変更なし |

全文検索で、現行文書（README、教材、各 README）に次が残っていないことを確かめました：論文 2 本の計画、旧修士の研究計画、0.6460 → 0.5732 の比較、 $U$ ・ $U_c$ を厳密な上限とする説明、first-best を上界とする説明、未 push のブランチへの案内、古い投稿先の断定。残っているのは、教材の中で「古い名前が残っているので注意」と説明している箇所（`release/` の `ceiling_U` の docstring など）と、更新記録の「以前の説明」の列だけです。

## 4. 残した過去の一次研究記録

- `research/paper1/reports/`、`research/paper1/docs/`：2026 年 11 月前半の監査、Experiment A・B・C の報告、当時の計画（実施済み）。文書の中のパスは当時の配置を指します。
- `research_extensions/paper1_strengthening/reports/`：Phase 1〜4.2 の報告と、ee9d027 時点の原稿の監査。`experiments/*_protocol.md` と `results/c_*`・`p3_d_*`・`p36_*`：事前に固定した計画と、一度だけの評価の記録。
- `theory/counterexamples.md`、`reports/phase36_confirmation_results.md`：失敗した仮説（H4）と反例。
- `reports/phase4_*.md`、`phase41_42_status.md`、`data_external/`：実データの分析（取得スクリプトとハッシュ）。

## 5. 要確認（REVIEW）

| 項目 | 状況 |
|---|---|
| `release/.DS_Store` | macOS の不要ファイルが `release/` で追跡されている。`release/` は独自の履歴を持つ引用用の成果物なので、ここでは消さなかった。release 側の次の版で消すかを判断してほしい |
| `experiments/audit_c_before_opening.py` | C の開封前の監査の記録。当時のパス（`journal_revision/`）を参照するので、現在のツリーでは動かない。記録として残した（README に明記） |
| `journal_candidate/tab_gamma.tex` | 生成されるが本文では使っていない表。生成スクリプトとの整合のため残した |
| `references.bib` の未引用 11 件 | 60 件のうち本文で引用しているのは 49 件。未引用の項目は参考文献表に出ない。投稿前に削るか、引用するかを決める |
| ローカルのブランチとワークツリー | `journal-strengthening-2026-11`、`repository-cleanup-2026-11`、`research-code-paper1-2026-11`、`tutorial-update-2026-11` と 3 つのワークツリーが残っている。後の 3 つは PR #1〜#3 で main にマージ済み。削除は人の判断に任せた |
