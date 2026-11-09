# release/ — 基盤のコード（評価器と保存済みモデル）

2026 年 7〜8 月の事前登録研究（旧研究）のコードのうち、**現在の Paper 1 の研究コード・教材・テストが使う部分だけ**を残したディレクトリです。旧研究の論文、実験スクリプト、事前登録、再現手順は、Git タグ `paper1-pre-cleanup-2026-11` に保存してあります（ルートの [README](../README.md) の Historical Research Archive）。

中身は書き換えません（現在の研究の数値は、この評価器と定数に依存しています）。

| 場所 | 内容 | 使っているもの |
|---|---|---|
| `src/synthesis.py` | モデルの定数（売値、劣化費用、割引因子など）と、利益・状態遷移 | `research/paper1/src/jr_core.py` を通じて、すべての研究コード |
| `src/evaluator.py`、`four_arm.py`、`structured.py` | 厳密評価器（異質な家庭、同質環境） | 例題 ex0・ex1・ex4、Experiment B、教材の図 |
| `src/design_class.py` | 四つの確率から $W$ と $p^{\ast}$ （`welfare_from_pi`） | 研究コードのテスト、例題 ex2・ex5、Experiment A |
| `src/environments.py`、`seal.py` | 環境の定義と、test の値への接触を拒む封印 | 上のすべて（`environments` が `seal` を読み込む） |
| `src/first_best.py` | 完全情報の参照方策 | `research/paper1/experiments/p0_4_first_best.py`、`design_class.py` |
| `src/deepsets.py` | Deep Sets の方式（評価だけ。学習はしない） | 例題 ex5、Experiment C |
| `src/regression.py`、`tests/` | 評価器の回帰テストと、封印のテスト（22 本） | 下の「テスト」 |
| `src/paths.py` | パス（`results/`・`figures/` は生成物で、Git の管理外） | `design_class.py` |
| `artifacts/` | 凍結した手設計の係数、学習済みモデル 2 つ（seed 10） | `research_extensions/paper1_strengthening/src/common.py`、例題 ex5、Experiment C |

## テスト

```bash
python -m venv .venv
.venv/bin/pip install -r ../research/paper1/requirements.txt   # この requirements.txt + sympy
.venv/bin/python -m pytest -q                                 # 22 passed
```

22 本はどちらも、現在の研究コードが使うモジュールのテストです（`test_evaluator.py`：評価器の回帰、`test_seal.py`：封印）。旧研究専用だったコード（`frontier.py`、`training.py`、`experiments/`）は main から外し、タグに残しています。
