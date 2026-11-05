"""Experiment B: the realizable W - p* frontier (docs/00_execution_declaration.md Sec. 4).

For each environment (validation 8, D70 8) and each of 12 enforcement levels p_bar:
  - grid search (t: 241 points, pi_g1: 241 points per group, faces included) over R and
    over F' (32 symmetric Border-type conditions), p* <= p_bar with the exact definition;
  - the best F' candidates are checked by the realizability LP (up to 200 candidates);
  - certified upper bounds over R and F' by interval branch and bound (60 s each);
  - for the realized point: the explicit mechanism, its Monte Carlo welfare (1e5 periods),
    p* on and off faces, the binding information set and its decomposition.
Usage: exp_b_frontier.py [val|d70|all]
"""
import hashlib
import json
import pathlib
import sys
import time

import numpy as np

HERE = pathlib.Path(__file__).resolve()
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
import jr_core as J      # noqa: E402
import jr_bounds as B    # noqa: E402
import jr_sim as SIM     # noqa: E402
import evaluator as H    # noqa: E402

BUDGET = 8 * 3600.0
N_T = N_U = 241
TOPK = 200
frozen = json.load(open(ROOT.parents[1] / "release/artifacts/frozen_hand_design.json"))
VAL = [(N, k, d) for (N, k) in [(10, 4), (10, 6), (14, 5), (14, 9)] for d in (0.03, 0.05)]
D70 = [(N, k, d) for (N, k) in [(10, 7), (14, 10), (16, 11), (30, 21)] for d in (0.03, 0.05)]


def hand_design(env):
    N, k, nL, nH = env.N, env.k, env.nL, env.nH
    degr = np.array([env.degr[0]] * nL + [env.degr[1]] * nH)
    pia = H.pi_attribute_weighted(N, k, degr, frozen["beta_star"])
    pa = np.array([pia[0], pia[0], pia[-1], pia[-1]])
    kL = int(np.clip(int(round(frozen["rho_star"] * k)), max(0, k - nH), min(k, nL)))
    pg = np.array([kL / nL, kL / nL, (k - kL) / nH, (k - kL) / nH])
    ea, eg = J.evaluate(env, pa), J.evaluate(env, pg)
    return (pa, ea, "ATTR") if ea["W"] >= eg["W"] else (pg, eg, "GRP")


def group_grid(env, m, g, ts):
    """W, p_exact, p_limit, pi0, pi1 on (t, u) with u = pi_g1 grid."""
    n = env.nL if g == 0 else env.nH
    s = (ts / n) if g == 0 else ((env.k - ts) / n)
    p = m.p
    u = np.linspace(0, 1, N_U)
    S_, U = np.meshgrid(s, u, indexing="ij")
    pi0 = (S_ - p * U) / (1 - p)
    pi0 = np.where(np.abs(pi0) < 1e-12, 0.0, np.where(np.abs(pi0 - 1) < 1e-12, 1.0, pi0))
    valid = (pi0 >= 0) & (pi0 <= 1)
    a = p * (1 - U)
    W = m.W[0].value(S_, a) / m.W[1].value(S_, a)
    E = [m.E[z][0].value(S_, a) / m.E[z][1].value(S_, a) for z in (0, 1)]
    pex = np.zeros_like(W)
    plim = np.zeros_like(W)
    for I in m.infosets:
        gain = I["c"] + I["sig"] * J.G * E[I["z"]]
        plim = np.maximum(plim, gain)
        if I["z"] == 1:
            pr = (pi0 if I["rec"] else 1 - pi0) if I["y"] == 0 else (U if I["rec"] else 1 - U)
            gain = np.where(pr > 0, gain, -np.inf)
        pex = np.maximum(pex, gain)
    return dict(W=W, pex=pex, plim=plim, pi0=pi0, pi1=U, valid=valid)


def run_env(Nk, budget_left):
    N, k, d = Nk
    env = J.Env(N, k, d, 0.025)
    t0 = time.process_time()
    models = [B.GroupModel(env, g) for g in (0, 1)]
    pi_h, eh, which = hand_design(env)
    cap = min(1.02 * eh["p"], eh["p"] + 0.005)
    uni = J.evaluate(env, np.full(4, k / N))
    tlo, thi = max(0.0, k - env.nH), min(float(k), float(env.nL))
    ts = np.linspace(tlo, thi, N_T)
    GL, GH = group_grid(env, models[0], 0, ts), group_grid(env, models[1], 1, ts)
    rows = B.border_rows(env)
    # R grid optimum (p = inf) to place the intermediate levels
    best_inf = -np.inf
    p_at_best = None
    for i in range(N_T):
        Wp = env.nL * GL["W"][i][:, None] + env.nH * GH["W"][i][None, :]
        ok = GL["valid"][i][:, None] & GH["valid"][i][None, :]
        Wp = np.where(ok, Wp, -np.inf)
        j = np.unravel_index(np.argmax(Wp), Wp.shape)
        if Wp[j] > best_inf:
            best_inf = Wp[j]
            p_at_best = max(GL["pex"][i][j[0]], GH["pex"][i][j[1]])
    levels = [("UNI", uni["p"]), ("hand", eh["p"]), ("cap_hand", cap)] + \
        [(f"mid{q}", float(v)) for q, v in enumerate(np.linspace(cap, p_at_best, 10)[1:-1])] + \
        [("inf", np.inf)]
    # candidate collection
    candR = {lv: (-np.inf, None) for lv, _ in levels}
    candF = {lv: [] for lv, _ in levels}
    face_jump_points = 0
    for i in range(N_T):
        Wp = env.nL * GL["W"][i][:, None] + env.nH * GH["W"][i][None, :]
        ok = GL["valid"][i][:, None] & GH["valid"][i][None, :]
        pex = np.maximum(GL["pex"][i][:, None], GH["pex"][i][None, :])
        plim = np.maximum(GL["plim"][i][:, None], GH["plim"][i][None, :])
        face_jump_points += int((ok & (plim - pex > 1e-12)).sum())
        piL0, piL1 = GL["pi0"][i][:, None], GL["pi1"][i][:, None]
        piH0, piH1 = GH["pi0"][i][None, :], GH["pi1"][i][None, :]
        bord = np.ones_like(ok)
        for coef, lo, hi in rows:
            v = coef[0] * piL0 + coef[1] * piL1 + coef[2] * piH0 + coef[3] * piH1
            bord &= (v >= lo - 1e-9) & (v <= hi + 1e-9)
        for lv, pb in levels:
            mR = ok & (pex <= pb + 1e-12)
            if mR.any():
                WR = np.where(mR, Wp, -np.inf)
                j = np.unravel_index(np.argmax(WR), WR.shape)
                if WR[j] > candR[lv][0]:
                    candR[lv] = (float(WR[j]), (i, j[0], j[1]))
            mF = mR & bord
            if mF.any():
                WF = np.where(mF, Wp, -np.inf).ravel()
                top = np.argpartition(-WF, min(TOPK, WF.size - 1))[:TOPK]
                for f in top:
                    if np.isfinite(WF[f]):
                        candF[lv].append((float(WF[f]), i, *np.unravel_index(f, Wp.shape)))

    def pi_of(i, jL, jH):
        return np.array([GL["pi0"][i][jL], GL["pi1"][i][jL], GH["pi0"][i][jH], GH["pi1"][i][jH]])

    out = dict(env=env.name(), N=N, k=k, delta=d, kN=k / N, hand=dict(pi=pi_h.tolist(), W=eh["W"], p=eh["p"], which=which),
               cap=cap, uni=dict(W=uni["W"], p=uni["p"]), p_at_R_grid_max=float(p_at_best),
               face_jump_grid_points=face_jump_points, levels=[])
    rng = np.random.default_rng(abs(hash((N, k, d))) % 2**32)
    for lv, pb in levels:
        rec = dict(level=lv, pbar=pb)
        WRg, locR = candR[lv]
        rec["U_R_grid"] = WRg
        piR = pi_of(*locR) if locR else None
        rec["U_R_grid_pi"] = None if piR is None else piR.tolist()
        cands = sorted(candF[lv], key=lambda c: -c[0])
        rec["n_F_candidates"] = len(cands)
        chosen = None
        tried = 0
        for c in cands[:TOPK]:
            tried += 1
            pi = pi_of(c[1], c[2], c[3])
            t_lp, r = J.realizability_lp(env, pi, return_r=True)
            if t_lp <= 1e-7:
                chosen = (pi, t_lp, r)
                break
        rec["lp_candidates_tried"] = tried
        if chosen is None:
            rec["L_F_grid"] = None
        else:
            pi, t_lp, r = chosen
            ev = J.evaluate(env, pi, "exact")
            evl = J.evaluate(env, pi, "limit")
            mech = J.construct(env, r)
            okm, _ = J.check_mechanism(env, mech)
            ipi = J.induced_pi(env, mech)
            ev_ind = J.evaluate(env, ipi, "exact")
            mcW, mcSE = SIM.simulate_welfare(env, SIM.Mechanism(env, mech), 100000, rng)
            g = 0 if ev["binding"][0] == "L" else 1
            grp = ev["L"] if g == 0 else ev["H"]
            I = ev["binding"][1:]
            rec.update(L_F_grid=ev["W"], pi=pi.tolist(), p_exact=ev["p"], p_limit=evl["p"],
                       on_face=bool(((pi == 0) | (pi == 1)).any()), lp_distance=t_lp,
                       exactly_k=bool(okm), induced_pi_err=float(np.abs(ipi - pi).max()),
                       W_induced=ev_ind["W"], p_induced=ev_ind["p"],
                       mc_W=float(mcW[0]), mc_se=float(mcSE[0]),
                       mc_z=float((mcW[0] - ev_ind["W"]) / mcSE[0]),
                       binding=dict(group="LH"[g], x=I[0], z=I[1], y=I[2], rec=I[3],
                                    gain=grp["gains"][I],
                                    immediate=[q["c"] for q in models[g].infosets if q["key"] == I][0],
                                    compliance_value=J.compliance_value(env, grp, g, I[1])),
                       lottery_sizes=int(sum(len(v) for v in mech.values())),
                       mechanism=None)
            if lv in ("cap_hand", "inf"):
                rec["mechanism"] = {f"{m[0]},{m[1]}": [(float(p_), [int(x) for x in c]) for p_, c in lot]
                                    for m, lot in mech.items()}
        # certified upper bounds
        incR = (WRg, piR) if piR is not None else None
        bR = B.bnb(env, models, pbar=pb, border=False, time_limit=60.0, rtol=2e-5, incumbent=incR)
        incF = (rec["L_F_grid"], np.array(rec["pi"])) if rec.get("L_F_grid") is not None else None
        bF = B.bnb(env, models, pbar=pb, border=True, time_limit=60.0, rtol=2e-5, incumbent=incF)
        if bF["lb_pi"] is not None:
            tF, _ = J.realizability_lp(env, np.array(bF["lb_pi"]))
            bF["lb_lp_distance"] = tF
        rec["bnb_R"] = bR
        rec["bnb_F"] = bF
        out["levels"].append(rec)
        print(f"  {env.name()} {lv:<9} pbar={pb:.4f} U_Rgrid={WRg:.6f} L_F={rec.get('L_F_grid')} "
              f"UB_R={bR['ub']:.6f}({bR['status']}) UB_F={bF['ub']:.6f}({bF['status']}) "
              f"LB_F*={bF['lb']:.6f} face={rec.get('on_face')} pex/plim={rec.get('p_exact')}/{rec.get('p_limit')}",
              flush=True)
        if time.process_time() - t0 > budget_left:
            out["stopped"] = "budget"
            break
    out["cpu_seconds"] = time.process_time() - t0
    return out


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    envs = (VAL if which in ("val", "all") else []) + (D70 if which in ("d70", "all") else [])
    if len(sys.argv) > 3:                      # optional slice for parallel processes
        envs = envs[int(sys.argv[2]):int(sys.argv[3])]
        which = f"{which}_{sys.argv[2]}_{sys.argv[3]}"
    T0 = time.process_time()
    res = dict(meta=dict(date=time.strftime("%Y-%m-%d %H:%M:%S"), which=which,
                         code_sha=hashlib.sha256(HERE.read_bytes()).hexdigest()[:16],
                         core_sha=hashlib.sha256((ROOT / "src/jr_core.py").read_bytes()).hexdigest()[:16],
                         bounds_sha=hashlib.sha256((ROOT / "src/jr_bounds.py").read_bytes()).hexdigest()[:16],
                         declaration="docs/00_execution_declaration.md Sec. 4"), envs=[])
    out_path = ROOT / "results" / f"exp_b_{which}.json"
    # D70 ordered so that the largest N is cut first on budget
    for Nk in envs:
        left = BUDGET - (time.process_time() - T0)
        if left <= 0:
            res["stopped"] = f"budget before {Nk}"
            break
        print(Nk, flush=True)
        res["envs"].append(run_env(Nk, left))
        res["cpu_seconds"] = time.process_time() - T0
        json.dump(res, open(out_path, "w"), indent=1, default=float)
    print("cpu", time.process_time() - T0)


if __name__ == "__main__":
    main()
