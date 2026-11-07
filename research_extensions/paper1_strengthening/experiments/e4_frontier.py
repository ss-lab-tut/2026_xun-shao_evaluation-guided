"""E4 (part 2): the W - p* frontier and the optimal recommendation structure along it
(experiment_protocol.md Sec. 5). For each environment, 25 enforcement levels from the UNI p* (or
the lowest feasible level, whichever is lower) to the p* of the unconstrained F optimum.
Per level: U_R, U_F, the optimal (t, a_L, a_H), pi, the binding information set of each group,
whether a group's a is at its relaxed maximum (full y-priority) or at the enforcement limit, and
the explicit construction check of the F point.
Usage: e4_frontier.py [val|d70|e2|all]"""
import pathlib
import sys
import time
from itertools import product

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import common as C      # noqa: E402
import enf as E         # noqa: E402
import opt as O         # noqa: E402

J = C.J
NLEV = 25
SETS = {
    "val": [(N, k, d, 0.025, C.PZ_DEF) for (N, k) in [(10, 4), (10, 6), (14, 5), (14, 9)] for d in (0.03, 0.05)],
    "d70": [(N, k, d, 0.025, C.PZ_DEF) for (N, k) in [(10, 7), (14, 10), (16, 11), (30, 21)] for d in (0.03, 0.05)],
    "e2": [(N, k, d, dy, pz) for (N, k), d, dy, pz in product([(14, 10), (16, 11), (20, 14), (24, 17), (30, 21)],
                                                             (0.03, 0.10), (0.025, 0.075), (C.PZ_DEF, C.PZ_TEST))],
}


def point(env, sL, aL, sH, aH, pbar):
    out = []
    for g, s, a in ((0, sL, aL), (1, sH, aH)):
        Gr = E.Group(env, g)
        amax = E.a_range(Gr.p, s)[1]
        gn = Gr.gains(s, a)
        j = int(np.argmax(gn))
        out.append(dict(s=float(s), a=float(a), a_max=float(amax), at_relaxed_max=bool(a >= amax - 1e-9),
                        p=float(max(0, gn[j])), binding=list(E.INFOSETS[j]),
                        binds=bool(gn[j] >= pbar - 1e-6), pi1=float(E.pi_of(Gr.p, s, a)[1]),
                        pi0=float(E.pi_of(Gr.p, s, a)[0])))
    return out


def run_env(e):
    env = C.make_env(*e)
    t0 = time.process_time()
    R = O.Realizer(env)
    pi_h, eh, which = O.hand_design(env, C.FROZEN)
    uni = J.evaluate(env, np.full(4, env.k / env.N), mode="limit")
    rF_inf = O.solve_F(env, np.inf, R=R)
    GL, GH = E.env_groups(env)
    p_top = float(max(GL.p_limit(rF_inf["sL"], rF_inf["aL"]), GH.p_limit(rF_inf["sH"], rF_inf["aH"])))
    p_lo = min(uni["p"], eh["p"]) - 0.02
    levels = []
    for pb in np.linspace(p_lo, p_top, NLEV):
        rR = O.solve_R(env, pb)
        rF = O.solve_F(env, pb, R=R)
        rec = dict(pbar=float(pb), U_R=None if rR is None else rR["W"], U_F=None if rF is None else rF["W"])
        if rR is not None:
            rec["R"] = dict(t=rR["t"], groups=point(env, rR["sL"], rR["aL"], rR["sH"], rR["aH"], pb))
        if rF is not None:
            rec["F"] = dict(t=rF["t"], pi=list(map(float, rF["pi"])),
                            groups=point(env, rF["sL"], rF["aL"], rF["sH"], rF["aH"], pb))
            rz = O.realize(env, rF["pi"])
            rec["F"]["achieved"] = dict(W=rz["W"], p_exact=rz["p_exact"], exactly_k=rz["exactly_k"],
                                        lp_t=rz["lp_t"], meets=bool(rz["p_exact"] <= pb + 1e-9))
        levels.append(rec)
    return dict(N=env.N, k=env.k, delta=env.delta, delta_y=env.delta_y, pz=np.asarray(env.pz).tolist(),
                hand=dict(W=eh["W"], p=eh["p"]), uni=dict(W=uni["W"], p=uni["p"]),
                U_F_inf=rF_inf["W"], p_top=p_top, levels=levels, cpu_s=time.process_time() - t0)


which = sys.argv[1] if len(sys.argv) > 1 else "all"
for name in (["val", "d70", "e2"] if which == "all" else [which]):
    rows, t0 = [], time.process_time()
    for e in SETS[name]:
        r = run_env(e)
        rows.append(r)
        print(name, e[:4], f"cpu={r['cpu_s']:.0f}s", flush=True)
    C.dump(dict(rows=rows, cpu_seconds=time.process_time() - t0), f"e4_frontier_{name}.json")
