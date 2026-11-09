"""Every number printed in the manuscript (tcns/body.tex) is produced here from saved result files
(experiments/results/*.json). Writes numbers.json (with the source of each value), numbers.tex
(LaTeX macros) and the table bodies tab_*.tex. No experiment is run.

Environment sets used:
  DEV  = Phase 3 development sets val, d70, e2, e3kN (80) + opened confirmation sets C (8), D (8)
         = the 96 environments of Phase 3 / 3.5; main results use d_L > 0 (57), the remaining 39
         (d_L = 0: 36, d_L < 0: 3) are reported as boundary / stress cases;
  E    = Phase 3.6 confirmation set (26, d_L > 0, evaluated once);
  RAND = Phase 3.5 random scan (1500 drawn, 1492 feasible; relaxed problem only; exploration)."""
import json
import pathlib

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
JC = HERE.parent
RES = JC.parent / "experiments" / "results"
NUM, SRC = {}, {}


def put(name, value, src, fmt=None):
    NUM[name] = value if fmt is None else (fmt % value)
    SRC[name] = src


def load(f):
    return json.load(open(RES / f))


# ------------------------------------------------------------------ DEV (96) : Phase 3 (v1) and v2
p3 = []
for s in ("val", "d70", "e2", "e3kN", "c"):
    p3 += [(s, r) for r in load(f"p3_compare_{s}.json")["rows"]]
p3 += [("d", r["compare"]) for r in load("p3_d_evaluation.json")["rows"]]
v2 = [r for r in load("p35_numerics.json")["rows"] if r["set"] != "timing"]
th = load("p35_locus_theory.json")["rows"]
assert len(p3) == len(v2) == len(th) == 96
rows = []
for (s, a), b, t in zip(p3, v2, th):
    assert [a["N"], a["k"]] == b["env"][:2] == t["env"][:2]
    dL = 0.10 - a["delta"]
    rows.append(dict(set=s, dL=dL, cls="pos" if dL > 1e-12 else ("zero" if abs(dL) <= 1e-12 else "neg"),
                     B=t["B_nonempty"], v1=a["levels"]["cap"]["methods"], v2=b["methods"], th=t, Wh=a["W_hand"], kN=a["kN"]))
pos = [r for r in rows if r["cls"] == "pos"]
put("devN", len(rows), "p3_compare_*.json, p3_d_evaluation.json")
put("devPosN", len(pos), "d_L = 0.10 - Delta > 0")
put("devZeroN", sum(r["cls"] == "zero" for r in rows), "d_L = 0")
put("devNegN", sum(r["cls"] == "neg" for r in rows), "d_L < 0")
put("devPosBN", sum(r["B"] for r in pos), "p35_locus_theory.json B_nonempty")
put("devBN", sum(r["B"] for r in rows), "p35_locus_theory.json")
put("devEmptyN", sum(not r["B"] for r in rows), "p35_locus_theory.json")
put("devEmptyNonPosN", sum((not r["B"]) and r["cls"] != "pos" for r in rows), "")


def gstats(rs, get):
    G = [100 * get(r)["G_vs_hand"] for r in rs if get(r).get("status") == "ok"]
    return np.mean(G), np.min(G), np.max(G)


def caps(rs, get):
    c = [get(r)["capture"] for r in rs if get(r).get("status") == "ok" and get(r).get("capture") is not None]
    return (np.mean(c), np.min(c)) if c else (np.nan, np.nan)


def gaps(rs, get, WF):
    return max((WF(r) - get(r)["W"]) / r["Wh"] for r in rs if get(r).get("status") == "ok")


# Table: main comparison (d_L > 0, 57 environments)
tab = []
methods = [("UNI", "v1", "UNI"), ("Attribute only", "v1", "ATTR"), ("$y$ only", "v1", "YONLY"),
           ("Deep Sets (saved)", "v1", "DEEPSETS"), ("Method 1", "v2", "M1"), ("Method 2", "v2", "M2"),
           ("Method 3", "v2", "M3"), ("\\texttt{solve\\_F} (attr.\\ + $y$)", "v2", "F")]
WF = lambda r: r["v2"]["F"]["W"]
for lab, ver, key in methods:
    get = (lambda r, ver=ver, key=key: r[ver].get(key, {}))
    ok = [r for r in pos if get(r).get("status") == "ok"]
    meets = sum(bool(get(r).get("meets", get(r).get("status") == "ok")) for r in ok)
    viol = [get(r)["violation"] for r in ok if ver == "v1" and get(r).get("violation", 0) > 0]
    m, lo, hi = gstats(ok, get)
    cm, cmin = caps(ok, get)
    g = gaps(ok, get, WF)
    tab.append((lab, len(ok), meets, m, lo, hi, cmin, g, max(viol) if viol else 0.0))
    put(f"main{key}Mean", m, f"{ver} {key}", "%.2f")
with open(JC / "tab_main.tex", "w") as f:
    for lab, n, meets, m, lo, hi, cmin, g, vmax in tab:
        capstr = "---" if (np.isnan(cmin) or not lab.startswith("Method")) else "%.3f" % cmin
        gstr = "%.1e" % g if g > 0 else "0"
        mstr = f"{meets}/{n}" + (f" (max viol.\\ {vmax:.3f})" if vmax > 0 else "")
        f.write(f"{lab} & {n} & {m:+.2f} & [{lo:+.2f}, {hi:+.2f}] & {capstr} & {gstr} & {mstr}\\\\\n")
SRC["tab_main.tex"] = "UNI/ATTR/YONLY/DEEPSETS: Phase 3 p3_compare (v1 pipeline); M1/M2/M3/F: p35_numerics.json (v2 pipeline)"
ds = [r for r in pos if r["v1"]["DEEPSETS"].get("status") == "ok"]
put("dsEvalN", len(ds), "DEEPSETS status ok (d_L>0)")
put("dsViolMin", min(r["v1"]["DEEPSETS"]["violation"] for r in ds), "", "%.3f")
put("dsViolMax", max(r["v1"]["DEEPSETS"]["violation"] for r in ds), "", "%.3f")
put("uniViolN", sum(not r["v1"]["UNI"]["meets"] for r in pos), "UNI violates pbar_tol")

# boundary / stress summary (v2)
for c in ("zero", "neg"):
    rs = [r for r in rows if r["cls"] == c]
    for key in ("M2", "M3", "F"):
        m, lo, hi = gstats(rs, lambda r, key=key: r["v2"][key])
        cm, cmin = caps(rs, lambda r, key=key: r["v2"][key])
        put(f"{c}{key}Mean", m, f"v2 {c}", "%.2f")
        put(f"{c}{key}CapMin", cmin, f"v2 {c}", "%.3f")

# ------------------------------------------------------------------ theory checks (DEV)
B = [r["th"] for r in rows if r["B"]]
put("thExactB", max(t["exact_on_B_maxabs_rel"] for t in B), "p35_locus_theory exact_on_B_maxabs_rel", "%.0e")
put("thSigmaDiff", max(abs(t["sigma"][0] - t["sigma"][1]) for t in (r["th"] for r in rows)), "sigma", "%.0e")
put("thPlateauMax", max(t["plateau"]["var_rel_measured"] for t in B), "plateau var measured", "%.1e")
put("thPlateauMin", min(t["plateau"]["var_rel_measured"] for t in B), "", "%.1e")
put("thGammaMax", max(t["cert"]["Gamma_rel"] for t in B), "cert Gamma_rel", "%.1e")
put("thGapRMax", max(t["gap_R_rel"] for t in B), "gap_R_rel", "%.1e")
put("thCertHolds", sum(t["cert"]["holds"] for t in B), "cert holds")
put("thTextInB", sum(t["cert"]["t_ext_in_Bbar"] for t in B), "t_ext in closure of B")
put("thTstarGap", max(t["cert"]["F_tstar_minus_UR_rel"] for t in B), "F(t*) - U_R", "%.0e")
put("thSlopeMin", min(min(t["slope_cond"].values()) for t in (r["th"] for r in rows) if t["slope_cond"]), "", "%.3f")
put("thTbTstarMax", max(abs(t["t_b"] - t["cert"]["t_star"]) for t in B), "|t_b - t*|", "%.2f")
put("thCOrigFail", sum(min(c["C1"], c["C2"]) < 0 for t in (r["th"] for r in rows) for c in t["conditions"]), "groups failing (C1),(C2)")
put("thCOrigHoldEnv", sum(t["C1C2_hold"] for t in (r["th"] for r in rows)), "envs where (C1),(C2) hold")
put("thCpHold", sum(t["C1pC2p_hold"] for t in (r["th"] for r in rows)), "envs where (C1'),(C2') hold")
put("thC1pMin", min(min(c["C1p"] for c in t["conditions"]) for t in (r["th"] for r in rows)), "", "%.2f")
put("thC2pMin", min(min(c["C2p"] for c in t["conditions"]) for t in (r["th"] for r in rows)), "", "%.2f")
ka = np.array([x for r in rows for x in r["th"]["kappa"]])
put("chiMin", ka.min(), "kappa (chi)", "%.3f"); put("chiMax", ka.max(), "", "%.3f")
Em = [r["th"] for r in rows if not r["B"]]
put("thEmptyTcGapMax", max(t["empty"]["gap_tc_rel"] for t in Em), "gap of clip(t_inf)", "%.0e")
put("thEmptyTbGapMax", max(t["empty"]["gap_tb_rel"] for t in Em), "gap of t_b", "%.1e")
put("thEmptyInSlack", sum(t["empty"]["t_inf_in_slack"] for t in Em), "t_inf inside slack interval")
with open(JC / "tab_gamma.tex", "w") as f:
    pass
# ------------------------------------------------------------------ random scan
rs = load("p35_random_scan.json")
S = rs["summary"]
put("rsN", S["n"], "p35_random_scan summary"); put("rsOk", S["ok"], "")
put("rsAllCond", S["all_conditions"], ""); put("rsB", S["B"], "")
put("rsC2pFail", S["ok"] - S["C2p"], "")
okr = [r for r in rs["rows"] if r["status"] == "ok"]
emp = [r for r in okr if not r["B"] and r["gap_tb_rel"] is not None and r["G_R_rel"] > 1e-3]
cE = [1 - r["gap_tb_rel"] / r["G_R_rel"] for r in emp]
put("rsEmptyShare", 100 * (len(okr) - S["B"]) / len(okr), "", "%.0f")
put("rsEmptyCapMed", float(np.median(cE)), "", "%.3f"); put("rsEmptyCapMin", float(np.min(cE)), "", "%.3f")
bb = [r for r in okr if r["B"] and r["gap_tb_rel"] is not None and r["G_R_rel"] > 1e-3]
cB = [1 - r["gap_tb_rel"] / r["G_R_rel"] for r in bb]
put("rsBCapMin", float(np.min(cB)), "", "%.3f")
put("rsBGapMax", S["max_gap_tb_B"], "", "%.1e")
put("rsTstarGap", S["max_gap_tstar_under_conditions"], "", "%.0e")

# ------------------------------------------------------------------ E (Phase 3.6)
Ed = load("p36_E_evaluation.json")
ER, H = Ed["rows"], Ed["hypotheses"]
put("EN", len(ER), "p36_E_evaluation.json")
put("EBN", sum(r["pred"]["B"] for r in ER), ""); put("EEmptyN", sum(not r["pred"]["B"] for r in ER), "")
put("EGRP", sum(r["branch"] == "GRP" for r in ER), "")
for lab, sub in (("B", [r for r in ER if r["pred"]["B"]]), ("Empty", [r for r in ER if not r["pred"]["B"]])):
    for key in ("M2", "M3", "F"):
        G = [100 * r["methods"][key]["G_vs_hand"] for r in sub]
        c = [r["methods"][key]["capture"] for r in sub if r["methods"][key]["capture"] is not None]
        g = [r["methods"][key]["gap_rel"] for r in sub]
        put(f"E{lab}{key}Mean", np.mean(G), "", "%.2f")
        put(f"E{lab}{key}CapMin", min(c), "", "%.3f")
        put(f"E{lab}{key}GapMax", max(g), "", "%.1e")
        put(f"E{lab}{key}GapMed", float(np.median(g)), "", "%.1e")
put("EHoneN", H["H1"]["n"], ""); put("EHoneA", H["H1"]["a"], ""); put("EHoneB", H["H1"]["b"], "")
put("EHtwoA", H["H2"]["a"], ""); put("EHtwoB", H["H2"]["b"], ""); put("EHtwoC", H["H2"]["c_gap"], "")
put("EHthree", H["H3"]["held"], "")
put("EHfourMax", H["H4"]["by_branch"]["ATTR"]["max_gap"], "", "%.2e")
put("EHfourMedDiff", H["H4"]["median_diff"], "", "%.1e")
put("EHsixMax", H["H6_theory"]["max_shortfall_rel"], "", "%.0e")
e17 = [r for r in ER if r["name"] == "E17"][0]
put("EseventeenGap", e17["methods"]["M3"]["gap_rel"], "E17 M3 gap", "%.2e")
put("EseventeenLam", e17["methods"]["M3"]["lambda"], "", "%.3f")
put("EseventeenLP", e17["methods"]["M3"]["lp_t_rule"], "", "%.3f")
put("EseventeenFR", (e17["U_R"] - e17["methods"]["F"]["W"]) / e17["W_hand"], "U_R - W_F at E17", "%.1e")
put("EseventeenCap", e17["methods"]["M3"]["capture"], "", "%.3f")
put("EuniMeets", sum(r["methods"]["UNI"]["meets"] for r in ER), "")
put("EuniViolMax", max(r["methods"]["UNI"]["violation"] for r in ER), "", "%.3f")
gam = [(r["pred"]["Gamma_abs"] / r["W_hand"], (r["U_R"] - r["F_tb"]) / r["W_hand"]) for r in ER if r["pred"]["B"]]
put("EGammaEq", sum(abs(a - b) <= 1e-9 for a, b in gam), "Gamma attained")
put("EGammaMin", min(a for a, b in gam), "", "%.1e"); put("EGammaMax", max(a for a, b in gam), "", "%.1e")
with open(JC / "tab_E.tex", "w") as f:
    for lab, sub in (("$\\mathcal B\\neq\\emptyset$", [r for r in ER if r["pred"]["B"]]), ("$\\mathcal B=\\emptyset$", [r for r in ER if not r["pred"]["B"]])):
        for key, name in (("M2", "Method 2"), ("M3", "Method 3"), ("F", "\\texttt{solve\\_F}")):
            G = [100 * r["methods"][key]["G_vs_hand"] for r in sub]
            c = [r["methods"][key]["capture"] for r in sub if r["methods"][key]["capture"] is not None]
            g = [r["methods"][key]["gap_rel"] for r in sub]
            st = sum(r["methods"][key]["stage"] == "repair" for r in sub)
            f.write(f"{lab if key == 'M2' else ''} & {name} & {len(sub)} & {np.mean(G):+.2f} & "
                    f"{'---' if key == 'F' else '%.3f' % min(c)} & {'---' if key == 'F' else '%.1e' % max(g)} & {'---' if key == 'F' else '%.1e' % np.median(g)} & {st}\\\\\n")
SRC["tab_E.tex"] = "p36_E_evaluation.json"
# ------------------------------------------------------------------ numerical guarantees (v2 + E)
an = load("analysis_p35.json")["guarantees"]
put("vtwoMech", an["n_mechanisms"], "analysis_p35 guarantees"); put("vtwoMarginMin", an["min_margin_double"], "", "%.2e")
put("vtwoHpDiff", an["max_abs_hp_minus_double_p"], "", "%.0e"); put("vtwoLP", an["max_lp_t_accepted"], "", "%.0e")
put("vtwoInd", an["max_induced_err"], "", "%.0e")
mE = [r["methods"][m] for r in ER for m in ("M2", "M3", "F")]
put("EMech", len(mE), ""); put("EMarginMin", min(m["margin_double"] for m in mE), "", "%.4e")
put("EFallback", sum(m["stage"] == "hand" for m in mE), "")
cost = load("analysis_p35.json")["margin_cost_rel"]
put("marginCostMax", max(abs(v["min"]) for v in cost.values()), "", "%.0e")
# ------------------------------------------------------------------ timing
tm = load("p35_numerics.json")["rows"]
T60 = [r for r in tm if r["set"] == "timing" and r["env"][0] == 60][0]["methods"]
put("timeMthreeRule", 1e3 * T60["M3"]["rule_wall_s"], "N=60", "%.2f")
put("timeFRule", T60["F"]["rule_wall_s"], "N=60", "%.1f")
put("timeFinish", T60["M3"]["finish_wall_s"], "N=60 incl. 50-digit", "%.2f")
pt = load("p3_timing.json")["rows"]
put("timeROneD", max(r["R1D_rule_s"] for r in pt), "p3_timing R1D", "%.2f")
put("timeOnline", 1e6 * max(r["online_construct_s"] for r in pt), "p3_timing", "%.0f")
# ------------------------------------------------------------------ scope check and Phase 4 (limitations)
sc = load("p36_scope_check.json")["summary"]
put("scopeGammaN", sum(v["n"] for k, v in sc.items() if k.startswith("gamma")), "")
put("scopeSizeN", sum(v["n"] for k, v in sc.items() if k.startswith("sizes")), "")
put("scopeErr", max(v["max_gap_pred"] for v in sc.values()), "", "%.0e")
a41 = load("p41_audit.json")
mp = a41["robustness"]["model_prices"]["stageB"]
put("pfourRealMthreeHalf", mp["real"]["kN=0.5"]["M3"]["diff_vs_hand_per_DER"][0], "model prices, real series", "%+.3f")
put("pfourIidMthreeHalf", mp["y_iid"]["kN=0.5"]["M3"]["diff_vs_hand_per_DER"][0], "", "%+.3f")
au = load("p4_data_audit.json")["variants"]["z_main|y_main"]["y"]
put("pfourLagL", au["L"]["P_y1_given_prev1"] - au["L"]["P_y1_given_prev0"], "", "%.2f")
put("pfourLagH", au["H"]["P_y1_given_prev1"] - au["H"]["P_y1_given_prev0"], "", "%.2f")
put("pfourDisp", au["L"]["dispersion_index"], "", "%.0f")
put("pfourRatio", load("p4_data_audit.json")["variants"]["z_main|y_main"]["price_ratio"], "", "%.2f")

with open(JC / "numbers.tex", "w") as f:
    for k, v in NUM.items():
        val = v if isinstance(v, str) else (str(v) if isinstance(v, (int, np.integer)) else "%.4g" % v)
        val = val.replace("e-0", "e-").replace("e+0", "e+")
        if "e" in val and not val.startswith("[") and any(ch.isdigit() for ch in val):
            mant, ex = val.split("e")
            val = f"{mant}\\times10^{{{int(ex)}}}"
        name = k
        for dg, w in zip("0123456789", ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")):
            name = name.replace(dg, w)
        f.write(f"\\newcommand{{\\n{name}}}{{\\ensuremath{{{val}}}}}\n")
json.dump(dict(values={k: (v if isinstance(v, (str, int)) else float(v)) for k, v in NUM.items()}, sources=SRC),
          open(JC / "numbers.json", "w"), indent=1, default=float)
print(len(NUM), "numbers")
for k, v in NUM.items():
    print(k, v)


# ------------------------------------------------------------------ market-design quantities (added)
def _more():
    out = {}
    pr = [r for r in pos]
    out["pbarOverRhoMean"] = float(np.mean([r["v2"]["M3"]["p_exact"] / 2.6 for r in pr]))
    out["pbarOverRhoMin"] = float(np.min([r["v2"]["M3"]["p_exact"] / 2.6 for r in pr]))
    out["pbarOverRhoMax"] = float(np.max([r["v2"]["M3"]["p_exact"] / 2.6 for r in pr]))
    sens = load("p3_compare_sens.json")["rows"]
    sp = [r for r in sens if 0.10 - r["delta"] > 1e-12]
    for lev, nm in (("0.01", "One"), ("0.02", "Two"), ("0.04", "Four")):
        out[f"sens{nm}F"] = float(np.mean([100 * r["levels"][lev]["methods"]["F"]["G_vs_hand"] for r in sp]))
        out[f"sens{nm}Mtwo"] = float(np.mean([100 * r["levels"][lev]["methods"]["M2"]["G_vs_hand"] for r in sp]))
    out["sensN"] = len(sp)
    capF = [r for r in sp]
    out["sensCapF"] = float(np.mean([100 * r["levels"]["cap"]["methods"]["F"]["G_vs_hand"] for r in capF])) if all("cap" in r["levels"] for r in capF) else None
    return out


with open(JC / "numbers.tex", "a") as f:
    for k, v in _more().items():
        if v is None:
            continue
        val = str(v) if isinstance(v, int) else "%.2f" % v
        f.write(f"\\newcommand{{\\n{k}}}{{\\ensuremath{{{val}}}}}\n")
        NUM[k] = val
        SRC[k] = ("p35_numerics.json, pool d_L>0 (57): Method 3 p*_exact / rho_1 (rho_1 = 2.6, gross high-regime price)"
                  if k.startswith("pbarOverRho") else
                  "p3_compare_sens.json, d_L>0 (17): mean gain over hand at p*_hand + level")


# ------------------------------------------------------------------ Method 3 version 3 (p37_method3_v3.json)
def _v3():
    d = load("p37_method3_v3.json")
    out = {}
    same = d["pool"] + d["timing"] + d["E"]
    out["vthreeSameN"] = len(same)
    out["vthreeSameMaxDiff"] = float(max(abs(r["dW_v3_minus_v2"]) for r in same))
    p4 = d["phase4"]
    out["vthreeFourN"] = len(p4)
    out["vthreeFourApplicable"] = sum(bool(r["applicable"]) for r in p4)
    out["vthreeFourHandVtwo"] = sum(r["v2"]["stage"] == "hand" for r in p4)
    out["vthreeFourHandVthree"] = sum(r.get("method") == "HAND" for r in p4)
    out["vthreeFourCert"] = sum(r["status"] == "ok" for r in p4)
    out["vthreeFourGapVtwo"] = float(max((r["W_F"] - r["v2"]["W"]) / r["W_hand"] for r in p4))
    out["vthreeFourGapVthree"] = float(max((r["W_F"] - r["W"]) / r["W_hand"] for r in p4))
    out["vthreeFourGainMax"] = float(max(r["dW_v3_minus_v2"] / r["W_hand"] for r in p4))
    st = d["stress"]
    below = [r for r in st if r["case"] == "below_hand"]
    out["vthreeStressN"] = len(below)
    out["vthreeStressHandRejected"] = sum(not r["hand_certified"] for r in below)
    out["vthreeStressCert"] = sum(r["status"] == "ok" for r in below)
    out["vthreeZeroNone"] = sum(r["status"] == "no_certified_mechanism" for r in st if r["case"] == "zero")
    out["vthreeWallPool"] = float(np.mean([r["wall_s"] for r in d["pool"]]))
    out["vthreeWallFour"] = float(np.mean([r["wall_s"] for r in p4]))
    return out


with open(JC / "numbers.tex", "a") as f:
    for k, v in _v3().items():
        if isinstance(v, (int, np.integer)):
            val = str(int(v))
        elif "Gap" in k or "Diff" in k or "Gain" in k:
            mant, ex = ("%.1e" % v).split("e") if v != 0 else ("0", "0")
            val = "0" if v == 0 else f"{mant}\\times10^{{{int(ex)}}}"
        else:
            val = "%.2f" % v
        f.write(f"\\newcommand{{\\n{k}}}{{\\ensuremath{{{val}}}}}\n")
        NUM[k] = val
        SRC[k] = "p37_method3_v3.json (Method 3 version 3 regression and fallback check, 2026-11-07)"
json.dump(dict(values={k: (v if isinstance(v, (str, int)) else float(v)) for k, v in NUM.items()}, sources=SRC),
          open(JC / "numbers.json", "w"), indent=1, default=float)


# ------------------------------------------------------------------ Proposition 9 (Phase 3.9, added 2026-11-07)
def _p39():
    d = load("phase39_derivative_validation.json")
    au = load("phase39_integration_audit.json")
    P = d["pool"]                                   # the 96 pool environments at the Method 3 level
    B = [r for r in P if r["regime"]["B"]]
    Em = [r for r in P if not r["regime"]["B"]]
    rat = [r["regime"]["dU"] / r["regime"]["zeta1k"] for r in B]
    out = {"pnineN": len(P), "pnineBN": len(B), "pnineEmptyN": len(Em),
           "pnineRatioMin": min(rat), "pnineRatioMax": max(rat),
           "pnineFirstMin": min(100 * r["regime"]["first"] / r["regime"]["dU"] for r in B),
           "pnineFirstMax": max(100 * r["regime"]["first"] / r["regime"]["dU"] for r in B),
           "pnineRemMax": max(100 * r["regime"]["rem"] / r["regime"]["dU"] for r in B),
           "pnineFDErr": max(r["err_formula_vs_fd5"] for r in B),
           "pnineEmptyRatioMax": max(r["regime"]["dU"] / r["regime"]["zeta1k"] for r in Em),
           "pnineHpN": len(d["hp"]), "pnineHpErr": max(h["rel_diff"] for h in d["hp"]),
           "pnineQgapMin": min(r["q"] - r["pbar"] for r in B), "pnineQgapMax": max(r["q"] - r["pbar"] for r in B),
           "pnineQgapMed": float(np.median([r["q"] - r["pbar"] for r in B])),
           "pnineValMin": min(r["regime"]["dU"] * 0.01 / r["W_hand"] * 100 for r in B),
           "pnineValMax": max(r["regime"]["dU"] * 0.01 / r["W_hand"] * 100 for r in B),
           "pnineMarginMax": max(1e-6 * r["regime"]["dU"] / r["W_hand"] for r in P),
           "pnineClipN": au["summary"]["tau_clip_n"], "pnineClipSuff": int(au["summary"]["tau_clip_sufficient"]),
           "pnineScanN": len(d["scans"])}
    fin = d["finite"]
    out["pnineIntErr"] = max(abs(L["dU_R"] - L["integral"]) / r["W_hand"] for r in fin for L in r["levels"].values())
    # like-for-like baseline of the enforcement sensitivity (Section VIII): the 17 sensitivity environments are
    # pool environments; their solve_F gain at pbar_tol in the same (Phase 3) pipeline as the sensitivity levels
    sens = [r for r in load("p3_compare_sens.json")["rows"] if 0.10 - r["delta"] > 1e-12]
    key = lambda r: (r["N"], r["k"], round(r["delta"], 6), round(r["delta_y"], 6), json.dumps(r["pz"]))
    p3k = {key(a): a for _, a in p3}
    base = []
    for r in sens:
        a = p3k[key(r)]
        assert abs(a["W_hand"] - r["W_hand"]) < 1e-12
        base.append(100 * a["levels"]["cap"]["methods"]["F"]["G_vs_hand"])
    out["sensBaseF"] = float(np.mean(base))
    out["sensLevelMinusTol"] = float(np.mean([r["levels"]["0.01"]["pbar"] - r["cap"] for r in sens]))
    return out


def _fmt(k, v):
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    if k in ("pnineFDErr", "pnineHpErr", "pnineMarginMax", "pnineIntErr"):
        mant, ex = ("%.1e" % v).split("e")
        return f"{mant}\\times10^{{{int(ex)}}}"
    if k.startswith("pnineQgap") or k == "sensLevelMinusTol":
        return "%.3f" % v
    if k in ("pnineFirstMin", "pnineFirstMax", "pnineRemMax"):
        return "%.1f" % v
    return "%.2f" % v


with open(JC / "numbers.tex", "a") as f:
    for k, v in _p39().items():
        val = _fmt(k, v)
        f.write(f"\\newcommand{{\\n{k}}}{{\\ensuremath{{{val}}}}}\n")
        NUM[k] = val
        SRC[k] = ("p3_compare_*.json (Phase 3 pipeline), the 17 environments of p3_compare_sens.json with d_L>0: "
                  "mean solve_F gain over hand at pbar_tol (like-for-like baseline of the sensitivity levels)"
                  if k.startswith("sens") else
                  "phase39_derivative_validation.json / phase39_integration_audit.json (Proposition 9; pool of 96 "
                  "environments at the Method 3 level, scans, 50-digit check, finite changes)")
json.dump(dict(values={k: (v if isinstance(v, (str, int)) else float(v)) for k, v in NUM.items()}, sources=SRC),
          open(JC / "numbers.json", "w"), indent=1, default=float)
