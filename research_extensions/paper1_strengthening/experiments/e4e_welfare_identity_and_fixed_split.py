"""E4 (part 5).
(i) Check of the welfare identity (Lemma 2):  W_g(s, a) = A_g(s) + s (c_b - d_g) q_g(s, a), with
    q_g = stationary P(x = 1, z = 1) and A_g(s) = P(z=0) v_h + P(z=1) [s r_sell(x=0) + (1-s) r_hold],
    on random environments (seed 20261108).
(ii) Decomposition of the capped gain on the E2 and E3-grid environments:
    G_fix  = gain of the best mechanism that keeps the hand design's split t (Proposition 5 at that t),
    G_cap  = full capped gain (from E2/E3), and G_cap - G_fix (re-allocation of sales between groups).
    The G_fix point is checked for realizability with the LP of Proposition 2.
"""
import json
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import common as C      # noqa: E402
import enf as E         # noqa: E402

J = C.J
rng = np.random.default_rng(20261108)
t0 = time.process_time()


def q_of(Gr, s, a):
    """stationary P(x = 1, z = 1) of the compliant chain."""
    P, p = Gr.P, Gr.p
    T = np.zeros((4, 4))
    for x in (0, 1):
        for z in (0, 1):
            up = (a if x == 0 else 1 - s) if z == 1 else (p if x == 0 else 1.0)
            for z2 in (0, 1):
                T[2 * x + z, 2 + z2] += up * P[z, z2]
                T[2 * x + z, z2] += (1 - up) * P[z, z2]
    M = T.T - np.eye(4)
    M[3] = 1
    dist = np.linalg.solve(M, np.array([0, 0, 0, 1.0]))
    return dist[3]


worst = 0.0
for _ in range(300):
    N = int(rng.choice(np.arange(4, 32, 2)))
    k = int(rng.integers(1, N))
    p01, p11 = rng.uniform(0.02, 0.98, 2)
    env = C.make_env(N, k, float(rng.uniform(0, 0.1)), float(rng.uniform(0, 0.2)), [[1 - p01, p01], [1 - p11, p11]])
    for g in (0, 1):
        Gr = E.Group(env, g)
        pz1 = Gr.P[0, 1] / (Gr.P[0, 1] + Gr.P[1, 0])
        for _ in range(10):
            s = rng.uniform(0.01, 0.99)
            lo, hi = E.a_range(Gr.p, s)
            a = lo + rng.uniform() * (hi - lo)
            A = (1 - pz1) * Gr.r_h0 + pz1 * (s * Gr.r_s0 + (1 - s) * Gr.r_h1)
            worst = max(worst, abs(A + s * (Gr.r_s1 - Gr.r_s0) * q_of(Gr, s, a) - float(Gr.W(s, a))))
out = dict(welfare_identity_max_abs_diff=worst)

# ---------------- fixed-split decomposition ----------------
rows = []
for fname in ("e2_screening.json", "e3_grid.json", "e3_kN.json", "e3_pz.json"):
    for r in json.load(open(C.RES / fname))["rows"]:
        env = C.make_env(r["N"], r["k"], r["delta"], r["delta_y"], r["pz"])
        # the saved "cap" key holds the capped-optimum record (common.metrics overwrote the level);
        # the level itself is recomputed from the hand design's p* by the same rule
        pbar = C.cap_of(r["hand"]["p"])
        Wh = r["hand"]["W"]
        rec = dict(src=fname, N=r["N"], k=r["k"], delta=r["delta"], delta_y=r["delta_y"], pz=r["pz"],
                   G_cap=r["G_cap"], G_inf=r["G_inf"])
        tot, pis = 0.0, []
        for g in (0, 1):
            Gr = E.Group(env, g)
            s, ah = r["hand"]["groups"][g]["s"], r["hand"]["groups"][g]["a"]
            lo, hi, ok = Gr.a_interval(s, pbar - 1e-9)
            amax = E.a_range(Gr.p, s)[1]
            a = min(amax, hi[0]) if ok[0] else ah
            a = max(a, ah) if ok[0] else ah          # never below the hand design
            tot += Gr.n * float(Gr.W(s, a))
            pis += list(E.pi_of(Gr.p, s, a))
            rec[f"a_gain_{'LH'[g]}"] = a - ah
            rec[f"dW_{'LH'[g]}"] = Gr.n * (float(Gr.W(s, a)) - float(Gr.W(s, ah)))
        rec["G_fix"] = tot / Wh - 1
        t_lp, _ = J.realizability_lp(env, np.clip(np.array(pis), 0, 1))
        rec["fix_realizable"] = bool(t_lp <= 1e-7)
        ev = J.evaluate(env, np.clip(np.array(pis), 0, 1))
        rec["fix_p_exact"] = ev["p"]
        rec["fix_meets_cap"] = bool(ev["p"] <= pbar + 1e-9)
        rows.append(rec)
out["fixed_split"] = rows
out["cpu_seconds"] = time.process_time() - t0
C.dump(out, "e4e_welfare_identity_and_fixed_split.json")
print("identity", worst)
for src in ("e2_screening.json", "e3_grid.json", "e3_kN.json", "e3_pz.json"):
    rr = [x for x in rows if x["src"] == src]
    if not rr:
        continue
    sh = [x["G_fix"] / x["G_cap"] for x in rr if x["G_cap"] > 0.002]
    shH = [x["dW_H"] / (x["dW_H"] + x["dW_L"]) for x in rr if x["dW_H"] + x["dW_L"] > 1e-9]
    print(src, "n", len(rr), "G_fix/G_cap range %.3f-%.3f" % (min(sh), max(sh)) if sh else "",
          "share of H in fixed-split gain %.3f-%.3f" % (min(shH), max(shH)) if shH else "",
          "realizable", sum(x["fix_realizable"] for x in rr), "meets cap", sum(x["fix_meets_cap"] for x in rr))
