"""Writes reports/manuscript_number_trace.md: Claim -> Figure/Table -> Result file -> Generating code.

Generated part: every \\num... macro used in main.tex, with the section (or float) where it is
used, its value, and its source as recorded by build_numbers.py.
Hand-maintained part (FROZEN below): numbers quoted unchanged from the frozen pre-registered
manuscript (clone main, manuscript/main.tex), with their original location.
"""
import json
import pathlib
import re

SC = pathlib.Path(__file__).resolve().parents[1]
JR = SC.parent
tex = (SC / "main.tex").read_text()
nums = {d["macro"]: (k, d) for k, d in json.load(open(SC / "numbers.json")).items()}

# map each macro use to the enclosing section/float label
marks = [(m.start(), m.group(0)) for m in re.finditer(
    r"\\(?:sub)*section\*?\{[^}]*\}|\\caption\{|\\begin\{abstract\}|\\appendices", tex)]


def where(pos):
    lab = "front matter"
    for p, s in marks:
        if p > pos:
            break
        lab = s
    lab = re.sub(r"\\(sub)*section\*?\{", "", lab).rstrip("}")
    lab = {"\\caption{": "figure/table caption", "\\begin{abstract}": "Abstract"}.get(lab, lab)
    return lab


FIG = {"\\numrepCap": "Table IV", "\\numrepUniW": "Table IV"}
uses = {}
for m in re.finditer(r"\\num[A-Za-z]+", tex):
    uses.setdefault(m.group(0), set()).add(where(m.start()))
for mac in list(uses):
    if mac.startswith("\\numrep"):
        uses[mac].add("Table IV")

CODE = {
    "results/p0_": "experiments/p0_*.py",
    "exp_b_": "experiments/exp_b_frontier.py, exp_b_merge.py, exp_b_verify_constructions.py",
    "exp_c": "experiments/exp_c_ablation.py",
    "exp_a": "experiments/exp_a_mc.py",
    "mc_W": "experiments/exp_a_mc.py", "mc_p": "experiments/exp_a_mc.py", "t_exact": "experiments/exp_a_mc.py",
    "Uc ": "experiments/exp_a_mc.py", "hand decision": "experiments/exp_a_mc.py",
    "sc_bnb": "submission_candidate/tools/audit_bnb_incumbents.py",
    "phase05": "paper2_self_enforcing_ce/audit/phase05 (existing LP audit; re-checked with src/jr_core.py)",
    "p0_": "experiments/p0_*.py", "attr_": "experiments/exp_c_ablation.py", "y_only": "experiments/exp_c_ablation.py",
    "generic": "experiments/exp_c_ablation.py", "diagnosis": "experiments/exp_c_ablation.py",
}


def code_for(src):
    for k, v in CODE.items():
        if k in src:
            return v
    return "experiments/exp_b_frontier.py (via exp_b_merged.json)"


L = ["# 原稿の数値の追跡表（manuscript number trace）", "",
     "生成：`submission_candidate/tools/write_trace.py`（`numbers.json` と `main.tex` から自動生成）。",
     "",
     "- **生成部**：本文の数値のうち、マクロ `\\num...` で書いたものは、`tools/build_numbers.py` が結果ファイルから計算した値である。手で写していない。",
     "- **凍結部**：事前登録の研究の数値（test の判定、予測、学習の結果など）は、凍結済みの原稿から変えずに引用した。§2 に一覧を示す。",
     "- **図**：`figures/make_figures.py` が結果ファイルだけから描いた（Fig. 1 ← `exp_b_merged.json` と `exp_c.json`、Fig. 2 ← `exp_c.json`、Fig. 3 ← `exp_a.json`）。",
     "- **表**：Table III（`tab_frontier.tex`）は `build_numbers.py` が `exp_b_merged.json` から生成した。Table IV はマクロで書いた。Table I・II は凍結部である。",
     "", "## 1. 生成部（Claim → 使用箇所 → 結果ファイル → 生成コード）", "",
     "| マクロ | 値 | 使用箇所 | 結果ファイル・定義 | 生成コード |", "|---|---|---|---|---|"]
PREFIX = [("rep", "results/exp_c.json", "experiments/exp_c_ablation.py"),
          ("cap", "results/exp_b_merged.json", "experiments/exp_b_frontier.py, exp_b_merge.py"),
          ("lost", "results/exp_b_merged.json", "experiments/exp_b_frontier.py, exp_b_merge.py"),
          ("a", "results/exp_a.json", "experiments/exp_a_mc.py"),
          ("bIncN", "results/sc_bnb_incumbent_audit.json", "submission_candidate/tools/audit_bnb_incumbents.py"),
          ("bExactK", "results/exp_b_constructions_verified.json", "experiments/exp_b_verify_constructions.py"),
          ("bPiErr", "results/exp_b_constructions_verified.json", "experiments/exp_b_verify_constructions.py"),
          ("b", "results/exp_b_merged.json (+ sc_bnb_incumbent_audit.json for achieved values)",
           "experiments/exp_b_frontier.py, exp_b_merge.py"),
          ("c", "results/exp_c.json", "experiments/exp_c_ablation.py"),
          ("t", "paper2_self_enforcing_ce/audit/phase05/out/p1_realizability.json (re-checked with src/jr_core.py LP)",
           "existing audit; re-check in this session"),
          ("rel", "results/p0_1.json", "experiments/p0_1_reduction_and_realizability.py"),
          ("jc", "results/p0_1.json", "experiments/p0_1_reduction_and_realizability.py"),
          ("cex", "results/p0_1.json", "experiments/p0_1_reduction_and_realizability.py"),
          ("border", "results/p0_1.json, p0_1b_border_balance.json", "experiments/p0_1*.py"),
          ("jump", "results/p0_2b_p0_5.json", "experiments/p0_2b_face_sweep_and_p0_5.py"),
          ("stored", "results/p0_2_boundary.json", "experiments/p0_2_boundary.py"),
          ("cv", "results/p0_2b_p0_5.json", "experiments/p0_2b_face_sweep_and_p0_5.py"),
          ("fb", "results/p0_4_first_best.json", "experiments/p0_4_first_best.py")]


def origin(key):
    for pre, f, c in PREFIX:
        if key.startswith(pre) and not (pre in ("a", "b", "c") and key[:3] in ("cap",)):
            return f, c
    return "?", "?"


prev = ""
for mac in sorted(uses, key=lambda x: x.lower()):
    if mac not in nums:
        continue
    key, d = nums[mac]
    f, c = origin(key)
    src = d["source"]
    src = src.replace("|", "\\|")
    val = d["value"].replace("\\times10^{", "×10^").replace("}", "")
    L.append(f"| `{mac}` | {val} | {'; '.join(sorted(uses[mac]))} | `{f}`: {src} | {c} |")
unused = sorted(set(nums) - set(uses))
L += ["", f"`numbers.json` にあるが本文で使っていないマクロ：{', '.join('`'+u+'`' for u in unused) or 'なし'}。", ""]
L += ["## 2. 凍結部（事前登録の研究から変えずに引用した数値）", "",
      "出典は、clone の `main` ブランチ（dffd2ab）の `manuscript/main.tex`（sha 7f007350…）。凍結済みの数値の元の結果ファイルは、同じリポジトリの `results/`（`results_step4a*.json`、`results_step4b*.json`、`results_step5.json`）にある。",
      "", "| 新原稿の箇所 | 数値 | 凍結原稿の箇所 |", "|---|---|---|",
      "| §V | β* = 1.0、quota 0.55、+0.009%、99.9986% | §V-A（l.292–297） |",
      "| §V | 集中で −8%（N = 10、β → ∞） | §V-A（l.299–303） |",
      "| §V | 低価格の売却枠：6/8 で 0 が最適、最大 +0.009% | §V-B（l.313–316） |",
      "| §V | 17,217 パラメータ、seed 10、6 seed × 2 予算 | §VI-A・B（l.357、374） |",
      "| §V | 診断つき 99.49% of U、+1.88〜+2.34%、generic 94.86%、−4.10〜+0.62% | §VI-C（l.374–377） |",
      "| §VI-B、Table I | 0 of 8、26 倍、表の全数値 | §VI-D（l.389–415） |",
      "| §VI-B | generic の test：−6.27〜−4.57% | §VI-C（l.384–385） |",
      "| §VI-C、Table II | 6 予測、+3.13〜+3.46%、表の全数値 | §VI-E、Table（l.430–455、538–543） |",
      "| §IV-G | DP 二分探索との一致 2.7×10^-15 | §IV-A（l.172–173） |",
      "| §III | パラメータ（ρ、κ、η、c_b、v_h、γ_d、群の定義） | §III（l.122–141）と `vendor_release/src/synthesis.py` |",
      "| §VI-A | 環境の分割 | `release/src/environments.py`（TRAIN、VALIDATION、_TEST） |",
      "", "## 3. 前回の報告書との差（本原稿では一次ファイルの値を使った）", "",
      "| 項目 | 前回の報告書 | 一次ファイルから再計算した値 | 扱い |", "|---|---|---|---|",
      "| 結合連鎖での p* の差 | ≤ 1.4e-14 | 1.1e-14（`p0_1.json` joint_chain_max.dp） | 本原稿は 1.1e-14。報告書の値も上界としては正しい |",
      "| validation の緩和の格子値の上限 | +3.49%（凍結原稿・P0 報告） | +3.48%（Experiment B の格子） | 本原稿は Experiment B の値。凍結原稿の値は別の格子で計算したもの |",
      "| 診断つき DS と y のみの差 | 「0.02% 以内」 | 最大 0.022% | 本原稿は 0.022% |",
      "| HB1（単調性） | 16/16 | 生の値では 12/16。4 環境で p̄ = ∞ の値がわずかに下がる（最大 0.0009pp。探索の時間制限による）。単調包絡では 16/16 | 本原稿は両方を書く |",
      "| 達成値の定義 | 格子点と分枝限定法の暫定解の大きい方 | 同じ。暫定解 192 点を独立に再評価した（`sc_bnb_incumbent_audit.json`） | 定義は変えていない。監査を追加した |",
      ""]
(JR / "reports" / "manuscript_number_trace.md").write_text("\n".join(L))
print("trace rows:", sum(1 for x in L if x.startswith("| `")))
