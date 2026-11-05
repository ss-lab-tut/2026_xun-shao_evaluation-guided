"""Phase 3: enforcement-aware recommendation designs and the baselines they are compared with
(experiments/phase3_protocol.md). Every constructive design returns marginals pi, which then go
through the common stage `finish`: realizability LP, repair toward the hand design if needed,
systematic-rounding construction, exactly-k check and exact evaluation."""
import time

import numpy as np
from scipy.optimize import brentq

import enf as E
import opt as O

J = E.J
MARGIN = 1e-9
CF_TOL = 1e-8
# LP distance accepted as realizable. HiGHS returns a floor of ~1.5e-9 even for the hand design at
# N >= 40 (found 2026-11-06 in p3_timing); every accepted point is re-verified by construction,
# exactly-k check and exact evaluation of the induced pi.
LP_TOL = 1e-7


def _now():
    return time.process_time()


# ---------------------------------------------------------------- per-group rule (Methods 1, 2)
def group_rule(Gr, s, pbar, a_fallback):
    """a for one group at a fixed s: a_max if the group has slack at full y-priority, else the
    closed form a_hi (Corollary 2), checked; bisection if the closed form does not hold."""
    amin, amax = E.a_range(Gr.p, s)
    p_full = float(Gr.p_limit(s, amax))
    if p_full <= pbar - MARGIN:
        return dict(a=float(amax), kind="free", p_full=p_full, closed_form_ok=None)
    a = float(Gr.a_hi_closed(s, pbar - MARGIN))
    ok = (amin - 1e-12 <= a <= amax + 1e-12) and abs(float(Gr.p_limit(s, a)) - (pbar - MARGIN)) <= CF_TOL
    if ok:
        return dict(a=a, kind="closed_form", p_full=p_full, closed_form_ok=True)
    lo, hi, feas = Gr.a_interval(s, pbar - MARGIN)
    if feas[0]:
        return dict(a=float(min(amax, hi[0])), kind="bisection", p_full=p_full, closed_form_ok=False)
    return dict(a=float(a_fallback), kind="infeasible_keep_hand", p_full=p_full, closed_form_ok=False)


def rule_at_split(env, t, pbar, hand_sa, groups):
    sL, sH = t / env.nL, (env.k - t) / env.nH
    out, pi = [], []
    for g, (Gr, s) in enumerate(zip(groups, (sL, sH))):
        r = group_rule(Gr, s, pbar, hand_sa[g][1] if abs(s - hand_sa[g][0]) < 1e-12 else E.a_range(Gr.p, s)[0])
        r["s"] = float(s)
        out.append(r)
        pi += list(E.pi_of(Gr.p, s, r["a"]))
    return np.array(pi, float), out


def hand_split(env, pi_h):
    return env.nL * ((1 - env.py[0]) * pi_h[0] + env.py[0] * pi_h[1])


def method1(env, pbar, pi_h, groups):
    t0 = _now()
    hand_sa = [E.sa_of(env.py[g], pi_h[2 * g], pi_h[2 * g + 1]) for g in (0, 1)]
    t = hand_split(env, pi_h)
    pi, info = rule_at_split(env, t, pbar, hand_sa, groups)
    return pi, dict(t=float(t), groups=info, rule_cpu_s=_now() - t0)


def method2(env, pbar, pi_h, groups):
    t0 = _now()
    hand_sa = [E.sa_of(env.py[g], pi_h[2 * g], pi_h[2 * g + 1]) for g in (0, 1)]
    GL, GH = groups
    tlo, thi = O.t_range(env)

    def B(t):
        sL, sH = t / env.nL, (env.k - t) / env.nH
        return float(GL.p_limit(sL, E.a_range(GL.p, sL)[1]) - GH.p_limit(sH, E.a_range(GH.p, sH)[1]))
    eps = 1e-9 * max(1.0, thi - tlo)
    a_, b_ = tlo + eps, thi - eps
    root = "brent"
    if B(a_) * B(b_) < 0:
        tb = brentq(B, a_, b_, xtol=1e-12)
    else:
        grid = np.linspace(a_, b_, 201)
        tb = float(grid[np.argmin([abs(B(x)) for x in grid])])
        root = "grid_min_abs"
    pi, info = rule_at_split(env, tb, pbar, hand_sa, groups)
    fell_back = any(g["kind"] == "infeasible_keep_hand" for g in info)
    if fell_back:
        pi, info = rule_at_split(env, hand_split(env, pi_h), pbar, hand_sa, groups)
        tb_used = hand_split(env, pi_h)
    else:
        tb_used = tb
    return pi, dict(t=float(tb_used), t_balance=float(tb), root=root, fell_back_to_M1=bool(fell_back),
                    groups=info, rule_cpu_s=_now() - t0)


# ---------------------------------------------------------------- reference / baselines
def r1d(env, pbar):
    t0 = _now()
    r = O.solve_R_fine(env, pbar)
    if r is None:
        return None, dict(rule_cpu_s=_now() - t0, feasible=False)
    pi = []
    for g, (s, a) in enumerate(((r["sL"], r["aL"]), (r["sH"], r["aH"]))):
        pi += list(E.pi_of(env.py[g], s, a))
    return np.array(pi), dict(t=float(r["t"]), rule_cpu_s=_now() - t0)


def solve_f(env, pbar, R=None):
    t0 = _now()
    r = O.solve_F(env, pbar, R=R)
    if r is None:
        return None, dict(rule_cpu_s=_now() - t0, feasible=False)
    return np.asarray(r["pi"], float), dict(t=float(r["t"]), rule_cpu_s=_now() - t0)


def _best_feasible(env, cands, pbar, R_lp_max=25):
    """cands: list of (W_relaxed, pi). Return the best one with p_limit <= pbar that the LP accepts."""
    cands = sorted(cands, key=lambda c: -c[0])
    for j, (w, pi) in enumerate(cands[:R_lp_max]):
        tlp, _ = J.realizability_lp(env, pi)
        if tlp <= LP_TOL:
            return pi, j
    return None, None


def attr_only(env, pbar, groups, n=401):
    t0 = _now()
    GL, GH = groups
    tlo, thi = O.t_range(env)
    cands = []
    for t in np.linspace(tlo, thi, n):
        sL, sH = t / env.nL, (env.k - t) / env.nH
        aL, aH = GL.p * (1 - sL), GH.p * (1 - sH)
        if max(float(GL.p_limit(sL, aL)), float(GH.p_limit(sH, aH))) <= pbar - MARGIN:
            cands.append((env.nL * float(GL.W(sL, aL)) + env.nH * float(GH.W(sH, aH)),
                          np.array([sL, sL, sH, sH])))
    pi, j = _best_feasible(env, cands, pbar)
    return pi, dict(n_feasible_grid=len(cands), lp_rank=j, rule_cpu_s=_now() - t0)


def y_only(env, pbar, groups, n=401):
    t0 = _now()
    GL, GH = groups
    n1 = env.nL * env.py[0] + env.nH * env.py[1]
    n0 = env.N - n1
    cands = []
    for p1 in np.linspace(0, 1, n):
        p0 = (env.k - n1 * p1) / n0
        if not (-1e-12 <= p0 <= 1 + 1e-12):
            continue
        p0 = float(np.clip(p0, 0, 1))
        W, pmax = 0.0, 0.0
        for Gr in (GL, GH):
            s, a = E.sa_of(Gr.p, p0, p1)
            W += Gr.n * float(Gr.W(s, a))
            pmax = max(pmax, float(Gr.p_limit(s, a)))
        if pmax <= pbar - MARGIN:
            cands.append((W, np.array([p0, p1, p0, p1])))
    pi, j = _best_feasible(env, cands, pbar)
    return pi, dict(n_feasible_grid=len(cands), lp_rank=j, rule_cpu_s=_now() - t0)


def deepsets_pi(N, k, delta, delta_y, pz):
    """Saved diagnosis-informed Deep Sets (not retrained). Returns (pi, note)."""
    import deepsets as D4B
    import paths
    import seal
    import torch
    global _NET
    try:
        _NET
    except NameError:
        _NET = D4B.DeepSets("diagnosis")
        _NET.load_state_dict(torch.load(paths.ARTIFACTS / "model_diagnosis_seed10.pt"))
        _NET.eval()
    if 0.10 - delta < 0:
        return None, "outside_domain_negative_degradation"
    try:
        seal.check("phase3.deepsets", N=N, pz=np.asarray(pz, float), delta=delta, delta_y=delta_y,
                   degr=[0.10 - delta, 0.10 + delta], py=[0.5 + delta_y, 0.5 - delta_y])
        env = D4B.make_env(N, k, delta, delta_y, None if pz is None else np.asarray(pz, float))
    except seal.SealError:
        return None, "sealed_not_evaluated"
    except AssertionError:
        return None, "outside_domain"
    t0 = _now()
    pi = D4B.policy_pi(_NET, env, hard=True)
    return np.asarray(pi, float), dict(rule_cpu_s=_now() - t0)


# ---------------------------------------------------------------- common stage
def finish(env, pi, pi_h, pbar, construct=True):
    """LP check, repair toward pi_h, construction, exact evaluation."""
    t0 = _now()
    out = dict(pi_rule=list(map(float, pi)))
    tlp, _ = J.realizability_lp(env, pi)
    out["lp_t_rule"] = float(tlp)
    lam = 1.0
    if tlp > LP_TOL:
        lo, hi = 0.0, 1.0
        for _ in range(20):
            mid = 0.5 * (lo + hi)
            if J.realizability_lp(env, pi_h + mid * (pi - pi_h))[0] <= LP_TOL:
                lo = mid
            else:
                hi = mid
        lam = lo
        ev_rule = J.evaluate(env, pi)
        out["rule_point"] = dict(W=ev_rule["W"], p_exact=ev_rule["p"])
    out["repaired"] = bool(tlp > LP_TOL)
    out["lambda"] = float(lam)
    pi_f = pi_h + lam * (pi - pi_h)
    out["pi"] = list(map(float, pi_f))
    out["lp_cpu_s"] = _now() - t0
    t1 = _now()
    if construct:
        rz = O.realize(env, pi_f)
        out.update(exactly_k=rz["exactly_k"], induced_err=rz["induced_err"], n_outcomes=rz["n_outcomes"],
                   lp_t_final=rz["lp_t"])
        pi_eval = rz["pi_induced"]
        out["_mech"] = rz["mech"]
    else:
        pi_eval = pi_f
    out["construct_cpu_s"] = _now() - t1
    ev = J.evaluate(env, pi_eval)
    evl = J.evaluate(env, pi_eval, mode="limit")
    out.update(W=ev["W"], p_exact=ev["p"], p_limit=evl["p"], binding=list(map(str, ev["binding"])),
               p_L=ev["L"]["p"], p_H=ev["H"]["p"], meets=bool(ev["p"] <= pbar + 1e-9),
               violation=float(max(0.0, ev["p"] - pbar)), unused_slack=[float(pbar - ev["L"]["p"]),
                                                                          float(pbar - ev["H"]["p"])])
    return out


def sample_once(env, mech, profs, cum, rng):
    """One period of online recommendation from a constructed mechanism: draw the profile of
    (group, y) counts, draw the lottery outcome for that profile, then select uniformly within
    each type. Returns the indices of the selected DERs per type."""
    j = int(np.searchsorted(cum, rng.random() * cum[-1]))
    m, pm, cnt = profs[min(j, len(profs) - 1)]
    lot = mech[m]
    u, acc = rng.random(), 0.0
    for pr, c in lot:
        acc += pr
        if u <= acc:
            break
    return [rng.choice(int(n), size=int(x), replace=False) for n, x in zip(cnt, c)]
