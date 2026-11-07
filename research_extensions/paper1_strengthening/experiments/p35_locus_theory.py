"""Phase 3.5, Secs. 1-2: the closed-form structure of theory/proofs.md Secs. 11-13 checked on all 96
environments of Phase 3 (dev, C, D) at pbar_tol (src/locus.py holds the formulas).

  * Proposition 8: on the binding locus h1 = pbar, w_g(s) = K_g + sigma s - H_g(s) with sigma common
    to the two groups and H_g = O(kappa_g^2), kappa_g = 1 - eps_g/(gamma e_g) (discount gap).
  * Proposition 9: W_ext (both groups on their extended loci) >= F(t) at every feasible t, with
    equality on the both-bind region B; Gamma = max W_ext - W_ext(t_b) bounds the gap of t_b.
  * Theorem 2: under (L) and (S), the relaxed optimum is t* = clip(t_ext, B), t_ext in closed form.
  * Proposition 11 (B empty): F <= F_free, equality on the slack interval; under (S) the optimum is
    clip(t_inf, slack interval).
Also the uniform conditions (C1'), (C2') and the locus condition (L). Writes results/p35_locus_theory.json."""
import pathlib
import sys
import time

import numpy as np
from scipy.optimize import minimize_scalar

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common as C      # noqa: E402
import design as D      # noqa: E402
import enf as E         # noqa: E402
import opt as O         # noqa: E402
from p3_compare import SETS  # noqa: E402
from p3_confirm_d import D_ENVS  # noqa: E402

from locus import (IDX, Locus, conditions, crossings, free_opt, F_free, t_ext_closed,  # noqa: E402
                   slope_conditions)


def all_envs():
    out = []
    for name in ("val", "d70", "e2", "e3kN", "c"):
        out += [(name, e) for e in SETS[name]]
    out += [("d", (N, k, d, dy, pz)) for _, N, k, d, dy, pz in D_ENVS]
    return out


def analyse(set_name, e, nt=4001):
    env = C.make_env(*e)
    groups = E.env_groups(env)
    pi_h, eh, which = O.hand_design(env, C.FROZEN)
    pbar = C.cap_of(eh["p"])
    pb = pbar - D.MARGIN
    Wh = eh["W"]
    LL, LH = Locus(groups[0], pb), Locus(groups[1], pb)
    tlo, thi = O.t_range(env)
    t = np.linspace(tlo, thi, nt)[1:-1]
    sL, sH = t / env.nL, (env.k - t) / env.nH
    rec = dict(set=set_name, env=[env.N, env.k, env.delta, env.delta_y, np.asarray(env.pz).tolist()],
               kN=env.k / env.N, d_L=float(env.degr[0]), branch=which, pbar=pbar, W_hand=Wh)
    rec["conditions"] = [conditions(Gr) for Gr in groups]
    rec["C1C2_hold"] = bool(all(min(c["C1"], c["C2"]) >= 0 for c in rec["conditions"]))
    rec["C1pC2p_hold"] = bool(all(min(c["C1p"], c["C2p"]) >= 0 for c in rec["conditions"]))
    rec["locus_L_slack"] = [float(pb - max(Lc.h0_star, Lc.l1_star)) for Lc in (LL, LH)]
    rec["locus_L_hold"] = bool(min(rec["locus_L_slack"]) >= 0)
    rec["sigma"] = [LL.sigma, LH.sigma]
    rec["kappa"] = [LL.kappa, LH.kappa]
    ss = np.linspace(0.05, 0.95, 19)
    rec["decomp_check_maxabs"] = float(max(np.abs(Lc.w(ss) - (Lc.K() + Lc.sigma * ss - Lc.H(ss))).max() for Lc in (LL, LH)))
    rec["w_vs_evaluator_maxabs"] = float(max(np.abs(Lc.w(ss) - Lc.Gr.W(ss, 1 - ss - Lc.b(ss)))[
        (1 - ss - Lc.b(ss) >= E.a_range(Lc.p, ss)[0]) & (1 - ss - Lc.b(ss) <= E.a_range(Lc.p, ss)[1])].max(initial=0.0)
        for Lc in (LL, LH)))
    # F(t) of the relaxed problem and the kind of each group
    kind = np.zeros((t.size, 2), int)            # 0 infeasible, 1 binds, 2 free
    Wsum, ok_all = np.zeros(t.size), np.ones(t.size, bool)
    for g, (Gr, s) in enumerate(zip(groups, (sL, sH))):
        lo, hi, ok = Gr.a_interval(s, pb)
        amax = E.a_range(Gr.p, s)[1]
        a = np.where(ok, np.minimum(amax, hi), np.nan)
        kind[:, g] = np.where(~ok, 0, np.where(hi < amax - 1e-12, 1, 2))
        Wsum += np.where(ok, Gr.n * Gr.W(s, np.nan_to_num(a)), 0.0)
        ok_all &= ok
    F = np.where(ok_all, Wsum, -np.inf)
    both = (kind[:, 0] == 1) & (kind[:, 1] == 1)
    dom = (LL.b(sL) <= 1) & (LH.b(sH) <= 1)
    Wext = np.where(dom, env.nL * LL.w(sL) + env.nH * LH.w(sH), -np.inf)
    Wfree = env.nL * LL.w_free(sL) + env.nH * LH.w_free(sH)
    feas = np.isfinite(F)
    rec["n_feasible_grid"] = int(feas.sum())
    fi = np.flatnonzero(feas)
    rec["feasible_contiguous"] = bool(fi.size == 0 or fi[-1] - fi[0] + 1 == fi.size)
    rec["feasible_t"] = [float(t[fi[0]]), float(t[fi[-1]])] if fi.size else None
    rec["exact_on_B_maxabs_rel"] = float(np.abs(Wext[both] - F[both]).max() / Wh) if both.any() else None
    rec["ub_ext_violation_rel"] = float(max(0.0, (F[feas] - Wext[feas]).max()) / Wh) if feas.any() else None
    rec["ub_free_violation_rel"] = float(max(0.0, (F[feas] - Wfree[feas]).max()) / Wh) if feas.any() else None
    rec["feasible_outside_dom"] = int((feas & ~dom).sum())
    tauL, tauH = crossings(env, groups, pbar)
    rec["tau"] = [tauL, tauH]
    m2 = D.method2(env, pbar, pi_h, groups)[1]
    tb = m2["t_balance"]
    q = float(groups[0].p_limit(tb / env.nL, E.a_range(groups[0].p, tb / env.nL)[1]))
    rec.update(t_b=tb, q=q, q_minus_pbar=q - pbar, B_nonempty=bool(q > pbar), n_both=int(both.sum()))
    r = O.solve_R_fine(env, pbar)
    UR = r["W"]
    Ftb = O.W_of_t(env, tb, pbar, groups)[0]
    rec.update(U_R=UR, t_R=r["t"], F_tb=Ftb, gap_R_rel=(UR - Ftb) / Wh)
    if both.any():
        Fb = F[both]
        lo_, hi_ = max(tauH, tlo), min(tauL, thi)
        tt = np.linspace(lo_, hi_, 20001)
        We = env.nL * LL.w(tt / env.nL) + env.nH * LH.w((env.k - tt) / env.nH)
        slope = -LL.dH(tt / env.nL) + LH.dH((env.k - tt) / env.nH)     # dF/dt on B
        bmaxL, bmaxH = float(LL.b(tt / env.nL).max()), float(LH.b((env.k - tt) / env.nH).max())
        crude = LL.z1 * max(LL.Psi1 * LL.kappa ** 2 / (1 - LL.eps * max(bmaxL, 0)) ** 2,
                            LH.Psi1 * LH.kappa ** 2 / (1 - LH.eps * max(bmaxH, 0)) ** 2)
        rec["plateau"] = dict(t=[float(t[both].min()), float(t[both].max())],
                              var_rel_measured=float((Fb.max() - Fb.min()) / Wh),
                              var_rel_formula=float((We.max() - We.min()) / Wh),
                              len_t=float(hi_ - lo_), max_abs_dFdt=float(np.abs(slope).max()),
                              bound_crude_rel=float((hi_ - lo_) * crude / Wh),
                              H_var_rel=[float(np.ptp(env.nL * LL.H(tt / env.nL)) / Wh),
                                         float(np.ptp(env.nH * LH.H((env.k - tt) / env.nH)) / Wh)],
                              H_level_rel=[float(env.nL * LL.H(tt / env.nL).mean() / Wh),
                                           float(env.nH * LH.H((env.k - tt) / env.nH).mean() / Wh)])
    if rec["B_nonempty"]:
        tt = np.linspace(tlo, thi, 200001)
        ok = (LL.b(tt / env.nL) <= 1) & (LH.b((env.k - tt) / env.nH) <= 1)
        tt = tt[ok]
        We = env.nL * LL.w(tt / env.nL) + env.nH * LH.w((env.k - tt) / env.nH)
        i = int(np.argmax(We))
        f = lambda x: -(env.nL * LL.w(x / env.nL) + env.nH * LH.w((env.k - x) / env.nH))
        res = minimize_scalar(f, bounds=(tt[max(0, i - 1)], tt[min(tt.size - 1, i + 1)]), method="bounded",
                              options=dict(xatol=1e-13))
        t_ext, W_ext_max = (res.x, -res.fun) if -res.fun >= We[i] else (tt[i], We[i])
        W_ext_tb = float(env.nL * LL.w(tb / env.nL) + env.nH * LH.w((env.k - tb) / env.nH))
        rec["cert"] = dict(Gamma_rel=float((W_ext_max - W_ext_tb) / Wh), t_ext=float(t_ext),
                           t_ext_in_Bbar=bool(max(tauH, tlo) - 1e-9 <= t_ext <= min(tauL, thi) + 1e-9),
                           holds=bool(UR - Ftb <= W_ext_max - W_ext_tb + 1e-12 * Wh),
                           F_tb_equals_Wext=float(abs(Ftb - W_ext_tb) / Wh))
        tc = t_ext_closed(env, LL, LH)
        rec["cert"]["t_ext_closed"] = float(tc)
        rec["cert"]["t_ext_closed_minus_numeric"] = float(tc - t_ext)
        rec["slope_cond"] = slope_conditions(env, LL, LH, tauL, tauH, True)
        t_star = float(np.clip(tc, max(tauH, tlo), min(tauL, thi)))
        rec["cert"]["t_star"] = t_star
        rec["cert"]["F_tstar_minus_UR_rel"] = float((O.W_of_t(env, t_star, pbar, groups)[0] - UR) / Wh)
        rec["cert"]["t_opt_equals_t_ext"] = bool(rec["cert"]["t_ext_in_Bbar"] and abs(t_ext - r["t"]) < 1e-3)
    else:
        # B empty (Sec. 12): F <= F_free everywhere, equality on [tau_L, tau_H]
        t_inf = free_opt(env, LL, LH)
        lo_, hi_ = min(tauL, tauH), max(tauL, tauH)
        t_c = float(np.clip(t_inf, lo_, hi_))
        Fc = O.W_of_t(env, t_c, pbar, groups)[0]
        Ffree_max = F_free(env, LL, LH, t_inf)
        rec["empty"] = dict(t_inf=float(t_inf), slack_interval=[lo_, hi_], t_c=t_c,
                            t_inf_in_slack=bool(lo_ - 1e-9 <= t_inf <= hi_ + 1e-9),
                            F_tc=Fc, gap_tc_rel=float((UR - Fc) / Wh), gap_tb_rel=float((UR - Ftb) / Wh),
                            Gamma_empty_rel=float((Ffree_max - Fc) / Wh),
                            Gamma_empty_tb_rel=float((Ffree_max - F_free(env, LL, LH, tb)) / Wh),
                            cert_holds=bool(UR - Fc <= Ffree_max - Fc + 1e-12 * Wh),
                            G_inf_rel=float((Ffree_max - Wh) / Wh), G_R_rel=float((UR - Wh) / Wh),
                            tb_in_slack=bool(lo_ - 1e-9 <= tb <= hi_ + 1e-9),
                            t_R=float(r["t"]))
        rec["slope_cond"] = slope_conditions(env, LL, LH, tauL, tauH, False, t_inf)
    return rec


if __name__ == "__main__":
    t0 = time.process_time()
    rows = []
    for s, e in all_envs():
        r = analyse(s, e)
        rows.append(r)
        print(s, r["env"][:4], "B" if r["B_nonempty"] else "-", "C12" if r["C1C2_hold"] else "noC",
              "C12p" if r["C1pC2p_hold"] else "noCp", "L" if r["locus_L_hold"] else "noL",
              "exact %.1e ub %.1e" % (r["exact_on_B_maxabs_rel"] or 0, r["ub_ext_violation_rel"] or 0),
              "empty: gap tb %.2e tc %.2e" % (r["empty"]["gap_tb_rel"], r["empty"]["gap_tc_rel"]) if "empty" in r else "",
              "var %.2e/%.2e" % (r.get("plateau", {}).get("var_rel_measured", 0), r.get("plateau", {}).get("var_rel_formula", 0)),
              "Gam %.2e gapR %.2e" % (r.get("cert", {}).get("Gamma_rel", np.nan), r["gap_R_rel"]), flush=True)
    C.dump(dict(rows=rows, cpu_seconds=time.process_time() - t0), "p35_locus_theory.json")
    print("cpu", time.process_time() - t0)
