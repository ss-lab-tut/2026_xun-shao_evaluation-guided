"""E4 (part 1): numerical checks of the claims in theory/new_results.md and counterexample
search for properties that are NOT claimed (experiment_protocol.md Sec. 5).

Random environments: N in {4..30} even, 1 <= k <= N-1, Delta in [0, 0.15] (d_g >= 0),
delta_y in [0, 0.2], P_Z with both rows in (0.02, 0.98). The model constants are the frozen ones.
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
rng = np.random.default_rng(20261105)
t0 = time.process_time()


def rand_env():
    N = int(rng.choice(np.arange(4, 32, 2)))
    k = int(rng.integers(1, N))
    d = float(rng.uniform(0, 0.10))
    dy = float(rng.uniform(0, 0.2))
    p01, p11 = rng.uniform(0.02, 0.98, 2)
    return C.make_env(N, k, d, dy, [[1 - p01, p01], [1 - p11, p11]])


out = dict(n_envs=0)
# ---- (P3) monotonicity of phi and Psi; sign structure; interval property; closed form ----
viol = dict(phi_a=0, phi_s=0, phi_range=0, interval=0, closed_form=0.0, ab_dominance=0,
            hold_set_x0_binds=0, z0_binds=0)
z0_examples = []
for _ in range(400):
    env = rand_env()
    out["n_envs"] += 1
    for g in (0, 1):
        Gr = E.Group(env, g)
        s = rng.uniform(0.001, 0.999, 200)
        lo, hi = E.a_range(Gr.p, s)
        u1, u2 = np.sort(rng.uniform(0, 1, (2, 200)), axis=0)
        a1, a2 = lo + u1 * (hi - lo), lo + u2 * (hi - lo)
        f1, f2 = Gr.phi(s, a1), Gr.phi(s, a2)
        viol["phi_a"] += int(((f2[0] > f1[0] + 1e-13) | (f2[1] > f1[1] + 1e-13)).sum())
        viol["phi_range"] += int(((f1[1] < -1e-13) | (f1[1] > 1 + 1e-13) | (f1[0] < -1e-13)).sum())
        # s monotone at fixed a (where feasible)
        s2 = np.minimum(s + rng.uniform(0, 0.2, 200), 0.999)
        aa = np.clip(a1, *E.a_range(Gr.p, s2))
        ok = np.abs(aa - a1) < 1e-15
        g1, g2 = Gr.phi(s, a1), Gr.phi(s2, a1)
        viol["phi_s"] += int((ok & ((g2[0] < g1[0] - 1e-13) | (g2[1] < g1[1] - 1e-13))).sum())
        # interval property of {a : p_limit <= pbar}
        for si in rng.uniform(0.01, 0.99, 10):
            lo1, hi1 = E.a_range(Gr.p, si)
            A = np.linspace(lo1, hi1, 400)
            pl = Gr.p_limit(np.full_like(A, si), A)
            for pbar in np.quantile(pl, [0.1, 0.4, 0.7]):
                feas = pl <= pbar
                idx = np.flatnonzero(feas)
                if idx.size and (idx[-1] - idx[0] + 1) != idx.size:
                    viol["interval"] += 1
            # which rec-HOLD set binds among (x=1,z=1), (x=1,z=0), (x=0,y=1,z)
            gn = Gr.gains(np.full_like(A, si), A)
            iHOLD = [j for j, I in enumerate(E.INFOSETS) if I[3] == 0]
            jm = np.array(iHOLD)[np.argmax(gn[:, iHOLD], axis=1)]
            for j in set(jm.tolist()):
                x, z, y, rec = E.INFOSETS[j]
                if x == 0:
                    viol["hold_set_x0_binds"] += 1
                if z == 0:
                    viol["z0_binds"] += 1
                    if len(z0_examples) < 5:
                        z0_examples.append(dict(N=env.N, k=env.k, d=env.degr[g], p=Gr.p,
                                                pz=np.asarray(env.pz).tolist(), s=float(si)))
            # closed form of a at the (1,1,.,HOLD) level set
            j11 = E.INFOSETS.index((1, 1, 0, 0))
            a_mid = A[len(A) // 2]
            lev = Gr.gains(si, a_mid)[j11]
            viol["closed_form"] = max(viol["closed_form"], abs(float(Gr.a_hi_closed(si, lev)) - a_mid))
out["P3_checks"] = viol
out["z0_binding_examples"] = z0_examples

# ---- (P4) relaxed optimum structure: solve_R vs dense brute force over R ----
bf = []
for _ in range(60):
    env = rand_env()
    GL, GH = E.env_groups(env)
    # pbar between the min and the max of p over a coarse sample
    tlo, thi = O.t_range(env)
    t = np.linspace(tlo, thi, 161)
    best = -np.inf
    sL, sH = t / env.nL, (env.k - t) / env.nH
    A = np.linspace(0, 1, 161)
    # sample p values to set pbar
    lo, hi = E.a_range(GL.p, sL[80]); pl_s = GL.p_limit(sL[80], lo + A * (hi - lo))
    pbar = float(np.quantile(pl_s, 0.5))
    for i in range(len(t)):
        loL, hiL = E.a_range(GL.p, sL[i]); loH, hiH = E.a_range(GH.p, sH[i])
        aL = loL + A * (hiL - loL); aH = loH + A * (hiH - loH)
        okL = GL.p_limit(sL[i], aL) <= pbar; okH = GH.p_limit(sH[i], aH) <= pbar
        if okL.any() and okH.any():
            w = env.nL * GL.W(sL[i], aL[okL]).max() + env.nH * GH.W(sH[i], aH[okH]).max()
            best = max(best, w)
    r = O.solve_R(env, pbar, nt=161)
    if r is None and not np.isfinite(best):
        continue
    bf.append(dict(N=env.N, k=env.k, pbar=pbar, brute=float(best),
                   structured=None if r is None else r["W"]))
out["P4_bruteforce"] = dict(n=len(bf), max_shortfall=float(max(b["brute"] - (b["structured"] or -np.inf)
                                                               for b in bf)), rows=bf)

# ---- (P5) shadow price: envelope formula vs finite difference over R ----
sp = []
for _ in range(40):
    env = rand_env()
    r_inf = O.solve_R(env, np.inf, nt=801)
    if r_inf is None:
        continue
    GL, GH = E.env_groups(env)
    p_inf = max(GL.p_limit(r_inf["sL"], r_inf["aL"]), GH.p_limit(r_inf["sH"], r_inf["aH"]))
    pbar = float(p_inf) - 0.03
    r0 = O.solve_R(env, pbar, nt=4001)
    if r0 is None:
        continue
    h = 1e-4
    r1 = O.solve_R(env, pbar + h, nt=4001)
    fd = (r1["W"] - r0["W"]) / h
    lam = 0.0
    for Gr, s, a in ((GL, r0["sL"], r0["aL"]), (GH, r0["sH"], r0["aH"])):
        amax = E.a_range(Gr.p, s)[1]
        if a < amax - 1e-9:                         # enforcement binds in this group
            e = 1e-7
            dW = (Gr.W(s, a + e) - Gr.W(s, a - e)) / (2 * e)
            dP = (Gr.p_limit(s, a + e) - Gr.p_limit(s, a - e)) / (2 * e)
            lam += Gr.n * float(dW / dP)
    sp.append(dict(N=env.N, k=env.k, fd=float(fd), envelope=lam))
out["P5_shadow_price"] = sp

# ---- not claimed: concavity of U_R(pbar), monotonicity of pi_g1 in pbar, binding switch ----
nc = dict(concavity_violations=0, pi1_nonmonotone=0, n=0, examples=[])
for _ in range(40):
    env = rand_env()
    GL, GH = E.env_groups(env)
    r_inf = O.solve_R(env, np.inf, nt=801)
    uni = J.evaluate(env, np.full(4, env.k / env.N), mode="limit")["p"]
    p_inf = float(max(GL.p_limit(r_inf["sL"], r_inf["aL"]), GH.p_limit(r_inf["sH"], r_inf["aH"])))
    lo_p = min(uni, p_inf) - 0.05
    P = np.linspace(lo_p, p_inf, 25)
    U, P1 = [], []
    for pb in P:
        r = O.solve_R(env, pb, nt=1201)
        U.append(np.nan if r is None else r["W"])
        P1.append(None if r is None else (E.pi_of(GL.p, r["sL"], r["aL"])[1], E.pi_of(GH.p, r["sH"], r["aH"])[1]))
    U = np.array(U)
    ok = np.isfinite(U)
    nc["n"] += 1
    Uv = U[ok]
    if len(Uv) >= 3:
        sec = np.diff(Uv, 2)
        if (sec > 1e-6 * np.abs(Uv).max()).any():
            nc["concavity_violations"] += 1
            if len(nc["examples"]) < 5:
                nc["examples"].append(dict(N=env.N, k=env.k, pz=np.asarray(env.pz).tolist(),
                                           delta=env.delta, delta_y=env.delta_y,
                                           P=P[ok].tolist(), U=Uv.tolist()))
    p1 = [x for x in P1 if x is not None]
    for g in (0, 1):
        seq = np.array([x[g] for x in p1])
        if (np.diff(seq) > 1e-6).any():
            nc["pi1_nonmonotone"] += 1
            break
out["not_claimed"] = nc
out["cpu_seconds"] = time.process_time() - t0
C.dump(out, "e4_theory_checks.json")
print({k: v for k, v in out.items() if k not in ("P4_bruteforce", "P5_shadow_price", "not_claimed")})
print("P4 n", out["P4_bruteforce"]["n"], "max shortfall", out["P4_bruteforce"]["max_shortfall"])
print("P5", [(round(x["fd"], 4), round(x["envelope"], 4)) for x in sp][:20])
print("not claimed", {k: v for k, v in nc.items() if k != "examples"})
