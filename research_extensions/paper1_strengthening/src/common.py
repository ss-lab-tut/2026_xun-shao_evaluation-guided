"""Shared helpers for the strengthening experiments: environments, the frozen hand design,
and the per-environment metrics of experiment_protocol.md Sec. 1."""
import json
import pathlib
import time

import numpy as np

import enf as E
import opt as O

J = E.J
HERE = pathlib.Path(__file__).resolve()
EXT = HERE.parents[1]
REPO = HERE.parents[3]
# release/artifacts/frozen_hand_design.json: byte-identical to the journal_revision/vendor_release copy used
# before 2026-11-07 (and to results/frozen_hand_design.json in the freeze manifest)
FROZEN = json.load(open(REPO / "release/artifacts/frozen_hand_design.json"))
PZ_DEF = [[0.80, 0.20], [0.35, 0.65]]
PZ_TEST = [[0.75, 0.25], [0.30, 0.70]]
RES = EXT / "experiments" / "results"
RES.mkdir(parents=True, exist_ok=True)


def make_env(N, k, delta, delta_y, pz):
    return J.Env(N, k, delta, delta_y, None if pz is None else np.array(pz, float))


def cap_of(p_hand):
    return min(1.02 * p_hand, p_hand + 0.005)


def group_state(env, g, s, a, pbar):
    Gr = E.Group(env, g)
    gn = Gr.gains(s, a)
    j = int(np.argmax(gn))
    lo, hi, ok = Gr.a_interval(s, pbar)
    amax = E.a_range(Gr.p, s)[1]
    return dict(s=float(s), a=float(a), a_max=float(amax), a_hi=float(hi[0]) if ok[0] else None,
                p=float(max(0.0, gn[j])), binding=list(E.INFOSETS[j]),
                Psi=[float(v) for v in Gr.Psi(s, a)])


def sa_from_pi(env, pi):
    out = []
    for g in (0, 1):
        p = env.py[g]
        out.append(E.sa_of(p, pi[2 * g], pi[2 * g + 1]))
    return out


def metrics(env, verify=True):
    t0 = time.process_time()
    pi_h, eh, which = O.hand_design(env, FROZEN)
    cap = cap_of(eh["p"])
    R = O.Realizer(env)
    out = dict(N=env.N, k=env.k, kN=env.k / env.N, delta=env.delta, delta_y=env.delta_y,
               pz=np.asarray(env.pz).tolist(), hand=dict(W=eh["W"], p=eh["p"], which=which,
                                                         pi=list(map(float, pi_h))))
    # note: results written before 2026-11-05 23:30 stored the level under "cap" and then
    # overwrote it with the record below; the level is cap_of(hand.p) and now sits in cap.pbar
    (sLh, aLh), (sHh, aHh) = sa_from_pi(env, pi_h)
    out["hand"]["groups"] = [group_state(env, 0, sLh, aLh, cap), group_state(env, 1, sHh, aHh, cap)]
    uni = J.evaluate(env, np.full(4, env.k / env.N))
    out["uni"] = dict(W=uni["W"], p=uni["p"])
    for lab, pb in (("cap", cap), ("inf", np.inf)):
        rF = O.solve_F(env, pb, R=R)
        rR = O.solve_R(env, pb)
        rec = dict(U_F=rF["W"], U_R=rR["W"], t=rF["t"], pi=list(map(float, rF["pi"])),
                   groups=[group_state(env, 0, rF["sL"], rF["aL"], pb),
                           group_state(env, 1, rF["sH"], rF["aH"], pb)],
                   R_point=dict(t=rR["t"], aL=rR["aL"], aH=rR["aH"]))
        if verify:
            rz = O.realize(env, rF["pi"])
            rec["achieved"] = dict(W=rz["W"], p_exact=rz["p_exact"], p_limit=rz["p_limit"],
                                   lp_t=rz["lp_t"], exactly_k=rz["exactly_k"],
                                   induced_err=rz["induced_err"], n_outcomes=rz["n_outcomes"],
                                   meets=bool(rz["p_exact"] <= pb + 1e-9))
        rec["pbar"] = float(pb)
        out[lab] = rec
    out["G_cap"] = out["cap"]["U_F"] / eh["W"] - 1
    out["G_inf"] = out["inf"]["U_F"] / eh["W"] - 1
    out["retention"] = out["G_cap"] / out["G_inf"] if out["G_inf"] > 0 else None
    out["cpu_s"] = time.process_time() - t0
    return out


def dump(obj, name):
    def conv(o):
        if isinstance(o, (np.floating,)):
            return float(o)
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, np.ndarray):
            return o.tolist()
        if isinstance(o, (np.bool_,)):
            return bool(o)
        raise TypeError(type(o))
    p = RES / name
    p.write_text(json.dumps(obj, indent=1, default=conv))
    return p
