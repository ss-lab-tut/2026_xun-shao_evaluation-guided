"""E4 (part 3): check of Proposition 4 (three-temptation form of p_g) and of the slack identity
(Corollary 3) on random environments and random (s, a). Same random environment law as
e4_theory_checks.py (seed 20261106).

Proposition 4:  p_g^lim(s, a) = max{0, h1, h0, l1} with
    h1 = c(1,1,.,HOLD) - Psi1,  h0 = c(1,0,.,HOLD) - Psi0,  l1 = c(0,1,1,SELL) + Psi1.
Corollary 3 (slack identity) at a common z = 1:
    h1_L - h1_H = 2 Delta (1 - gamma E1 phi_H) - gamma (c_b - d_L) (E1 phi_L - E1 phi_H),
    E1 phi = P10 phi0 + P11 phi1, evaluated at each group's own (s_g, a_g).
"""
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import common as C      # noqa: E402
import enf as E         # noqa: E402

J = C.J
rng = np.random.default_rng(20261106)
t0 = time.process_time()
worst_p, worst_slack, n = 0.0, 0.0, 0
which_binds = {"h1": 0, "h0": 0, "l1": 0, "zero": 0}
for _ in range(500):
    N = int(rng.choice(np.arange(4, 32, 2)))
    k = int(rng.integers(1, N))
    d = float(rng.uniform(0, 0.10))
    dy = float(rng.uniform(0, 0.2))
    p01, p11 = rng.uniform(0.02, 0.98, 2)
    env = C.make_env(N, k, d, dy, [[1 - p01, p01], [1 - p11, p11]])
    GL, GH = E.env_groups(env)
    s = rng.uniform(0.001, 0.999, (2, 50))
    a = []
    for Gr, sg in ((GL, s[0]), (GH, s[1])):
        lo, hi = E.a_range(Gr.p, sg)
        a.append(lo + rng.uniform(0, 1, 50) * (hi - lo))
    hs = []
    for Gr, sg, ag in ((GL, s[0], a[0]), (GH, s[1], a[1])):
        Psi0, Psi1 = Gr.Psi(sg, ag)
        c = dict(zip(E.INFOSETS, Gr.c))
        h1 = c[(1, 1, 0, 0)] - Psi1
        h0 = c[(1, 0, 0, 0)] - Psi0
        l1 = c[(0, 1, 1, 1)] + Psi1
        three = np.maximum(0, np.maximum(np.maximum(h1, h0), l1))
        worst_p = max(worst_p, float(np.abs(three - Gr.p_limit(sg, ag)).max()))
        arg = np.argmax(np.stack([np.zeros_like(h1), h1, h0, l1]), axis=0)
        for i, key in enumerate(("zero", "h1", "h0", "l1")):
            which_binds[key] += int((arg == i).sum())
        hs.append(h1)
        n += sg.size
    # slack identity
    phL, phH = GL.phi(s[0], a[0]), GH.phi(s[1], a[1])
    P = np.asarray(env.pz)
    E1L = P[1, 0] * phL[0] + P[1, 1] * phL[1]
    E1H = P[1, 0] * phH[0] + P[1, 1] * phH[1]
    Delta = env.delta
    rhs = 2 * Delta * (1 - J.G * E1H) - J.G * (C.E.CB - GL.d) * (E1L - E1H)
    worst_slack = max(worst_slack, float(np.abs((hs[0] - hs[1]) - rhs).max()))
out = dict(n_points=n, max_abs_diff_three_form=worst_p, max_abs_diff_slack_identity=worst_slack,
           argmax_counts=which_binds, cpu_seconds=time.process_time() - t0)
C.dump(out, "e4c_three_temptations.json")
print(out)
