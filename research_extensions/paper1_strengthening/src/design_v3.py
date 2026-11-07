"""Method 3, version 3 (2026-11-07): the complete construction pipeline.

design35.method3 and design35.finish_v2 are unchanged; every Phase 3.5-4 result came from them and
is kept. Version 2 had one gap: when the premises of the split rule fail (Condition 1, i.e. (C1') or
(C2') for some group, as in the Phase 4 calibrations), method3 still applied the rule, and a failed
group rule or an unrealizable point fell straight through to the hand design, whose own compliance
at pbar was then checked but never replaced by a better certified point. Version 3 makes the
pipeline one procedure:

  0. applicability: Condition 1 ((C1') and (C2') for both groups, locus.conditions). The B test and
     Propositions 6 and 8 are proved only under it.
  1. if applicable: B test (q = p_L^full(t_b) against the design level) and the Method 3 split
     (t_b if B is nonempty, clip(t_inf, slack interval) if it is empty); per-group rule at the split.
     The candidate is dropped if a group rule is infeasible.
  2. fallback candidates that need no condition: Method 1 (hand split, per-group rule with
     bisection) and the relaxed 1-D search over t (opt.solve_R_fine, bisection on the exact gains).
  3. the hand design and the uniform rule, as candidates like any other (never assumed safe).

Every candidate goes through the same certification: realizability LP (LP_TOL), repair toward the
hand design by lambda bisection if needed, systematic-rounding construction, exactly-k check, and
p*_exact <= pbar in the double-precision evaluator and the independent 50-digit evaluator (no
tolerance). The first certified tier wins: Method 3 > best certified of {Method 1, 1-D search} >
hand > uniform. If nothing is certified the status is "no_certified_mechanism" and no mechanism is
returned; there is no candidate that is safe a priori at an arbitrary pbar."""
import time

import numpy as np

import design as D
import design35 as D3
import enf as E
import locus as LC
import opt as O

J = E.J
MARGIN = D3.MARGIN_V2
LP_TOL = D.LP_TOL


def applicability(groups):
    """Condition 1 of the manuscript: (C1') and (C2') hold for both groups (slack >= 0)."""
    cond = [LC.conditions(Gr) for Gr in groups]
    ok = all(c["C1p"] >= 0 and c["C2p"] >= 0 for c in cond)
    return bool(ok), [dict(C1p=float(c["C1p"]), C2p=float(c["C2p"])) for c in cond]


def _hand_sa(env, pi_h):
    return [E.sa_of(env.py[g], pi_h[2 * g], pi_h[2 * g + 1]) for g in (0, 1)]


def _rule_ok(ginfo):
    return all(g["kind"] != "infeasible_keep_hand" for g in ginfo)


def certify(env, pi, pi_h, pbar, hp=True):
    """LP -> (repair toward pi_h) -> construction -> exactly-k -> both evaluators at pbar.
    Returns the record of the first accepted stage, or the attempts if none is accepted."""
    pi = np.asarray(pi, float)
    tlp, _ = J.realizability_lp(env, pi)
    if tlp <= LP_TOL:
        stage, lam, p_ = "rule", 1.0, pi
    else:
        lo, hi = 0.0, 1.0
        for _ in range(20):
            mid = 0.5 * (lo + hi)
            if J.realizability_lp(env, pi_h + mid * (pi - pi_h))[0] <= LP_TOL:
                lo = mid
            else:
                hi = mid
        stage, lam, p_ = "repair", lo, pi_h + lo * (pi - pi_h)
    v = D3.verify(env, p_, pbar, hp=hp)
    mech = v.pop("_mech")
    v.update(stage=stage, lp_t_rule=float(tlp), **{"lambda": float(lam)})
    return v, mech


def method3_v3(env, pbar, pi_h, groups=None, hp=True, keep_mech=False):
    """Complete Method 3 at tolerance pbar. pi_h: the hand design (also the repair anchor)."""
    t_start = time.process_time()
    groups = groups or E.env_groups(env)
    pi_h = np.asarray(pi_h, float)
    pd = pbar - MARGIN
    ok, cond = applicability(groups)
    rec = dict(version=3, applicable=ok, conditions=cond, pbar=float(pbar), tiers=[])

    def run_candidate(name, make):
        t0 = time.process_time()
        pi, info = make()
        t_rule = time.process_time() - t0
        c = dict(name=name, rule_cpu_s=t_rule)
        if pi is None:
            c.update(certified=False, reason="no_point")
            return c, None
        ginfo = info.get("groups", []) if isinstance(info, dict) else []
        c["group_kinds"] = [g["kind"] for g in ginfo]
        if ginfo and not _rule_ok(ginfo):
            c.update(certified=False, reason="group_rule_infeasible")
            return c, None
        if isinstance(info, dict):
            c["info"] = {k: v for k, v in info.items() if k != "groups"}
        v, mech = certify(env, pi, pi_h, pbar, hp=hp)
        c.update(certified=bool(v["accepted"]), stage=v["stage"], W=v["W"], p_exact=v["p_exact"],
                 hp_p_exact=v.get("hp_p_exact"), exactly_k=v["exactly_k"], lp_t=v["lp_t"],
                 lp_t_rule=v["lp_t_rule"], margin_double=v["margin_double"], hp_margin=v.get("hp_margin"),
                 induced_err=v["induced_err"], **{"lambda": v["lambda"]})
        if not v["accepted"]:
            c["reason"] = "not_exactly_k" if not v["exactly_k"] else "p_exceeds_pbar"
        return c, mech

    def r1d():
        r = O.solve_R_fine(env, pd)
        if r is None:
            return None, {}
        GL, GH = groups
        return np.array([*E.pi_of(GL.p, r["sL"], r["aL"]), *E.pi_of(GH.p, r["sH"], r["aH"])]), dict(t=r["t"])

    tiers = []
    if ok:
        tiers.append([("M3", lambda: D3.method3(env, pd, pi_h, groups))])
    tiers.append([("M1", lambda: D.method1(env, pd, pi_h, groups)), ("R1D", r1d)])
    tiers.append([("HAND", lambda: (pi_h, {}))])
    tiers.append([("UNI", lambda: (np.full(4, env.k / env.N), {}))])

    final, final_mech = None, None
    for tier in tiers:
        recs = []
        for name, make in tier:
            c, mech = run_candidate(name, make)
            recs.append((c, mech))
        rec["tiers"].append([c for c, _ in recs])
        good = [(c, m) for c, m in recs if c["certified"]]
        if good:
            final, final_mech = max(good, key=lambda cm: cm[0]["W"])
            break
    rec["cpu_s"] = time.process_time() - t_start
    if final is None:
        rec["status"] = "no_certified_mechanism"
        return rec
    rec.update(status="ok", method=final["name"], stage=final["stage"], W=final["W"], p_exact=final["p_exact"],
               hp_p_exact=final.get("hp_p_exact"), exactly_k=final["exactly_k"], margin_double=final["margin_double"])
    if final["name"] == "M3":
        rec["branch"] = final["info"]["branch"]
    if keep_mech:
        rec["_mech"] = final_mech
    return rec
