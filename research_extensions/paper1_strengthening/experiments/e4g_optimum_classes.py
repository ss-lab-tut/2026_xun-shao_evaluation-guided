"""E4 (part 7): classes of the enforcement-constrained relaxed optimum along pbar, with the split t
optimised continuously (opt.solve_R_fine), on the validation and D70 environments and the E2 factor
levels at (14, 10) and (20, 14). 30 levels from min(p*_UNI, p*_inf) - 0.02 to p*_inf.

Per group, the y-priority deficit is a_max(s_g) - a_g >= 0 (0 = full y-priority). Classes:
  free     : the group is at full y-priority and its constraint is slack
  corner   : full y-priority and the constraint holds with equality (a_hi = a_max)
  interior : the constraint binds with a_g < a_max (y = 1 households are mixed into SELL)
Checks: (i) how often each pair of classes occurs; (ii) whether the deficit is nonincreasing in pbar
when t is re-optimised (not claimed); (iii) pi_g1 increases that occur with the group at full
y-priority (the reason pi_g1 is not a monotone measure of y-priority)."""
import pathlib
import sys
import time
from collections import Counter

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import common as C      # noqa: E402
import enf as E         # noqa: E402
import opt as O         # noqa: E402

t0 = time.process_time()
envs = [(N, k, d, 0.025, C.PZ_DEF) for (N, k) in [(10, 4), (10, 6), (14, 5), (14, 9), (10, 7), (14, 10), (16, 11)]
        for d in (0.03, 0.05)]
envs += [(N, k, d, dy, pz) for (N, k) in [(14, 10), (20, 14)] for d in (0.03, 0.10) for dy in (0.025, 0.075)
         for pz in (C.PZ_DEF, C.PZ_TEST)]
pairs = Counter()
deficit_viol, pi1_up_at_max, pi1_up_interior, n_levels = [], 0, 0, 0
paths = []
for e in envs:
    env = C.make_env(*e)
    GL, GH = E.env_groups(env)
    ri = O.solve_R_fine(env, np.inf)
    pinf = float(max(GL.p_limit(ri["sL"], ri["aL"]), GH.p_limit(ri["sH"], ri["aH"])))
    uni = C.J.evaluate(env, np.full(4, env.k / env.N), mode="limit")["p"]
    prev, path = None, []
    for pb in np.linspace(min(uni, pinf) - 0.02, pinf, 30):
        r = O.solve_R_fine(env, pb)
        if r is None:
            continue
        n_levels += 1
        cls, defi, pi1 = [], [], []
        for Gr, s, a in ((GL, r["sL"], r["aL"]), (GH, r["sH"], r["aH"])):
            amax = E.a_range(Gr.p, s)[1]
            p = float(Gr.p_limit(s, a))
            at_max, eq = a >= amax - 1e-7, p >= pb - 1e-6
            cls.append("corner" if at_max and eq else ("free" if at_max else "interior"))
            defi.append(float(amax - a))
            pi1.append(float(E.pi_of(Gr.p, s, a)[1]))
        pairs[tuple(sorted(cls))] += 1
        if prev is not None:
            for g in (0, 1):
                if defi[g] > prev["deficit"][g] + 1e-6:
                    deficit_viol.append(dict(env=e[:4], group="LH"[g], pbar=[prev["pbar"], float(pb)],
                                             deficit=[prev["deficit"][g], defi[g]], t=[prev["t"], r["t"]]))
                if pi1[g] > prev["pi1"][g] + 1e-4:
                    if defi[g] < 1e-7 and prev["deficit"][g] < 1e-7:
                        pi1_up_at_max += 1
                    else:
                        pi1_up_interior += 1
        prev = dict(pbar=float(pb), deficit=defi, pi1=pi1, t=r["t"])
        path.append(dict(pbar=float(pb), U=r["W"], t=r["t"], classes=cls, deficit=defi, pi1=pi1))
    paths.append(dict(env=e, path=path))
out = dict(n_levels=n_levels, class_pairs={"+".join(k): v for k, v in pairs.items()},
           deficit_increases=len(deficit_viol), deficit_increase_examples=deficit_viol[:10],
           pi1_increases_at_full_priority=pi1_up_at_max, pi1_increases_with_deficit=pi1_up_interior,
           paths=paths, cpu_seconds=time.process_time() - t0)
C.dump(out, "e4g_optimum_classes.json")
print({k: v for k, v in out.items() if k not in ("paths", "deficit_increase_examples")})
for x in deficit_viol[:5]:
    print(x)
