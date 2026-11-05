"""E4 (part 4): (i) the shadow-price formula of Proposition 6, classified by the regularity of
the optimum; (ii) explicit counterexamples to the properties that are not claimed
(concavity of U_R in pbar, monotonicity of pi_g1 in pbar when t is re-optimised).
Random environments as in e4_theory_checks.py, seed 20261107.

Regular optimum: optimal t interior to its range, and in each group either the enforcement
constraint is slack (p_g < pbar - 1e-6) or it binds with a_g strictly inside its range.
"""
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import common as C      # noqa: E402
import enf as E         # noqa: E402
import opt as O         # noqa: E402

J = C.J
rng = np.random.default_rng(20261107)
t0 = time.process_time()


def rand_env():
    N = int(rng.choice(np.arange(4, 32, 2)))
    k = int(rng.integers(1, N))
    d = float(rng.uniform(0, 0.10))
    dy = float(rng.uniform(0, 0.2))
    p01, p11 = rng.uniform(0.02, 0.98, 2)
    return C.make_env(N, k, d, dy, [[1 - p01, p01], [1 - p11, p11]])


def classify(env, r, pbar):
    GL, GH = E.env_groups(env)
    tlo, thi = O.t_range(env)
    regular = tlo + 1e-3 < r["t"] < thi - 1e-3
    lam, nbind = 0.0, 0
    for Gr, s, a in ((GL, r["sL"], r["aL"]), (GH, r["sH"], r["aH"])):
        lo, hi = E.a_range(Gr.p, s)
        p = float(Gr.p_limit(s, a))
        if p < pbar - 1e-6:
            continue
        nbind += 1
        if not (lo + 1e-7 < a < hi - 1e-7):
            regular = False
            continue
        e = 1e-7
        dW = (Gr.W(s, a + e) - Gr.W(s, a - e)) / (2 * e)
        dP = (Gr.p_limit(s, a + e) - Gr.p_limit(s, a - e)) / (2 * e)
        lam += Gr.n * float(dW / dP)
    return regular, lam, nbind


rows = []
while len(rows) < 200:
    env = rand_env()
    r_inf = O.solve_R(env, np.inf, nt=801)
    if r_inf is None:
        continue
    GL, GH = E.env_groups(env)
    p_inf = float(max(GL.p_limit(r_inf["sL"], r_inf["aL"]), GH.p_limit(r_inf["sH"], r_inf["aH"])))
    pbar = p_inf - float(rng.uniform(0.005, 0.08))
    r0 = O.solve_R(env, pbar, nt=8001)
    r1 = O.solve_R(env, pbar + 1e-4, nt=8001)
    rm = O.solve_R(env, pbar - 1e-4, nt=8001)
    if r0 is None or r1 is None or rm is None:
        continue
    regular, lam, nbind = classify(env, r0, pbar)
    rows.append(dict(N=env.N, k=env.k, pbar=pbar, fd_right=(r1["W"] - r0["W"]) / 1e-4,
                     fd_left=(r0["W"] - rm["W"]) / 1e-4, envelope=lam, regular=regular,
                     n_binding_groups=nbind))
reg = [r for r in rows if r["regular"]]
irr = [r for r in rows if not r["regular"]]


def relerr(r):
    fd = 0.5 * (r["fd_right"] + r["fd_left"])
    return abs(fd - r["envelope"]) / max(1e-9, abs(fd))


summary = dict(n=len(rows), n_regular=len(reg),
               regular_max_relerr=max(map(relerr, reg)) if reg else None,
               regular_median_relerr=float(np.median([relerr(r) for r in reg])) if reg else None,
               irregular_relerr_over_10pct=sum(relerr(r) > 0.1 for r in irr),
               irregular_kinks=sum(abs(r["fd_right"] - r["fd_left"]) > 0.05 * max(1e-9, abs(r["fd_right"]))
                                   for r in irr))

# ---- counterexamples, with the full path along pbar ----
cex = dict(concavity=None, pi1=None)
tries = 0
while (cex["concavity"] is None or cex["pi1"] is None) and tries < 200:
    tries += 1
    env = rand_env()
    GL, GH = E.env_groups(env)
    r_inf = O.solve_R(env, np.inf, nt=801)
    if r_inf is None:
        continue
    p_inf = float(max(GL.p_limit(r_inf["sL"], r_inf["aL"]), GH.p_limit(r_inf["sH"], r_inf["aH"])))
    uni = J.evaluate(env, np.full(4, env.k / env.N), mode="limit")["p"]
    P = np.linspace(min(uni, p_inf) - 0.05, p_inf, 41)
    path = []
    for pb in P:
        r = O.solve_R(env, pb, nt=4001)
        if r is None:
            continue
        path.append(dict(pbar=float(pb), U=r["W"], t=r["t"],
                         pi1=[float(E.pi_of(GL.p, r["sL"], r["aL"])[1]), float(E.pi_of(GH.p, r["sH"], r["aH"])[1])]))
    if len(path) < 5:
        continue
    U = np.array([x["U"] for x in path])
    sec = np.diff(U, 2)
    meta = dict(N=env.N, k=env.k, delta=env.delta, delta_y=env.delta_y, pz=np.asarray(env.pz).tolist(), path=path)
    if cex["concavity"] is None and (sec > 1e-5 * np.abs(U).max()).any():
        i = int(np.argmax(sec))
        cex["concavity"] = dict(meta, where=i + 1, second_difference=float(sec[i]))
    for g in (0, 1):
        seq = np.array([x["pi1"][g] for x in path])
        if cex["pi1"] is None and (np.diff(seq) > 1e-4).any():
            i = int(np.argmax(np.diff(seq)))
            cex["pi1"] = dict(meta, group=g, where=i, increase=float(np.diff(seq)[i]),
                              t_before=path[i]["t"], t_after=path[i + 1]["t"])
out = dict(shadow=dict(summary=summary, rows=rows), counterexamples=cex,
           cpu_seconds=time.process_time() - t0)
C.dump(out, "e4d_shadow_price_and_counterexamples.json")
print(summary)
for kname, v in cex.items():
    print(kname, None if v is None else {kk: v[kk] for kk in v if kk != "path"})
