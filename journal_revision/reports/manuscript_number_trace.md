# 原稿の数値の追跡表（manuscript number trace）

生成：`submission_candidate/tools/write_trace.py`（`numbers.json` と `main.tex` から自動生成）。

- **生成部**：本文の数値のうち、マクロ `\num...` で書いたものは、`tools/build_numbers.py` が結果ファイルから計算した値である。手で写していない。
- **凍結部**：事前登録の研究の数値（test の判定、予測、学習の結果など）は、凍結済みの原稿から変えずに引用した。§2 に一覧を示す。
- **図**：`figures/make_figures.py` が結果ファイルだけから描いた（Fig. 1 ← `exp_b_merged.json` と `exp_c.json`、Fig. 2 ← `exp_c.json`、Fig. 3 ← `exp_a.json`）。
- **表**：Table III（`tab_frontier.tex`）は `build_numbers.py` が `exp_b_merged.json` から生成した。Table IV はマクロで書いた。Table I・II は凍結部である。

## 1. 生成部（Claim → 使用箇所 → 結果ファイル → 生成コード）

| マクロ | 値 | 使用箇所 | 結果ファイル・定義 | 生成コード |
|---|---|---|---|---|
| `\numaBiasHi` | +0.0067 | Exact evaluation against Monte Carlo (post hoc) | `results/exp_a.json`: Uc mc_p[1e4].bias | experiments/exp_a_mc.py |
| `\numaBiasLo` | +0.0055 | Exact evaluation against Monte Carlo (post hoc) | `results/exp_a.json`: Uc mc_p[1e4].bias | experiments/exp_a_mc.py |
| `\numaCPU` | 5.76 | Exact evaluation against Monte Carlo (post hoc) | `results/exp_a.json`: exp_a.json cpu_seconds | experiments/exp_a_mc.py |
| `\numaHandErrHi` | 83 | Exact evaluation against Monte Carlo (post hoc) | `results/exp_a.json`: hand decision_error R=1e3, % | experiments/exp_a_mc.py |
| `\numaHandErrLo` | 57 | Exact evaluation against Monte Carlo (post hoc) | `results/exp_a.json`: hand decision_error R=1e3, % | experiments/exp_a_mc.py |
| `\numaMissHi` | 63 | Exact evaluation against Monte Carlo (post hoc) | `results/exp_a.json`: Uc binding_missed R=1e4, % | experiments/exp_a_mc.py |
| `\numaMissLo` | 30 | Exact evaluation against Monte Carlo (post hoc) | `results/exp_a.json`: Uc binding_missed R=1e4, % | experiments/exp_a_mc.py |
| `\numaReps` | 30 | Exact evaluation against Monte Carlo (post hoc) | `results/exp_a.json`: exp_a_mc.py REPS | experiments/exp_a_mc.py |
| `\numaRows` | 54 | Exact evaluation against Monte Carlo (post hoc) | `results/exp_a.json`: exp_a.json rows | experiments/exp_a_mc.py |
| `\numaTexHi` | 0.13 | Verification of the evaluator | `results/exp_a.json`: t_exact_s, ms | experiments/exp_a_mc.py |
| `\numaTexLo` | 0.11 | Verification of the evaluator | `results/exp_a.json`: t_exact_s, ms | experiments/exp_a_mc.py |
| `\numaUcErrHi` | 93 | Exact evaluation against Monte Carlo (post hoc) | `results/exp_a.json`: Uc decision_error R=1e4, % | experiments/exp_a_mc.py |
| `\numaUcErrLo` | 83 | Exact evaluation against Monte Carlo (post hoc) | `results/exp_a.json`: Uc decision_error R=1e4, % | experiments/exp_a_mc.py |
| `\numaWsixCPUHi` | 2.7 | Exact evaluation against Monte Carlo (post hoc) | `results/exp_a.json`: mc_W[1e6].cpu_s_per_rep | experiments/exp_a_mc.py |
| `\numaWsixCPULo` | 1.9 | Exact evaluation against Monte Carlo (post hoc) | `results/exp_a.json`: mc_W[1e6].cpu_s_per_rep | experiments/exp_a_mc.py |
| `\numaWsixHi` | 0.072 | Exact evaluation against Monte Carlo (post hoc); Introduction | `results/exp_a.json`: mc_W[1e6].rel_err_mean max, % | experiments/exp_a_mc.py |
| `\numaWsixLo` | 0.036 | Exact evaluation against Monte Carlo (post hoc); Introduction | `results/exp_a.json`: mc_W[1e6].rel_err_mean min, % | experiments/exp_a_mc.py |
| `\numbDseCapHi` | +1.49 | Realizable welfare--enforcement frontier (post hoc) | `results/exp_b_merged.json (+ sc_bnb_incumbent_audit.json for achieved values)`: exp_b_merged.json Dse level=cap_hand max bnb_F.ub vs hand | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numbDseCapLo` | +1.14 | Realizable welfare--enforcement frontier (post hoc) | `results/exp_b_merged.json (+ sc_bnb_incumbent_audit.json for achieved values)`: exp_b_merged.json Dse level=cap_hand min achieved (monotone envelope of max(L_F_grid, bnb_F.lb)) vs hand | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numbGapMax` | 0.019 | Realizable welfare--enforcement frontier (post hoc) | `results/exp_b_merged.json (+ sc_bnb_incumbent_audit.json for achieved values)`: max of same, pp | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numbGapMed` | 0.002 | Realizable welfare--enforcement frontier (post hoc) | `results/exp_b_merged.json (+ sc_bnb_incumbent_audit.json for achieved values)`: median (bnb_F.ub - achieved monotone envelope)/W_hand, pp | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numbHBoneRaw` | 12 | Realizable welfare--enforcement frontier (post hoc) | `results/exp_b_merged.json (+ sc_bnb_incumbent_audit.json for achieved values)`: raw per-level achieved values monotone and <= bnb_R.ub, envs | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numbHBthree` | 192 | Evaluation-Guided Mechanism Design | `results/exp_b_merged.json (+ sc_bnb_incumbent_audit.json for achieved values)`: binding (x=1,z=1,rec=HOLD) count | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numbHBtwo` | 0 | Realizable welfare--enforcement frontier (post hoc) | `results/exp_b_merged.json (+ sc_bnb_incumbent_audit.json for achieved values)`: D70 envs with realizable cap_hand gain >= 3% | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numbIncN` | 192 | Realizable welfare--enforcement frontier (post hoc) | `results/sc_bnb_incumbent_audit.json`: sc_bnb_incumbent_audit.json n (all p<=pbar, LP-feasible, exactly-k) | submission_candidate/tools/audit_bnb_incumbents.py |
| `\numbMCzFrac` | 6.8 | Realizable welfare--enforcement frontier (post hoc) | `results/exp_b_merged.json (+ sc_bnb_incumbent_audit.json for achieved values)`: share \|mc_z\|>2, % | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numbMCzMax` | 2.86 | Realizable welfare--enforcement frontier (post hoc) | `results/exp_b_merged.json (+ sc_bnb_incumbent_audit.json for achieved values)`: max \|mc_z\| | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numborderN` | 851 | Realizable marginals | `results/exp_b_merged.json (+ sc_bnb_incumbent_audit.json for achieved values)`: p0_1.json border_vs_lp.n + p0_1b n + near_boundary.n | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numbPoints` | 192 | Evaluation-Guided Mechanism Design | `results/exp_b_merged.json (+ sc_bnb_incumbent_audit.json for achieved values)`: exp_b_merged.json, levels with a realizable point | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numbRawDrop` | 0.0009 | Realizable welfare--enforcement frontier (post hoc) | `results/exp_b_merged.json (+ sc_bnb_incumbent_audit.json for achieved values)`: largest raw non-monotone step, pp (B&B time limit at pbar=inf) | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numbRawDropN` | 4 | Realizable welfare--enforcement frontier (post hoc) | `results/exp_b_merged.json (+ sc_bnb_incumbent_audit.json for achieved values)`: envs with a raw non-monotone step | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numbValCapHi` | +1.38 | Conclusion; Realizable welfare--enforcement frontier (post hoc) | `results/exp_b_merged.json (+ sc_bnb_incumbent_audit.json for achieved values)`: exp_b_merged.json Val level=cap_hand max bnb_F.ub vs hand | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numbValCapLo` | +0.75 | Conclusion; Realizable welfare--enforcement frontier (post hoc) | `results/exp_b_merged.json (+ sc_bnb_incumbent_audit.json for achieved values)`: exp_b_merged.json Val level=cap_hand min achieved (monotone envelope of max(L_F_grid, bnb_F.lb)) vs hand | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numbValInfHi` | +3.34 | Conclusion; Realizable welfare--enforcement frontier (post hoc) | `results/exp_b_merged.json (+ sc_bnb_incumbent_audit.json for achieved values)`: exp_b_merged.json Val level=inf max bnb_F.ub vs hand | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numbValInfLo` | +1.41 | Conclusion; Realizable welfare--enforcement frontier (post hoc) | `results/exp_b_merged.json (+ sc_bnb_incumbent_audit.json for achieved values)`: exp_b_merged.json Val level=inf min achieved (monotone envelope of max(L_F_grid, bnb_F.lb)) vs hand | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numbValRelaxHi` | +3.48 | Realizable welfare--enforcement frontier (post hoc) | `results/exp_b_merged.json (+ sc_bnb_incumbent_audit.json for achieved values)`: exp_b_merged.json level=inf U_R_grid vs hand | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numbValRelaxLo` | +1.47 | Realizable welfare--enforcement frontier (post hoc) | `results/exp_b_merged.json (+ sc_bnb_incumbent_audit.json for achieved values)`: exp_b_merged.json level=inf U_R_grid vs hand | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numcAddHi` | +0.128 | Ablation of the design lever (post hoc) | `results/exp_c.json`: attr_y.inf W vs y_only.inf, % | experiments/exp_c_ablation.py |
| `\numcAddLo` | +0.017 | Ablation of the design lever (post hoc) | `results/exp_c.json`: attr_y.inf W vs y_only.inf, % | experiments/exp_c_ablation.py |
| `\numcapHi` | 1.63 | Discussion and Limitations | `results/exp_b_merged.json`: exp_b_merged.json envs.cap max | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numcapLo` | 1.18 | Discussion and Limitations | `results/exp_b_merged.json`: exp_b_merged.json envs.cap min | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numcapShareHi` | 63 | Discussion and Limitations | `results/exp_b_merged.json`: cap / high-regime price 2.6, % | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numcapShareLo` | 45 | Discussion and Limitations | `results/exp_b_merged.json`: cap / high-regime price 2.6, % | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numcAttrHi` | +0.022 | Ablation of the design lever (post hoc); Conclusion | `results/exp_c.json`: attr_only.inf W vs UNI, % | experiments/exp_c_ablation.py |
| `\numcAttrLo` | +0.001 | Ablation of the design lever (post hoc) | `results/exp_c.json`: attr_only.inf W vs UNI, % | experiments/exp_c_ablation.py |
| `\numcDiagGap` | 0.022 | Ablation of the design lever (post hoc) | `results/exp_c.json`: largest shortfall of diagnosis vs y_only.inf, % | experiments/exp_c_ablation.py |
| `\numcDiagOverCap` | 16 | Ablation of the design lever (post hoc) | `results/exp_c.json`: diagnosis.within_cap False | experiments/exp_c_ablation.py |
| `\numcDpHi` | +0.095 | Ablation of the design lever (post hoc) | `results/exp_c.json`: p*(y_only.inf) - p*(attr_only.inf) | experiments/exp_c_ablation.py |
| `\numcDpLo` | +0.077 | Ablation of the design lever (post hoc) | `results/exp_c.json`: p*(y_only.inf) - p*(attr_only.inf) | experiments/exp_c_ablation.py |
| `\numcexDist` | 0.25 | Realizable marginals | `results/exp_c.json`: results/p0_1.json counterexample_N2.lp_distance | experiments/exp_c_ablation.py |
| `\numcGenAbsHi` | 4.64 | Ablation of the design lever (post hoc) | `results/exp_c.json`: generic shortfall vs UNI, largest, % | experiments/exp_c_ablation.py |
| `\numcGenAbsLo` | 1.88 | Ablation of the design lever (post hoc) | `results/exp_c.json`: generic shortfall vs UNI, smallest, % | experiments/exp_c_ablation.py |
| `\numcGenHi` | -1.88 | figure/table caption | `results/exp_c.json`: generic W vs UNI, % | experiments/exp_c_ablation.py |
| `\numcGenLo` | -4.64 | figure/table caption | `results/exp_c.json`: generic W vs UNI, % | experiments/exp_c_ablation.py |
| `\numcHCtwo` | 16 | Ablation of the design lever (post hoc) | `results/exp_c.json`: count | experiments/exp_c_ablation.py |
| `\numcN` | 16 | Ablation of the design lever (post hoc) | `results/exp_c.json`: exp_c.json rows | experiments/exp_c_ablation.py |
| `\numcvDiag` | 0.5517 | Evaluation-Guided Mechanism Design | `results/exp_c.json`: p0_2b_p0_5.json compliance_value.phase07_binding_points[0].diag.gamma_cv | experiments/exp_c_ablation.py |
| `\numcvHand` | 0.6460 | Evaluation-Guided Mechanism Design | `results/exp_c.json`: p0_2b_p0_5.json compliance_value.phase07_binding_points[0].hand.gamma_cv | experiments/exp_c_ablation.py |
| `\numcYAbsHi` | 3.38 | Discussion and Limitations | `results/exp_c.json`: y_only gain, unsigned, % | experiments/exp_c_ablation.py |
| `\numcYAbsLo` | 1.33 | Discussion and Limitations | `results/exp_c.json`: y_only gain, unsigned, % | experiments/exp_c_ablation.py |
| `\numcYHi` | +3.38 | Ablation of the design lever (post hoc) | `results/exp_c.json`: y_only.inf W vs UNI, % | experiments/exp_c_ablation.py |
| `\numcYLo` | +1.33 | Ablation of the design lever (post hoc) | `results/exp_c.json`: y_only.inf W vs UNI, % | experiments/exp_c_ablation.py |
| `\numfbRelMax` | 0.013 | Full-information reference policy | `results/p0_4_first_best.json`: p0_4_first_best.json gap/avg_optimal max (%) | experiments/p0_4_first_best.py |
| `\numjcDp` | 1.1×10^-14 | Verification of the evaluator | `results/p0_1.json`: results/p0_1.json joint_chain_max.dp | experiments/p0_1_reduction_and_realizability.py |
| `\numjcDW` | 4.9×10^-15 | Verification of the evaluator | `results/p0_1.json`: results/p0_1.json joint_chain_max.dW | experiments/p0_1_reduction_and_realizability.py |
| `\numjcSpread` | 3.4×10^-14 | Verification of the evaluator | `results/p0_1.json`: results/p0_1.json joint_chain_max.spread | experiments/p0_1_reduction_and_realizability.py |
| `\numjumpHi` | 0.98 | Boundary of the marginal space | `results/p0_2b_p0_5.json`: p0_2b_p0_5.json face_sweep max_jump (max) | experiments/p0_2b_face_sweep_and_p0_5.py |
| `\numjumpLo` | 0.67 | Boundary of the marginal space | `results/p0_2b_p0_5.json`: p0_2b_p0_5.json face_sweep max_jump (min over groups) | experiments/p0_2b_face_sweep_and_p0_5.py |
| `\numlostHi` | 68 | Discussion and Limitations | `results/exp_b_merged.json`: share of realizable gain lost at ptol, min over 16 envs, %, max, % | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numlostLo` | 31 | Discussion and Limitations | `results/exp_b_merged.json`: share of realizable gain lost at ptol, min over 16 envs, % | experiments/exp_b_frontier.py, exp_b_merge.py |
| `\numrelDW` | 2.2×10^-16 | Verification of the evaluator | `results/p0_1.json`: results/p0_1.json vs_release.max_abs_w | experiments/p0_1_reduction_and_realizability.py |
| `\numrelN` | 400 | Verification of the evaluator | `results/p0_1.json`: results/p0_1.json vs_release.n | experiments/p0_1_reduction_and_realizability.py |
| `\numrepAttrP` | 1.2798 | Table IV; figure/table caption | `results/exp_c.json`: exp_c.json N=14 k=9 d=0.05 attr_only.inf.p | experiments/exp_c_ablation.py |
| `\numrepAttrW` | 8.0360 | Table IV; figure/table caption | `results/exp_c.json`: exp_c.json N=14 k=9 d=0.05 attr_only.inf.W | experiments/exp_c_ablation.py |
| `\numrepAttrYP` | 1.3548 | Table IV; figure/table caption | `results/exp_c.json`: exp_c.json N=14 k=9 d=0.05 attr_y.inf.p | experiments/exp_c_ablation.py |
| `\numrepAttrYW` | 8.3042 | Table IV; figure/table caption | `results/exp_c.json`: exp_c.json N=14 k=9 d=0.05 attr_y.inf.W | experiments/exp_c_ablation.py |
| `\numrepCap` | 1.2827 | Table IV; figure/table caption | `results/exp_c.json`: exp_c.json cap | experiments/exp_c_ablation.py |
| `\numrepDiagP` | 1.3772 | Table IV; figure/table caption | `results/exp_c.json`: exp_c.json N=14 k=9 d=0.05 diagnosis.p | experiments/exp_c_ablation.py |
| `\numrepDiagW` | 8.2999 | Table IV; figure/table caption | `results/exp_c.json`: exp_c.json N=14 k=9 d=0.05 diagnosis.W | experiments/exp_c_ablation.py |
| `\numrepGenP` | 1.2228 | Table IV; figure/table caption | `results/exp_c.json`: exp_c.json N=14 k=9 d=0.05 generic.p | experiments/exp_c_ablation.py |
| `\numrepGenW` | 7.6664 | Table IV; figure/table caption | `results/exp_c.json`: exp_c.json N=14 k=9 d=0.05 generic.W | experiments/exp_c_ablation.py |
| `\numrepHandP` | 1.2777 | Table IV; figure/table caption | `results/exp_c.json`: exp_c.json hand.p | experiments/exp_c_ablation.py |
| `\numrepHandW` | 8.0359 | Table IV; figure/table caption | `results/exp_c.json`: exp_c.json hand.W | experiments/exp_c_ablation.py |
| `\numrepUniP` | 1.2873 | Table IV; figure/table caption | `results/exp_c.json`: exp_c.json N=14 k=9 d=0.05 UNI.p | experiments/exp_c_ablation.py |
| `\numrepUniW` | 8.0357 | Table IV; figure/table caption | `results/exp_c.json`: exp_c.json N=14 k=9 d=0.05 UNI.W | experiments/exp_c_ablation.py |
| `\numrepYP` | 1.3725 | Table IV; figure/table caption | `results/exp_c.json`: exp_c.json N=14 k=9 d=0.05 y_only.inf.p | experiments/exp_c_ablation.py |
| `\numrepYW` | 8.3009 | Table IV; figure/table caption | `results/exp_c.json`: exp_c.json N=14 k=9 d=0.05 y_only.inf.W | experiments/exp_c_ablation.py |
| `\numstoredFace` | 30 | Boundary of the marginal space | `results/p0_2_boundary.json`: p0_2_boundary.json summary on_face | experiments/p0_2_boundary.py |
| `\numstoredN` | 88 | Boundary of the marginal space | `results/p0_2_boundary.json`: p0_2_boundary.json summary n | experiments/p0_2_boundary.py |
| `\numtUcHighReal` | 4/4 | Pre-registered predictions | `paper2_self_enforcing_ce/audit/phase05/out/p1_realizability.json (re-checked with src/jr_core.py LP)`: phase05 p1_realizability.json test_Uc, k/N~0.70 | existing audit; re-check in this session |
| `\numtUcLowReal` | 2/4 | Pre-registered predictions | `paper2_self_enforcing_ce/audit/phase05/out/p1_realizability.json (re-checked with src/jr_core.py LP)`: phase05 p1_realizability.json test_Uc, k/N~0.30 | existing audit; re-check in this session |

`numbers.json` にあるが本文で使っていないマクロ：`\numaFarErr`, `\numaFarN`, `\numaHandN`, `\numaPfourCPUHi`, `\numaPfourCPULo`, `\numaUcN`, `\numaUnobs`, `\numaWthreeHi`, `\numaWthreeLo`, `\numbCPU`, `\numbCvNeg`, `\numbDseInfHi`, `\numbDseInfLo`, `\numbDseRelaxHi`, `\numbDseRelaxLo`, `\numbExactK`, `\numbOnFace`, `\numbPiErr`, `\numborderDis`, `\numcDiagMin`, `\numcHCone`, `\numfbGapMax`。

## 2. 凍結部（事前登録の研究から変えずに引用した数値）

出典は、clone の `main` ブランチ（dffd2ab）の `manuscript/main.tex`（sha 7f007350…）。凍結済みの数値の元の結果ファイルは、同じリポジトリの `results/`（`results_step4a*.json`、`results_step4b*.json`、`results_step5.json`）にある。

| 新原稿の箇所 | 数値 | 凍結原稿の箇所 |
|---|---|---|
| §V | β* = 1.0、quota 0.55、+0.009%、99.9986% | §V-A（l.292–297） |
| §V | 集中で −8%（N = 10、β → ∞） | §V-A（l.299–303） |
| §V | 低価格の売却枠：6/8 で 0 が最適、最大 +0.009% | §V-B（l.313–316） |
| §V | 17,217 パラメータ、seed 10、6 seed × 2 予算 | §VI-A・B（l.357、374） |
| §V | 診断つき 99.49% of U、+1.88〜+2.34%、generic 94.86%、−4.10〜+0.62% | §VI-C（l.374–377） |
| §VI-B、Table I | 0 of 8、26 倍、表の全数値 | §VI-D（l.389–415） |
| §VI-B | generic の test：−6.27〜−4.57% | §VI-C（l.384–385） |
| §VI-C、Table II | 6 予測、+3.13〜+3.46%、表の全数値 | §VI-E、Table（l.430–455、538–543） |
| §IV-G | DP 二分探索との一致 2.7×10^-15 | §IV-A（l.172–173） |
| §III | パラメータ（ρ、κ、η、c_b、v_h、γ_d、群の定義） | §III（l.122–141）と `vendor_release/src/synthesis.py` |
| §VI-A | 環境の分割 | `release/src/environments.py`（TRAIN、VALIDATION、_TEST） |

## 3. 前回の報告書との差（本原稿では一次ファイルの値を使った）

| 項目 | 前回の報告書 | 一次ファイルから再計算した値 | 扱い |
|---|---|---|---|
| 結合連鎖での p* の差 | ≤ 1.4e-14 | 1.1e-14（`p0_1.json` joint_chain_max.dp） | 本原稿は 1.1e-14。報告書の値も上界としては正しい |
| validation の緩和の格子値の上限 | +3.49%（凍結原稿・P0 報告） | +3.48%（Experiment B の格子） | 本原稿は Experiment B の値。凍結原稿の値は別の格子で計算したもの |
| 診断つき DS と y のみの差 | 「0.02% 以内」 | 最大 0.022% | 本原稿は 0.022% |
| HB1（単調性） | 16/16 | 生の値では 12/16。4 環境で p̄ = ∞ の値がわずかに下がる（最大 0.0009pp。探索の時間制限による）。単調包絡では 16/16 | 本原稿は両方を書く |
| 達成値の定義 | 格子点と分枝限定法の暫定解の大きい方 | 同じ。暫定解 192 点を独立に再評価した（`sc_bnb_incumbent_audit.json`） | 定義は変えていない。監査を追加した |
