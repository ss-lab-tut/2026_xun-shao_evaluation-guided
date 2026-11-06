"""Phase 4, Stage A (phase4_protocol.md Sec. 3): model-consistent calibration to the Ausgrid / AEMO
data. Usage: p4_stageA.py [pilot|all]. Writes results/p4_stageA_{pilot,all}.json and, for the
Stage B environments, the constructed mechanisms results/p4_mechs_{pilot,all}.json."""
import json
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import calib as CA      # noqa: E402
import common as C      # noqa: E402
import design as D      # noqa: E402
import design35 as D3   # noqa: E402
import enf as E         # noqa: E402
import locus as LC      # noqa: E402
import opt as O         # noqa: E402

J = C.J
AUD = json.load(open(C.RES / "p4_data_audit.json"))
N = 20
DELTAS = (0.01, 0.03, 0.05, 0.08)
KN = (0.3, 0.5, 0.7)
VARIANTS = {"main": "z_main|y_main", "y_low": "z_main|y_low", "y_high": "z_main|y_high", "z_high": "z_high|y_main",
            "cb_unit": "z_main|y_main"}
STAGE_B = dict(variant="main", delta=0.03)


def calib_params(variant, season=None):
    v = AUD["variants"][VARIANTS[variant]]
    if season is None:
        P = dict(PZ=v["P_Z"], pL=v["y"]["L"]["p"], pH=v["y"]["H"]["p"], ratio=v["price_ratio"])
    else:
        s = v["seasons"][season]
        P = dict(PZ=s["P_Z"], pL=s["p_L"], pH=s["p_H"], ratio=s["price_ratio"])
    P["c_buy"] = v["midday_over_low"] if variant == "cb_unit" else None
    return P


def mech_to_json(mech):
    return [[list(m), [[float(p), [int(x) for x in c]] for p, c in lot]] for m, lot in mech.items()]


def run(variant, season, delta, kN, keep_mech=False):
    P = calib_params(variant, season)
    k = int(round(kN * N))
    with CA.patched(P["ratio"], P["c_buy"]):
        env = CA.make_env(N, k, delta, P["pL"], P["pH"], P["PZ"])
        groups = E.env_groups(env)
        pi_h, eh, which = O.hand_design(env, C.FROZEN)
        pi_h = np.asarray(pi_h, float)
        pbar = C.cap_of(eh["p"])
        pd = pbar - D3.MARGIN_V2
        Wh = eh["W"]
        rec = dict(variant=variant, season=season, delta=delta, kN=kN, N=N, k=k, params=P, W_hand=Wh, p_hand=eh["p"],
                   hand_binding=list(map(str, eh["binding"])), pbar=pbar, branch=which, methods={}, mechs={})
        cond = [LC.conditions(Gr) for Gr in groups]
        pb = pbar - D.MARGIN
        LL, LH = LC.Locus(groups[0], pb), LC.Locus(groups[1], pb)
        rec["conditions"] = dict(C1p=bool(all(c["C1p"] >= 0 for c in cond)), C2p=bool(all(c["C2p"] >= 0 for c in cond)),
                                 L=bool(max(LL.h0_star, LL.l1_star) <= pb and max(LH.h0_star, LH.l1_star) <= pb),
                                 C1p_slack=[c["C1p"] for c in cond], C2p_slack=[c["C2p"] for c in cond])
        for name, pi in (("UNI", np.full(4, env.k / env.N)), ("HAND", pi_h)):
            v = D3.verify(env, pi, pbar)
            mech = v.pop("_mech")
            if keep_mech:
                rec["mechs"][name] = mech_to_json(mech)
            rec["methods"][name] = dict(status="ok", W=v["W"], p_exact=v["p_exact"], hp_p_exact=v["hp_p_exact"],
                                        meets=bool(v["accepted"]), lp_t=v["lp_t"], binding=v["binding"], G_vs_hand=v["W"] / Wh - 1)
        rules = {"M2": lambda: D.method2(env, pd, pi_h, groups),
                 "M3": lambda: D3.method3(env, pd, pi_h, groups),
                 "F": lambda: D.solve_f(env, pd)}
        for name, f in rules.items():
            t0 = time.perf_counter()
            pi, info = f()
            t_rule = time.perf_counter() - t0
            if pi is None:
                rec["methods"][name] = dict(status="no_feasible_point")
                continue
            out = D3.finish_v2(env, np.asarray(pi, float), pi_h, pbar, keep_mech=True)
            mech = out.pop("_mech", None)
            if keep_mech and mech is not None:
                rec["mechs"][name] = mech_to_json(mech)
            out["rule_wall_s"] = t_rule
            out["info"] = {kk: vv for kk, vv in info.items() if kk != "groups"}
            out["group_kinds"] = [g["kind"] for g in info.get("groups", [])]
            if out["status"] == "ok":
                out["G_vs_hand"] = out["W"] / Wh - 1
                ev = J.evaluate(env, np.array(J.induced_pi(env, mech)))
                out["binding"] = list(map(str, ev["binding"]))
            rec["methods"][name] = out
        WF = rec["methods"]["F"].get("W")
        for m in rec["methods"].values():
            if m.get("status") == "ok" and WF is not None:
                m["gap_rel"] = (WF - m["W"]) / Wh
                m["capture"] = (m["W"] - Wh) / (WF - Wh) if WF - Wh >= 1e-3 * Wh else None
        info3 = rec["methods"]["M3"].get("info", {})
        rec["B_nonempty"] = info3.get("branch") == "B_nonempty"
        if rec["B_nonempty"]:
            rec["Gamma_rel"] = LC.gamma_bound(env, LL, LH, info3["t_balance"]) / Wh
        # references: no enforcement, attribute-only
        rF = O.solve_F(env, np.inf)
        rec["W_F_inf"] = float(J.evaluate(env, rF["pi"])["W"]) if rF is not None else None
        refs = {}
        for lab, pb_ in (("tol", pd), ("inf", np.inf)):
            pa, _ = D.attr_only(env, pb_, groups)
            refs[lab] = float(J.evaluate(env, pa)["W"]) if pa is not None else None
        rec["W_attr"] = refs
        if rec["W_F_inf"] is not None and refs["inf"] is not None and WF is not None and refs["tol"] is not None:
            voi_inf = rec["W_F_inf"] - refs["inf"]
            rec["VoI_inf_rel"] = voi_inf / Wh
            rec["VoI_tol_rel"] = (WF - refs["tol"]) / Wh
            rec["VoI_retained"] = (WF - refs["tol"]) / voi_inf if voi_inf > 1e-9 * Wh else None
        rec["G_inf_rel"] = (rec["W_F_inf"] - Wh) / Wh if rec["W_F_inf"] is not None else None
        rec["penalty_over_high_revenue"] = {m: rec["methods"][m]["p_exact"] / P["ratio"] for m in rec["methods"]
                                            if rec["methods"][m].get("status") == "ok"}
    return rec


def plan(which):
    if which == "pilot":
        return [("main", None, 0.03, 0.5)]
    out = [(v, None, d, kn) for v in VARIANTS for d in DELTAS for kn in KN]
    out += [("main", s, 0.03, kn) for s in ("winter", "spring", "summer", "autumn") for kn in KN]
    return out


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "pilot"
    t0 = time.process_time()
    rows, mechs = [], {}
    for v, s, d, kn in plan(which):
        keep = (v == STAGE_B["variant"] and s is None and abs(d - STAGE_B["delta"]) < 1e-12)
        r = run(v, s, d, kn, keep_mech=keep)
        if keep:
            mechs[f"kN={kn}"] = dict(env=dict(N=N, k=r["k"], delta=d, params=r["params"]), mechs=r.pop("mechs"),
                                     pbar=r["pbar"])
        else:
            r.pop("mechs")
        rows.append(r)
        M = r["methods"]
        print(v, s, d, kn, "B" if r["B_nonempty"] else "-", r["branch"], "hand p* %.4f" % r["p_hand"], r["hand_binding"],
              " ".join("%s:%s%+.3f%%" % (kk, m.get("stage", "") + ("" if m.get("meets", True) else "!viol"), 100 * m.get("G_vs_hand", np.nan))
                       for kk, m in M.items()), "VoI %.3f%% ret %s" % (100 * r.get("VoI_inf_rel", np.nan), r.get("VoI_retained")), flush=True)
    C.dump(dict(rows=rows, cpu_seconds=time.process_time() - t0), f"p4_stageA_{which}.json")
    C.dump(mechs, f"p4_mechs_{which}.json")
