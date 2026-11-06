"""Phase 3.5 designs and the verified common stage (version 2). Phase 3 code (design.py) is unchanged
and its results are kept; this module adds

  * method3: the switching split rule. If q = p_full(t_b) > pbar (B nonempty, Proposition 7), the
    balanced split t_b (= Method 2). Otherwise clip(t_inf, slack interval) (Proposition 11), where
    t_inf maximises the unconstrained free-branch welfare (root of its explicit derivative).
    variant="opt" uses t* = clip(t_ext, B) (Theorem 2) on B instead of t_b (reference only).
  * finish_v2: the common stage with a numerical safety margin, residual records, an independent
    high-precision re-evaluation (hp_eval) and a fallback chain
        rule point -> repair toward the hand design (lambda bisection) -> hand design,
    where every accepted mechanism has exactly k SELL per profile and p*_exact <= pbar in both
    evaluators with no tolerance."""
import time

import numpy as np
from scipy.optimize import brentq

import design as D
import enf as E
import hp_eval as HP
import locus as LC
import opt as O

J = E.J
MARGIN_V2 = 1e-6
LP_TOL = D.LP_TOL


def _now():
    return time.process_time()


def split_rule(env, pbar, groups, variant="balanced"):
    """The split t of Method 3 at the design level pbar (already including any margin)."""
    GL, GH = groups
    tlo, thi = O.t_range(env)

    def Bf(t):
        sL, sH = t / env.nL, (env.k - t) / env.nH
        return float(GL.p_limit(sL, E.a_range(GL.p, sL)[1]) - GH.p_limit(sH, E.a_range(GH.p, sH)[1]))
    eps = 1e-9 * max(1.0, thi - tlo)
    a_, b_ = tlo + eps, thi - eps
    if Bf(a_) * Bf(b_) < 0:
        tb, root = brentq(Bf, a_, b_, xtol=1e-12), "brent"
    else:
        grid = np.linspace(a_, b_, 201)
        tb, root = float(grid[np.argmin([abs(Bf(x)) for x in grid])]), "grid_min_abs"
    sLb = tb / env.nL
    q = float(GL.p_limit(sLb, E.a_range(GL.p, sLb)[1]))
    # group_rule and crossings subtract D.MARGIN from the level; the loci use the same level
    tauL, tauH = LC.crossings(env, groups, pbar)
    LL, LH = LC.Locus(GL, pbar - D.MARGIN), LC.Locus(GH, pbar - D.MARGIN)
    info = dict(t_balance=float(tb), root=root, q=q, tau=[float(tauL), float(tauH)])
    if q > pbar:
        info["branch"] = "B_nonempty"
        if variant == "opt":
            t = float(np.clip(LC.t_ext_closed(env, LL, LH), max(tauH, tlo), min(tauL, thi)))
            # Theorem 2 clips to B and the feasible interval; if the B-clipped point is infeasible
            # (counterexamples.md Sec. 9.4) use t_b, which lies in B and was feasible in every case seen
            if not np.isfinite(O.W_of_t(env, t, pbar, groups)[0]):
                info["opt_infeasible_used_tb"] = True
                t = float(tb)
        else:
            t = float(tb)
    else:
        info["branch"] = "B_empty"
        t_inf = LC.free_opt(env, LL, LH)
        lo_, hi_ = min(tauL, tauH), max(tauL, tauH)
        t = float(np.clip(t_inf, lo_, hi_))
        info.update(t_inf=float(t_inf), slack_interval=[float(lo_), float(hi_)])
    info["t"] = t
    return t, info


def method3(env, pbar, pi_h, groups, variant="balanced"):
    t0 = _now()
    hand_sa = [E.sa_of(env.py[g], pi_h[2 * g], pi_h[2 * g + 1]) for g in (0, 1)]
    t, info = split_rule(env, pbar, groups, variant)
    pi, ginfo = D.rule_at_split(env, t, pbar, hand_sa, groups)
    info["groups"] = ginfo
    info["rule_cpu_s"] = _now() - t0
    return pi, info


def lp_residuals(env, pi, r):
    """Residuals of an LP solution r: per-profile exactly-k equality, bounds, marginal error."""
    eq, bnd = 0.0, 0.0
    for m, pm, cnt in J.profiles(env):
        tot = sum(cnt[t] * r.get((m, t), 0.0) for t in range(4) if cnt[t] > 0)
        eq = max(eq, abs(tot - env.k))
        for t in range(4):
            if cnt[t] > 0:
                v = r.get((m, t), 0.0)
                bnd = max(bnd, -v, v - 1)
    marg = np.zeros(4)
    for tau in range(4):
        for m, pm, cnt in J.profiles(env):
            if cnt[tau] > 0:
                marg[tau] += J.p_m_given_type(env, m, tau) * r.get((m, tau), 0.0)
    return dict(eq_resid=float(eq), bound_resid=float(max(0.0, bnd)), marg_err=float(np.abs(marg - pi).max()))


def verify(env, pi, pbar, hp=True):
    """LP, construction, exactly-k check, double and high-precision evaluation of the induced pi."""
    t, r = J.realizability_lp(env, pi, return_r=True)
    res = lp_residuals(env, pi, r)
    mech = J.construct(env, r)
    ok, _ = J.check_mechanism(env, mech)
    pind = np.array(J.induced_pi(env, mech))
    ev = J.evaluate(env, pind)
    evl = J.evaluate(env, pind, mode="limit")
    out = dict(lp_t=float(t), **res, exactly_k=bool(ok), induced_err=float(np.abs(pind - pi).max()),
               n_outcomes=sum(len(v) for v in mech.values()), W=ev["W"], p_exact=ev["p"], p_limit=evl["p"],
               binding=list(map(str, ev["binding"])))
    out["margin_double"] = float(pbar - ev["p"])
    accept = ok and ev["p"] <= pbar
    if hp:
        h = HP.evaluate_mechanism(env, mech)
        out.update(hp_W=float(h["W"]), hp_p_exact=float(h["p_exact"]), hp_p_limit=float(h["p_limit"]),
                   hp_margin=float(pbar - h["p_exact"]), hp_vs_double_p=float(h["p_exact"] - ev["p"]),
                   hp_vs_double_W=float(h["W"] - ev["W"]),
                   hp_induced_vs_double=float(max(abs(float(h["pi"][i]) - pind[i]) for i in range(4))))
        accept = accept and bool(h["p_exact"] <= pbar)
    out["accepted"] = bool(accept)
    out["_mech"] = mech
    return out


def finish_v2(env, pi, pi_h, pbar, hp=True, keep_mech=False):
    """Version-2 common stage. `pi` must already be designed at pbar - margin. Returns the record of
    the accepted stage ('rule', 'repair', 'hand') and every attempt."""
    t0 = _now()
    attempts = []
    tlp, _ = J.realizability_lp(env, pi)
    stage_pis = []
    if tlp <= LP_TOL:
        stage_pis.append(("rule", 1.0, pi))
    else:
        lo, hi = 0.0, 1.0
        for _ in range(20):
            mid = 0.5 * (lo + hi)
            if J.realizability_lp(env, pi_h + mid * (pi - pi_h))[0] <= LP_TOL:
                lo = mid
            else:
                hi = mid
        stage_pis.append(("repair", lo, pi_h + lo * (pi - pi_h)))
    stage_pis.append(("hand", 0.0, np.asarray(pi_h, float)))
    final = None
    for stage, lam, p_ in stage_pis:
        v = verify(env, p_, pbar, hp=hp)
        mech = v.pop("_mech")
        v.update(stage=stage, **{"lambda": float(lam)})
        attempts.append(v)
        if v["accepted"]:
            final = v
            final_mech = mech
            break
    out = dict(lp_t_rule=float(tlp), attempts=attempts, cpu_s=_now() - t0)
    if final is None:
        out.update(status="no_verified_mechanism")
    else:
        out.update(status="ok", stage=final["stage"], **{k: final[k] for k in (
            "W", "p_exact", "p_limit", "margin_double", "exactly_k", "lp_t", "eq_resid", "marg_err",
            "induced_err", "lambda")})
        if hp:
            out.update(hp_p_exact=final["hp_p_exact"], hp_margin=final["hp_margin"], hp_W=final["hp_W"])
        if keep_mech:
            out["_mech"] = final_mech
    return out
