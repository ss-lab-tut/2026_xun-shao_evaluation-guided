"""Structural checks A-E on the confirmation set C (protocol Sec. 6.4, added 2026-11-06 before opening C).
Complements confirm_c.py (which scores the frozen G_cap rule) and uses the same eight environments.

Three stages, run separately and in order:
  confirm_c_structural.py rules     derives the frozen coefficients from E2/E3/E4 result files only
                                    (no C environment is evaluated) and writes results/c_structural_rules.json.
  confirm_c_structural.py predict   evaluates the hand design (and UNI) on C only, applies the rules and writes
                                    results/c_structural_predictions.json. Commit both files before stage 3.
  confirm_c_structural.py evaluate  refuses to run unless both files are committed and unchanged; computes the
                                    W - p* frontier of every C environment, scores A-E and writes
                                    results/c_structural_evaluation.json. Run once.

Frozen rules and criteria (fixed before opening C; see experiment_protocol.md Sec. 6.4):
  A  slack S = p_L - p_H at the hand design.
     primary:   S_pred = (a_def * Delta + b_def * delta_y) * (1 + c01 * (P01 - 0.20) + c11 * (P11 - 0.65)),
                a_def, b_def from the E3 grid (default P_Z, N=20, k=14, no intercept),
                c01, c11 from the E3 P_Z sweep (ratio to the default P_Z at the same Delta, delta_y).
     secondary: S_pred2 = mean of the default and test E3 coefficients (no P_Z adjustment).
     pass:      |S_pred - S| / S <= 0.10.
  B  normalized frontier Phi = U_F(pbar) / U_F(inf) for the pairs (C1, C2) and (C3, C4), which differ only in
     delta_y: pass if the maximum difference on the overlap of their pbar ranges is <= 0.0036 and the
     difference of W_hand / U_F(inf) is <= 0.0011 (both twice the E2 maximum, 0.0018 and 0.00056).
  C  p_eq = the pbar at which U_F(pbar) = W_hand (bisection on solve_F). Prediction with the actual hand slack S:
     p_hand - p_eq = 0.484 * S + 0.0004 (coefficients from analysis_e4_frontier_shift.json, not re-estimated).
     pass: |error| <= 0.002.
  D  (i) the frozen G_cap rule of confirm_c.py (scored there);
     (ii) frontier transfer within the pairs: G_pred(X) = Phi_Y(cap_X) / Phi_Y(p_eq_pred_X) - 1, where Y is the
     partner of X, Phi_Y = 1 above Y's p_top, and p_eq_pred_X is the C-rule prediction. pass: |G_pred - G_cap| <= 0.0010.
  E  the binding information set is (x=1, y=1, z=*, rec=HOLD) for every binding group at the hand design, at the
     capped optimum and at every level of the frontier. pass: no exception.
  Environments with k/N < 0.5 (C7, C8) are outside the range the rules were derived from (k/N ~ 0.7);
  they are scored with the same criteria and reported separately as extrapolation.
"""
import hashlib
import json
import pathlib
import subprocess
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common as C      # noqa: E402
import enf as E         # noqa: E402
import opt as O         # noqa: E402
from confirm_c import C_ENVS  # noqa: E402

J = C.J
RULES = C.RES / "c_structural_rules.json"
PRED = C.RES / "c_structural_predictions.json"
PAIRS = {"C1": "C2", "C2": "C1", "C3": "C4", "C4": "C3"}
NLEV = 25
TOL = dict(A=0.10, B_phi=0.0036, B_hand=0.0011, C=0.002, D=0.0010)


def slack_of(rec):
    g = rec["hand"]["groups"]
    return g[0]["p"] - g[1]["p"]


def rules():
    if RULES.exists():
        sys.exit("c_structural_rules.json exists; rules are fixed once")
    grid = json.load(open(C.RES / "e3_grid.json"))["rows"]
    coef = {}
    for name, pz in (("def", C.PZ_DEF), ("test", C.PZ_TEST)):
        rs = [r for r in grid if np.allclose(r["pz"], pz)]
        X = np.array([[r["delta"], r["delta_y"]] for r in rs])
        y = np.array([slack_of(r) for r in rs])
        b, *_ = np.linalg.lstsq(X, y, rcond=None)
        coef[name] = dict(a=float(b[0]), b=float(b[1]), n=len(rs),
                          max_abs_resid=float(np.abs(X @ b - y).max()))
    pzr = json.load(open(C.RES / "e3_pz.json"))["rows"]
    base = {(r["delta"], r["delta_y"]): slack_of(r) for r in pzr if np.allclose(r["pz"], C.PZ_DEF)}
    X = np.array([[r["pz"][0][1] - 0.20, r["pz"][1][1] - 0.65] for r in pzr])
    y = np.array([slack_of(r) / base[(r["delta"], r["delta_y"])] - 1 for r in pzr])
    c, *_ = np.linalg.lstsq(X, y, rcond=None)
    shift = json.load(open(C.RES / "analysis_e4_frontier_shift.json"))["summary"]["waste_vs_slack"]
    out = dict(doc=__doc__, slack=coef, pz_factor=dict(c01=float(c[0]), c11=float(c[1]), n=len(pzr),
                                                       max_abs_resid=float(np.abs(X @ c - y).max())),
               waste_vs_slack_estimated=shift, waste_rule_used=[0.484, 0.0004], tolerances=TOL)
    C.dump(out, RULES.name)
    print(json.dumps({k: v for k, v in out.items() if k != "doc"}, indent=1))


def committed(path):
    rel = path.relative_to(C.REPO)
    st = subprocess.run(["git", "-C", str(C.REPO), "status", "--porcelain", "--", str(rel)],
                        capture_output=True, text=True).stdout.strip()
    tracked = subprocess.run(["git", "-C", str(C.REPO), "ls-files", "--error-unmatch", str(rel)],
                             capture_output=True).returncode == 0
    return tracked and not st


def predict():
    if not committed(RULES):
        sys.exit("c_structural_rules.json must be committed first")
    if PRED.exists():
        sys.exit("c_structural_predictions.json exists; predictions are made once")
    R_ = json.load(open(RULES))
    cd, ct, f = R_["slack"]["def"], R_["slack"]["test"], R_["pz_factor"]
    rows = []
    for name, N, k, d, dy, pz in C_ENVS:
        env = C.make_env(N, k, d, dy, pz)
        pi_h, eh, which = O.hand_design(env, C.FROZEN)
        uni = J.evaluate(env, np.full(4, env.k / env.N), mode="limit")
        pbar = C.cap_of(eh["p"])
        hg = [C.group_state(env, g, s, a, pbar) for g, (s, a) in enumerate(C.sa_from_pi(env, pi_h))]
        S = hg[0]["p"] - hg[1]["p"]
        S1 = (cd["a"] * d + cd["b"] * dy) * (1 + f["c01"] * (pz[0][1] - 0.20) + f["c11"] * (pz[1][1] - 0.65))
        S2 = 0.5 * (cd["a"] + ct["a"]) * d + 0.5 * (cd["b"] + ct["b"]) * dy
        rows.append(dict(env=name, N=N, k=k, kN=k / N, delta=d, delta_y=dy, pz=pz, in_range=k / N >= 0.5,
                         hand=dict(W=eh["W"], p=eh["p"], groups=hg), uni=dict(W=uni["W"], p=uni["p"]), cap=pbar,
                         S_actual=S, S_pred=S1, S_pred_secondary=S2,
                         p_eq_pred=eh["p"] - 0.484 * S - 0.0004))
    C.dump(dict(rules_sha256=hashlib.sha256(RULES.read_bytes()).hexdigest(), rows=rows), PRED.name)
    print("written", PRED, "- commit it before 'evaluate'")


def frontier(env, eh, uni, S):
    R = O.Realizer(env)
    rF_inf = O.solve_F(env, np.inf, R=R)
    GL, GH = E.env_groups(env)
    p_top = float(max(GL.p_limit(rF_inf["sL"], rF_inf["aL"]), GH.p_limit(rF_inf["sH"], rF_inf["aH"])))
    p_lo = min(uni["p"], eh["p"]) - 0.02 - S
    levels = []
    for pb in np.linspace(p_lo, p_top, NLEV):
        rF = O.solve_F(env, pb, R=R)
        rec = dict(pbar=float(pb), U_F=None if rF is None else rF["W"])
        if rF is not None:
            sets = []
            for g, (s, a) in enumerate(((rF["sL"], rF["aL"]), (rF["sH"], rF["aH"]))):
                gn = E.Group(env, g).gains(s, a)
                j = int(np.argmax(gn))
                if gn[j] >= pb - 1e-6:
                    sets.append(list(E.INFOSETS[j]))
            rz = O.realize(env, rF["pi"])
            rec.update(binding_sets=sets, exactly_k=rz["exactly_k"], meets=bool(rz["p_exact"] <= pb + 1e-9))
        levels.append(rec)
    # p_eq by bisection on U_F(pbar) = W_hand in [p_lo, p_hand]
    UF = lambda pb: (lambda r: -np.inf if r is None else r["W"])(O.solve_F(env, pb, R=R))
    lo, hi = p_lo, eh["p"]
    p_eq, note = None, None
    if UF(lo) >= eh["W"]:
        note = "U_F(p_lo) >= W_hand: p_eq below the searched range"
    elif UF(hi) < eh["W"]:
        note = "U_F(p_hand) < W_hand"
    else:
        for _ in range(20):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if UF(mid) < eh["W"] else (lo, mid)
        p_eq = 0.5 * (lo + hi)
    return dict(U_F_inf=rF_inf["W"], p_top=p_top, levels=levels, p_eq=p_eq, p_eq_note=note)


def phi_at(fr, pb):
    P = np.array([x["pbar"] for x in fr["levels"] if x["U_F"] is not None])
    U = np.array([x["U_F"] for x in fr["levels"] if x["U_F"] is not None]) / fr["U_F_inf"]
    if pb < P[0]:
        return None
    return 1.0 if pb >= fr["p_top"] else float(np.interp(pb, P, U))


def evaluate():
    if not (committed(RULES) and committed(PRED)):
        sys.exit("rules and predictions must be committed and unchanged before evaluation")
    ev = C.RES / "c_structural_evaluation.json"
    if ev.exists():
        sys.exit("c_structural_evaluation.json exists; C is evaluated once")
    pred = {r["env"]: r for r in json.load(open(PRED))["rows"]}
    t0 = time.process_time()
    fr = {}
    for name, N, k, d, dy, pz in C_ENVS:
        p = pred[name]
        env = C.make_env(N, k, d, dy, pz)
        t1 = time.process_time()
        fr[name] = frontier(env, p["hand"], p["uni"], p["S_actual"])
        fr[name]["cpu_s"] = time.process_time() - t1
        print(name, f"cpu={fr[name]['cpu_s']:.0f}s", flush=True)
    rows = []
    for name, N, k, d, dy, pz in C_ENVS:
        p, f = pred[name], fr[name]
        r = dict(env=name, in_range=p["in_range"])
        # A
        r["A"] = dict(S=p["S_actual"], S_pred=p["S_pred"], rel_err=(p["S_pred"] - p["S_actual"]) / p["S_actual"],
                      S_pred_secondary=p["S_pred_secondary"],
                      rel_err_secondary=(p["S_pred_secondary"] - p["S_actual"]) / p["S_actual"])
        r["A"]["pass"] = bool(abs(r["A"]["rel_err"]) <= TOL["A"])
        # C
        waste = None if f["p_eq"] is None else p["hand"]["p"] - f["p_eq"]
        r["C"] = dict(p_hand=p["hand"]["p"], p_eq=f["p_eq"], p_eq_pred=p["p_eq_pred"], note=f["p_eq_note"],
                      waste=waste, waste_pred=0.484 * p["S_actual"] + 0.0004,
                      err=None if waste is None else waste - (0.484 * p["S_actual"] + 0.0004),
                      implied_coefficient=None if waste is None else (waste - 0.0004) / p["S_actual"])
        r["C"]["pass"] = None if waste is None else bool(abs(r["C"]["err"]) <= TOL["C"])
        # E
        hand_sets = [g["binding"] for g in p["hand"]["groups"] if g["p"] >= p["hand"]["p"] - 1e-9]
        lev_sets = [s for x in f["levels"] if x["U_F"] is not None for s in x["binding_sets"]]
        ok = lambda s: s[0] == 1 and s[1] == 1 and s[3] == 0
        r["E"] = dict(hand_binding_sets=hand_sets, n_frontier_binding=len(lev_sets),
                      n_frontier_exceptions=sum(not ok(s) for s in lev_sets),
                      exceptions=[s for s in lev_sets if not ok(s)])
        r["E"]["pass"] = bool(all(ok(s) for s in hand_sets) and r["E"]["n_frontier_exceptions"] == 0)
        r["frontier_checks"] = dict(all_exactly_k=all(x["exactly_k"] for x in f["levels"] if x["U_F"] is not None),
                                    all_meet=all(x["meets"] for x in f["levels"] if x["U_F"] is not None))
        rows.append(r)
    byname = {r["env"]: r for r in rows}
    # B and D(ii) on the pairs
    pairs = []
    for a, b in (("C1", "C2"), ("C3", "C4")):
        fa, fb = fr[a], fr[b]
        lo = max(fa["levels"][0]["pbar"], fb["levels"][0]["pbar"])
        hi = min(fa["p_top"], fb["p_top"])
        grid = np.linspace(lo, hi, 200)
        diff = max(abs(phi_at(fa, x) - phi_at(fb, x)) for x in grid)
        hd = abs(pred[a]["hand"]["W"] / fa["U_F_inf"] - pred[b]["hand"]["W"] / fb["U_F_inf"])
        pairs.append(dict(pair=[a, b], overlap=[float(lo), float(hi)], max_phi_diff=float(diff), hand_ratio_diff=float(hd),
                          pass_=bool(diff <= TOL["B_phi"] and hd <= TOL["B_hand"])))
    for x, y in PAIRS.items():
        p = pred[x]
        num, den = phi_at(fr[y], p["cap"]), phi_at(fr[y], p["p_eq_pred"])
        byname[x]["D_transfer"] = dict(partner=y, phi_cap=num, phi_peq=den,
                                       G_pred=None if (num is None or den is None) else num / den - 1)
    # G_cap itself comes from confirm_c.py's evaluation (c_evaluation.json), read here if present
    cev = C.RES / "c_evaluation.json"
    if cev.exists():
        gc = {r["env"]: r["G_cap"] for r in json.load(open(cev))["rows"]}
        for x in PAIRS:
            dd = byname[x]["D_transfer"]
            dd["G_cap"] = gc[x]
            dd["err"] = None if dd["G_pred"] is None else dd["G_pred"] - gc[x]
            dd["pass"] = None if dd["G_pred"] is None else bool(abs(dd["err"]) <= TOL["D"])
    out = dict(rules_sha256=hashlib.sha256(RULES.read_bytes()).hexdigest(),
               predictions_sha256=hashlib.sha256(PRED.read_bytes()).hexdigest(), tolerances=TOL,
               rows=rows, pairs=pairs, frontiers=fr, cpu_seconds=time.process_time() - t0)
    C.dump(out, ev.name)
    for r in rows:
        print(r["env"], "A", r["A"]["pass"], round(r["A"]["rel_err"], 4), "C", r["C"]["pass"], r["C"]["err"],
              "E", r["E"]["pass"], r.get("D_transfer"))
    print(pairs)


if __name__ == "__main__":
    {"rules": rules, "predict": predict, "evaluate": evaluate}[sys.argv[1]]()
