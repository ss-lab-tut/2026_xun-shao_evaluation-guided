"""Builds every quantitative claim of the submission candidate from saved result files.

Outputs
  ../numbers.tex          LaTeX macros used by main.tex (no number in the text is typed by hand
                          unless it is quoted from the frozen manuscript; see the trace)
  ../numbers.json         the same values, machine-readable
  ../../reports/manuscript_number_trace.md is written separately and cites these keys.

Run:  python tools/build_numbers.py   (from submission_candidate/)
Inputs are read only; nothing under results/ or the frozen tree is modified.
"""
import json
import pathlib
import statistics as st

import numpy as np

HERE = pathlib.Path(__file__).resolve()
SC = HERE.parents[1]
JR = SC.parent
RES = JR / "results"
PHASE05 = pathlib.Path.home() / ("Projects/2026_xun-shao_networked-grids/paper2_self_enforcing_ce/"
                                 "audit/phase05/out/p1_realizability.json")

N = {}      # key -> (value as string for LaTeX, source)


_last = [""]


def put(key, value, source):
    if source.startswith("same"):
        source = _last[0] + source[4:]
    _last[0] = source
    N[key] = (value, source)


def sci(x):
    m, e = format(x, ".1e").split("e")
    return f"{m}\\times10^{{{int(e)}}}"


def pct(x, nd=2):
    return f"{x:+.{nd}f}"


def rng(lo, hi, nd=2, sign=True):
    f = (lambda v: f"{v:+.{nd}f}") if sign else (lambda v: f"{v:.{nd}f}")
    return f"{f(lo)}", f"{f(hi)}"


# ---------------------------------------------------------------- P0
p01 = json.load(open(RES / "p0_1.json"))
put("relDW", sci(p01['vs_release']['max_abs_w']), "results/p0_1.json vs_release.max_abs_w")
put("relN", str(p01["vs_release"]["n"]), "results/p0_1.json vs_release.n")
jc = p01["joint_chain_max"]
put("jcDW", sci(jc['dW']), "results/p0_1.json joint_chain_max.dW")
put("jcDp", sci(jc['dp']), "results/p0_1.json joint_chain_max.dp")
put("jcSpread", sci(jc['spread']), "results/p0_1.json joint_chain_max.spread")
put("cexDist", f"{p01['counterexample_N2']['lp_distance']:.2f}", "results/p0_1.json counterexample_N2.lp_distance")
b1 = p01["border_vs_lp"]
b2 = json.load(open(RES / "p0_1b_border_balance.json"))
nb = b1["n"] + b2["n"] + b2["near_boundary"]["n"]
dis = b1["sym_vs_lp_disagree"] + b2["sym_disagree"] + b2["near_boundary"]["sym_disagree"]
put("borderN", str(nb), "p0_1.json border_vs_lp.n + p0_1b n + near_boundary.n")
put("borderDis", str(dis), "same, sym disagreements")

fs = json.load(open(RES / "p0_2b_p0_5.json"))["face_sweep"]
jumps = [r["max_jump"] for r in fs if r["n_jump"] > 0]
faces = {f for r in fs for f in r["faces_with_jump"]}
corner_only = all(ex["pi0"] == 1.0 and ex["pi1"] == 1.0 for r in fs for ex in r["examples"])
put("jumpLo", f"{min(jumps):.2f}", "p0_2b_p0_5.json face_sweep max_jump (min over groups)")
put("jumpHi", f"{max(jumps):.2f}", "p0_2b_p0_5.json face_sweep max_jump (max)")
assert corner_only, "jumps outside the (1,1) corner"
bd = json.load(open(RES / "p0_2_boundary.json"))["summary"]
put("storedN", str(sum(v["n"] for v in bd.values())), "p0_2_boundary.json summary n")
put("storedFace", str(sum(v["on_face"] for v in bd.values())), "p0_2_boundary.json summary on_face")
assert sum(v["jump_pos"] for v in bd.values()) == 0

cv = json.load(open(RES / "p0_2b_p0_5.json"))["compliance_value"]
hand_cv = cv["phase07_binding_points_N14k9d0.03"][0]["hand"]
put("cvHand", f"{hand_cv['gamma_cv']:.4f}", "p0_2b_p0_5.json compliance_value.phase07_binding_points[0].hand.gamma_cv")
put("cvDiag", f"{cv['phase07_binding_points_N14k9d0.03'][0]['diag']['gamma_cv']:.4f}",
    "p0_2b_p0_5.json compliance_value.phase07_binding_points[0].diag.gamma_cv")

fb = json.load(open(RES / "p0_4_first_best.json"))["rows"]
gaps = [r["gap"] for r in fb]
rel = [r["gap"] / r["avg_optimal_reduced"] * 100 for r in fb]
put("fbGapMax", sci(max(gaps)), "p0_4_first_best.json rows.gap max")
put("fbRelMax", f"{max(rel):.3f}", "p0_4_first_best.json gap/avg_optimal max (%)")

# ---------------------------------------------------------------- Experiment B
eb = json.load(open(RES / "exp_b_merged.json"))["envs"]
VAL = [e for e in eb if e["kN"] < 0.66]
D70 = [e for e in eb if e["kN"] >= 0.66]
assert len(VAL) == 8 and len(D70) == 8


def lev(e, name):
    return [l for l in e["levels"] if l["level"] == name][0]


def rel_pct(e, W):
    return (W / e["hand"]["W"] - 1) * 100


def ach(l):
    # achieved = best of the LP-checked grid point and the branch-and-bound incumbent; both are
    # realizable, constructed exactly-k and satisfy p* <= pbar (results/sc_bnb_incumbent_audit.json)
    return max(l["L_F_grid"], l["bnb_F"]["lb"])


def ach_env(e, l):
    # monotone envelope: a mechanism feasible at a lower enforcement level is feasible at l
    return max(ach(m) for m in e["levels"]
               if m.get("L_F_grid") is not None and m["pbar"] <= l["pbar"])


def interval(envs, level):
    lo = [rel_pct(e, ach_env(e, lev(e, level))) for e in envs]
    hi = [rel_pct(e, lev(e, level)["bnb_F"]["ub"]) for e in envs]
    return min(lo), max(hi), min(lo), max(lo)


for tag, envs in (("Val", VAL), ("Dse", D70)):
    for lv, lab in (("cap_hand", "Cap"), ("inf", "Inf")):
        lo, hi, alo, ahi = interval(envs, lv)
        put(f"b{tag}{lab}Lo", pct(lo), f"exp_b_merged.json {tag} level={lv} min achieved (monotone envelope of max(L_F_grid, bnb_F.lb)) vs hand")
        put(f"b{tag}{lab}Hi", pct(hi), f"exp_b_merged.json {tag} level={lv} max bnb_F.ub vs hand")
    rg = [rel_pct(e, lev(e, "inf")["U_R_grid"]) for e in envs]
    put(f"b{tag}RelaxLo", pct(min(rg)), "exp_b_merged.json level=inf U_R_grid vs hand")
    put(f"b{tag}RelaxHi", pct(max(rg)), "exp_b_merged.json level=inf U_R_grid vs hand")

gaps_pp, mcz, hb3, nface = [], [], 0, 0
hb1 = 0
raw_drop = []
cv_neg = 0
for e in eb:
    Ls = [l for l in e["levels"] if l.get("L_F_grid") is not None]
    Ls.sort(key=lambda l: l["pbar"])
    mono = all(ach(Ls[i + 1]) >= ach(Ls[i]) - 1e-12 for i in range(len(Ls) - 1))
    below = all(ach(l) <= l["bnb_R"]["ub"] + 1e-12 for l in Ls)
    hb1 += mono and below
    raw_drop.append(max([0.0] + [(ach(Ls[i]) - ach(Ls[i + 1])) / e["hand"]["W"] * 100
                                 for i in range(len(Ls) - 1)]))
    for l in Ls:
        gaps_pp.append((l["bnb_F"]["ub"] - ach_env(e, l)) / e["hand"]["W"] * 100)
        mcz.append(abs(l["mc_z"]))
        bnd = l["binding"]
        hb3 += (bnd["x"] == 1 and bnd["z"] == 1 and bnd["rec"] == 0)
        nface += bool(l["on_face"])
    xs = [l["pbar"] for l in Ls if np.isfinite(l["pbar"])]
    ys = [l["binding"]["compliance_value"] for l in Ls if np.isfinite(l["pbar"])]
    cv_neg += np.corrcoef(xs, ys)[0, 1] < 0
npts = len(gaps_pp)
put("bPoints", str(npts), "exp_b_merged.json, levels with a realizable point")
put("bGapMed", f"{st.median(gaps_pp):.3f}", "median (bnb_F.ub - achieved monotone envelope)/W_hand, pp")
put("bGapMax", f"{max(gaps_pp):.3f}", "max of same, pp")
put("bHBoneRaw", f"{hb1}", "raw per-level achieved values monotone and <= bnb_R.ub, envs")
put("bRawDrop", f"{max(raw_drop):.4f}", "largest raw non-monotone step, pp (B&B time limit at pbar=inf)")
put("bRawDropN", str(sum(d > 0 for d in raw_drop)), "envs with a raw non-monotone step")
put("bHBthree", f"{hb3}", "binding (x=1,z=1,rec=HOLD) count")
put("bOnFace", str(nface), "selected points on a face")
put("bMCzFrac", f"{100 * np.mean(np.array(mcz) > 2):.1f}", "share |mc_z|>2, %")
put("bMCzMax", f"{max(mcz):.2f}", "max |mc_z|")
put("bCvNeg", str(cv_neg), "envs with corr(pbar, compliance value) < 0")
hb2 = sum(rel_pct(e, lev(e, "cap_hand")["L_F_grid"]) >= 3.0 for e in D70)
put("bHBtwo", str(hb2), "D70 envs with realizable cap_hand gain >= 3%")
ver = json.load(open(RES / "exp_b_constructions_verified.json"))
put("bExactK", f"{ver['exactly_k']}/{ver['n']}", "exp_b_constructions_verified.json")
put("bPiErr", sci(ver['max_induced_pi_err']), "exp_b_constructions_verified.json")
put("capLo", f"{min(e['cap'] for e in eb):.2f}", "exp_b_merged.json envs.cap min")
put("capHi", f"{max(e['cap'] for e in eb):.2f}", "exp_b_merged.json envs.cap max")
put("capShareLo", f"{100 * min(e['cap'] for e in eb) / 2.6:.0f}", "cap / high-regime price 2.6, %")
put("capShareHi", f"{100 * max(e['cap'] for e in eb) / 2.6:.0f}", "cap / high-regime price 2.6, %")
lost = [1 - rel_pct(e, ach_env(e, lev(e, "cap_hand"))) / rel_pct(e, ach_env(e, lev(e, "inf"))) for e in eb]
put("lostLo", f"{100 * min(lost):.0f}", "share of realizable gain lost at ptol, min over 16 envs, %")
put("lostHi", f"{100 * max(lost):.0f}", "same, max, %")
au = json.load(open(RES / "sc_bnb_incumbent_audit.json"))
assert au["all_p_ok"] and au["max_dW"] < 1e-9 and au["max_lp"] <= 1e-7
assert all(r["chk"]["exactly_k"] for r in au["rows"])
put("bIncN", str(au["n"]), "sc_bnb_incumbent_audit.json n (all p<=pbar, LP-feasible, exactly-k)")
put("bCPU", "4.7", "exp_b_c_report.md Sec.1 (4.19 h saved + ~0.5 h duplicate, exp_b_cpu_notes.txt)")

# ---------------------------------------------------------------- Experiment C
ec = json.load(open(RES / "exp_c.json"))["rows"]


def g(x, y):
    return (x / y - 1) * 100


attr = [g(r["attr_only"]["inf"]["W"], r["UNI"]["W"]) for r in ec]
yo = [g(r["y_only"]["inf"]["W"], r["UNI"]["W"]) for r in ec]
add = [g(r["attr_y"]["inf"]["W"], r["y_only"]["inf"]["W"]) for r in ec]
dp = [r["y_only"]["inf"]["p"] - r["attr_only"]["inf"]["p"] for r in ec]
diag = [g(r["diagnosis"]["W"], r["y_only"]["inf"]["W"]) for r in ec]
gen = [g(r["generic"]["W"], r["UNI"]["W"]) for r in ec]
hc1 = sum((yo[i] - attr[i]) > attr[i] for i in range(len(ec)))
hc2 = sum(dp[i] > 0 for i in range(len(ec)))
put("cN", str(len(ec)), "exp_c.json rows")
put("cAttrLo", f"{min(attr):+.3f}", "attr_only.inf W vs UNI, %")
put("cAttrHi", f"{max(attr):+.3f}", "attr_only.inf W vs UNI, %")
put("cYLo", pct(min(yo)), "y_only.inf W vs UNI, %")
put("cYHi", pct(max(yo)), "y_only.inf W vs UNI, %")
put("cAddLo", f"{min(add):+.3f}", "attr_y.inf W vs y_only.inf, %")
put("cAddHi", f"{max(add):+.3f}", "attr_y.inf W vs y_only.inf, %")
put("cDpLo", f"{min(dp):+.3f}", "p*(y_only.inf) - p*(attr_only.inf)")
put("cDpHi", f"{max(dp):+.3f}", "same")
put("cHCone", str(hc1), "count")
put("cHCtwo", str(hc2), "count")
put("cDiagMin", f"{min(diag):+.3f}", "diagnosis W vs y_only.inf, % (min)")
put("cDiagOverCap", str(sum(not r["diagnosis"]["within_cap"] for r in ec)), "diagnosis.within_cap False")
put("cGenLo", pct(min(gen)), "generic W vs UNI, %")
put("cGenAbsLo", f"{-max(gen):.2f}", "generic shortfall vs UNI, smallest, %")
put("cGenAbsHi", f"{-min(gen):.2f}", "generic shortfall vs UNI, largest, %")
put("cDiagGap", f"{-min(diag):.3f}", "largest shortfall of diagnosis vs y_only.inf, %")
put("cYAbsLo", f"{min(yo):.2f}", "y_only gain, unsigned, %")
put("cYAbsHi", f"{max(yo):.2f}", "y_only gain, unsigned, %")
put("cGenHi", pct(max(gen)), "generic W vs UNI, %")
# representative row (N=14 k=9 d=0.05)
rep = [r for r in ec if r["env"] == "N=14 k=9 d=0.05"][0]
for key, lab in (("UNI", "Uni"), ("generic", "Gen"), ("diagnosis", "Diag")):
    put(f"rep{lab}W", f"{rep[key]['W']:.4f}", f"exp_c.json {rep['env']} {key}.W")
    put(f"rep{lab}P", f"{rep[key]['p']:.4f}", f"exp_c.json {rep['env']} {key}.p")
for key, lab in (("attr_only", "Attr"), ("y_only", "Y"), ("attr_y", "AttrY")):
    put(f"rep{lab}W", f"{rep[key]['inf']['W']:.4f}", f"exp_c.json {rep['env']} {key}.inf.W")
    put(f"rep{lab}P", f"{rep[key]['inf']['p']:.4f}", f"exp_c.json {rep['env']} {key}.inf.p")
put("repHandW", f"{rep['hand']['W']:.4f}", "exp_c.json hand.W")
put("repHandP", f"{rep['hand']['p']:.4f}", "exp_c.json hand.p")
put("repCap", f"{rep['cap']:.4f}", "exp_c.json cap")

# ---------------------------------------------------------------- Experiment A
ea = json.load(open(RES / "exp_a.json"))
rows = ea["rows"]
put("aCPU", f"{ea['cpu_seconds'] / 3600:.2f}", "exp_a.json cpu_seconds")
put("aRows", str(len(rows)), "exp_a.json rows")
w6 = [r["mc_W"]["1000000"]["rel_err_mean"] * 100 for r in rows if "1000000" in r["mc_W"]]
w3 = [r["mc_W"]["1000"]["rel_err_mean"] * 100 for r in rows]
put("aWsixLo", f"{min(w6):.3f}", "mc_W[1e6].rel_err_mean min, %")
put("aWsixHi", f"{max(w6):.3f}", "mc_W[1e6].rel_err_mean max, %")
put("aWthreeLo", f"{min(w3):.2f}", "mc_W[1e3] min, %")
put("aWthreeHi", f"{max(w3):.2f}", "mc_W[1e3] max, %")
c6 = [r["mc_W"]["1000000"]["cpu_s_per_rep"] for r in rows if "1000000" in r["mc_W"]]
put("aWsixCPULo", f"{min(c6):.1f}", "mc_W[1e6].cpu_s_per_rep")
put("aWsixCPUHi", f"{max(c6):.1f}", "mc_W[1e6].cpu_s_per_rep")
te = [r["t_exact_s"] * 1e3 for r in rows]
put("aTexLo", f"{min(te):.2f}", "t_exact_s, ms")
put("aTexHi", f"{max(te):.2f}", "t_exact_s, ms")
uc = [r for r in rows if r["mech"] == "Uc_realizable" and "10000" in r["mc_p"]]
hand = [r for r in rows if r["mech"] == "hand" and "1000" in r["mc_p"]]
far = [r for r in rows if r["cap_margin"] < -0.01]
put("aUcN", str(len(uc)), "Uc rows with R=1e4")
put("aBiasLo", f"{min(r['mc_p']['10000']['bias'] for r in uc):+.4f}", "Uc mc_p[1e4].bias")
put("aBiasHi", f"{max(r['mc_p']['10000']['bias'] for r in uc):+.4f}", "Uc mc_p[1e4].bias")
put("aUcErrLo", f"{100 * min(r['mc_p']['10000']['decision_error'] for r in uc):.0f}", "Uc decision_error R=1e4, %")
put("aUcErrHi", f"{100 * max(r['mc_p']['10000']['decision_error'] for r in uc):.0f}", "same")
put("aHandErrLo", f"{100 * min(r['mc_p']['1000']['decision_error'] for r in hand):.0f}", "hand decision_error R=1e3, %")
put("aHandErrHi", f"{100 * max(r['mc_p']['1000']['decision_error'] for r in hand):.0f}", "same")
put("aHandN", str(len(hand)), "hand rows")
put("aFarErr", f"{100 * max(r['mc_p']['1000']['decision_error'] for r in far if '1000' in r['mc_p']):.0f}",
    "max decision_error R=1e3 for |margin|>0.01, %")
put("aFarN", str(len(far)), "rows with |margin|>0.01")
put("aMissLo", f"{100 * min(r['mc_p']['10000']['binding_missed'] for r in uc):.0f}", "Uc binding_missed R=1e4, %")
put("aMissHi", f"{100 * max(r['mc_p']['10000']['binding_missed'] for r in uc):.0f}", "same")
put("aUnobs", str(sum(r["n_infosets_exact"] - r["mc_p"]["100"]["n_observed_min"] for r in rows)),
    "sum over rows of (exact positive-prob info sets - min observed)")
pc4 = [r["mc_p_cpu_s"] / r["mc_p"]["10000"]["n_reps"] for r in uc]
put("aPfourCPULo", f"{min(pc4):.0f}", "Uc mc_p cpu per replication, s")
put("aPfourCPUHi", f"{max(pc4):.0f}", "same")
put("aReps", "30", "exp_a_mc.py REPS")

# ---------------------------------------------------------------- test U_c realizability audit
p5 = json.load(open(PHASE05))["rows"]
tuc = [r for r in p5 if r["kind"] == "test_Uc"]
hi = [r for r in tuc if r["k"] / r["N"] > 0.6]
put("tUcHighReal", f"{sum(r['realisable'] for r in hi)}/{len(hi)}", "phase05 p1_realizability.json test_Uc, k/N~0.70")
put("tUcLowReal", f"{sum(r['realisable'] for r in tuc if r not in hi)}/{len(tuc) - len(hi)}",
    "phase05 p1_realizability.json test_Uc, k/N~0.30")

# ---------------------------------------------------------------- write
def macro(k):
    return "\\num" + "".join(ch for ch in k if ch.isalpha())


lines = ["% Generated by tools/build_numbers.py -- do not edit by hand."]
seen = set()
for k, (v, _) in N.items():
    m = macro(k)
    assert m not in seen, m
    seen.add(m)
    lines.append(f"\\newcommand{{{m}}}{{{v}}}")
(SC / "numbers.tex").write_text("\n".join(lines) + "\n")
json.dump({k: dict(value=v, source=s, macro=macro(k)) for k, (v, s) in N.items()},
          open(SC / "numbers.json", "w"), indent=1)
print(len(N), "numbers written")
for k, (v, s) in N.items():
    print(f"{macro(k):22s} {v:>10s}   {s}")


# ---------------------------------------------------------------- Table: realizable frontier per env
def envlabel(e):
    return f"{e['N']} & {e['k']} & {e['delta']:.2f}"


tl = ["% Generated by tools/build_numbers.py from results/exp_b_merged.json -- do not edit.",
      "\\begin{tabular}{@{}rrr r cc c@{}}", "\\toprule",
      "$N$ & $k$ & $\\Delta$ & $k/N$ & $\\bar p=\\bar p_{\\mathrm{tol}}$ & $\\bar p=\\infty$ & relaxed \\\\",
      " & & & & [achieved, bound] & [achieved, bound] & grid \\\\", "\\midrule"]
for tag, envs in (("validation (pre-registered environments)", VAL), ("D70 (post hoc development)", D70)):
    tl.append(f"\\multicolumn{{7}}{{@{{}}l}}{{\\emph{{{tag}}}}} \\\\")
    for e in envs:
        c, i = lev(e, "cap_hand"), lev(e, "inf")
        f = lambda w: f"{rel_pct(e, w):+.2f}"
        tl.append(f"{envlabel(e)} & {e['kN']:.2f} & [{f(ach_env(e, c))}, {f(c['bnb_F']['ub'])}] & "
                  f"[{f(ach_env(e, i))}, {f(i['bnb_F']['ub'])}] & {f(i['U_R_grid'])} \\\\")
tl += ["\\bottomrule", "\\end{tabular}"]
(SC / "tab_frontier.tex").write_text("\n".join(tl) + "\n")
print("tab_frontier.tex written")
