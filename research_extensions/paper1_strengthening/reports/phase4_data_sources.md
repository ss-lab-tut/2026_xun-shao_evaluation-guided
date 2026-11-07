# Phase 4：データの出典

作成 2026-11-06。

- 取得：`data_external/fetch_data.sh`（SHA-256 を `data_external/SHA256SUMS` で照合）
- 処理：`experiments/p4_data.py`
- 派生データ：`data_external/derived/`
- 生データ（`data_external/raw/`）はコミットしていない。

## 1. 採用したデータ

| 項目 | 家庭の PV 発電 | 電力価格 |
|---|---|---|
| 名称 | Ausgrid, *Solar home half-hour data*（2012-2013 Solar home electricity data v2） | AEMO, *Aggregated price and demand data*（NSW1） |
| 出典・発行者 | Ausgrid（シドニー周辺の配電事業者） | Australian Energy Market Operator |
| 期間 | 2012-07-01〜2013-06-30（365 日） | 同じ（2012-07〜2013-06 の 12 か月のファイル） |
| 地域 | Ausgrid の配電区域（シドニー・ニューカッスル・セントラルコースト。郵便番号つき） | NSW1（ニューサウスウェールズの地域参照価格） |
| 時間解像度 | 30 分（48 区間/日）。現地時間（EST/EDT。夏は夏時間） | 30 分の取引区間（NEM 時間 = AEST。夏時間なし） |
| 内容 | 300 世帯。総発電量（GG）、一般の消費量（GC）、制御負荷（CL）、設備容量（kWp）、郵便番号 | RRP（A$/MWh）、総需要（MW） |
| 欠損 | GG の行は 109,419/109,500（81 世帯・日が欠落、0.07%）。空の値 0、負の値 0。1 世帯（顧客 2）は 22% の日が欠落しているので除外し、299 世帯を使う | 17,520/17,520 区間がそろっている（欠損 0）。RRP は −59.3〜318.0 A$/MWh。負の区間は 1 |
| ライセンス | Creative Commons Attribution（Data.NSW の記載。Internet Archive の 2026-03-14 の取得で確認。版の番号は記載なし）。Ausgrid のページ自体にはライセンスの記載がない | AEMO の一般的な許可：「AEMO の資料を、正確で適切な帰属表示をすれば、目的を問わず使ってよい」（AEMO の Copyright permissions のページ。Internet Archive の 2026-09-23 の取得で確認。現行のページは 403 で取得できなかった） |
| 入手方法 | 公式の URL（`ausgrid.com.au/-/media/Documents/Data-to-share/Solar-home-electricity-data/...2012-to-30-June-2013.zip`）は **2026-11-06 に 404**。Data.NSW のデータセットも「Access denied」になっている。**Internet Archive の 2025-12-26 の取得**（公式の URL の保存版）から入手した。SHA-256 `6949ffee…1a11` | AEMO の公式の URL から直接入手した |
| 帰属表示 | Source: Ausgrid, Solar home electricity data (CC BY) | Source: AEMO, Aggregated price and demand data, NSW1 |

## 2. 注意すべき制約

1. **Ausgrid のデータは、公式の配布が取り下げられている。**
   - 現在は公式の URL から取得できず、Internet Archive の保存版に頼っている。
   - CC BY のもとで受け取った複製の利用は許されると考えるが、取り下げの理由は確認できていない。投稿の前に Ausgrid（sharinginformation@ausgrid.com.au）に確認することを勧める。
   - 生データは再配布せず、日次の派生データ（世帯 × 日の発電量 kWh/kWp）だけを保存した。派生データの公開も、上の確認の後にする。
2. **代表性。** Ausgrid によると、300 世帯は統計的に代表的な標本ではない。初年度の消費量と発電の両端の世帯を除外している。設備容量は平均 1.6〜1.8 kWp と小さい（2010 年ごろの導入）。
3. **蓄電池のデータはない。** 2012〜13 年の世帯は蓄電池を持たない。充電状態 $x$ はモデルの中の仮想の量で、実データにはない。
4. **時刻の違い。** PV は現地時間（夏時間あり）、価格は NEM 時間（夏時間なし）である。日次の写像（夕方の窓）では、夏の約 5 か月で 1 時間ずれる。日次の集計では影響は小さいと考えるが、検証はしていない。
5. **期間の特殊性。** 2012-07〜2014-06 はオーストラリアの炭素価格制度の期間で、卸売価格の水準に影響している。夕方の価格の変動は小さく、高い日と低い日の比は 1.29 しかない。
6. **市場の範囲。** RRP は卸売の地域価格である。2012〜13 年の家庭は卸売価格で売電していない（固定の買取制度）。この価格は、卸売価格に連動するアグリゲータの仮想の収入としてだけ解釈できる。

## 3. 検討して採用しなかったもの

| 候補 | 理由 |
|---|---|
| JEPX のスポット価格 | 同じ地域・期間の、世帯単位の公開 PV データを見つけられなかった。日本の価格と豪州の PV を組み合わせるとクロスマーケットになるので、主評価には使わない。今回は追加していない |
| Ausgrid の 2010〜12 年のファイル | 2012〜13 年のファイル（v2）が最も新しい。研究で多く使われる年度でもある。複数年の比較は今回の範囲外 |
| AEMO の 5 分の価格 | 日次の写像では 30 分の取引価格で十分である |

## 4. 再現の手順

```sh
cd research_extensions/paper1_strengthening/data_external
./fetch_data.sh                       # 取得、SHA-256 の照合、展開
cd ../experiments
python p4_data.py                     # 日次データ、仮定の監査（results/p4_data_audit.json）
python p4_stageA.py all               # Stage A（results/p4_stageA_all.json、p4_mechs_all.json）
python p4_stageB.py all               # Stage B（results/p4_stageB_all.json）
python p4_analyze.py                  # 集計（results/analysis_p4.json）
```

Python は `release/.venv`（numpy、scipy、mpmath）を使う。
