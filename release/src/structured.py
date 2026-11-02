"""Structured synthesis: concentration schedule + allocation, vs hand-crafted families.
p_needed computed by the one-shot-deviation principle (one policy evaluation per grid),
so entire rule families can be enumerated exactly."""
import numpy as np, itertools, time
import synthesis as S

def compliant_values(nu, qi, N, loo_i):
    """V_f(x,z) for a grid under compliance, and the E_C[reward] table."""
    Wn = nu.shape[1]
    ER = np.zeros((2, Wn, 2, 2))
    for z in range(2):
        for w in range(Wn):
            dm = loo_i[(z, w)]
            cs = np.arange(len(dm))
            for a in (S.HOLD, S.SELL):
                C = cs + (1 if a == S.SELL else 0)
                for x in range(2):
                    ER[z, w, x, a] = float(dm @ np.array(
                        [S.base_reward(a, x, z, float(c), N) - S.charge(float(c), N) for c in C]))
    V = np.zeros((2, 2))
    for _ in range(4000):
        nV = np.zeros((2, 2))
        for x in range(2):
            for z in range(2):
                tot = 0.0
                for w in range(Wn):
                    pw = nu[z, w]
                    if pw < 1e-16: continue
                    for y in (0, 1):
                        py = S.PY if y == 1 else 1-S.PY
                        for a in (S.HOLD, S.SELL):
                            pa = qi[z, w, y] if a == S.SELL else 1-qi[z, w, y]
                            if pa < 1e-16: continue
                            x2 = S.next_x(a, x, y)
                            tot += pw*py*pa*(ER[z, w, x, a] + S.GAMMA_D*float(S.PZ[z] @ nV_prev[x2])
                                             if False else pw*0)
                nV[x, z] = tot
        break
    # explicit linear solve instead (4 unknowns)
    A = np.eye(4); b = np.zeros(4)
    idx = lambda x, z: 2*x + z
    for x in range(2):
        for z in range(2):
            r = idx(x, z)
            for w in range(Wn):
                pw = nu[z, w]
                if pw < 1e-16: continue
                for y in (0, 1):
                    py = S.PY if y == 1 else 1-S.PY
                    for a in (S.HOLD, S.SELL):
                        pa = qi[z, w, y] if a == S.SELL else 1-qi[z, w, y]
                        if pa < 1e-16: continue
                        b[r] += pw*py*pa*ER[z, w, x, a]
                        x2 = S.next_x(a, x, y)
                        for z2 in range(2):
                            A[r, idx(x2, z2)] -= pw*py*pa*S.GAMMA_D*S.PZ[z, z2]
    V = np.linalg.solve(A, b).reshape(2, 2)
    return V, ER

def p_needed_local(nu, q, N):
    """Exact minimal enforcement by the one-shot-deviation principle."""
    Wn = nu.shape[1]
    loo = {(z, w): S.loo_convolutions(list(S.sell_probs(q, z, w)))
           for z in range(2) for w in range(Wn)}
    worst = 0.0
    for i in range(N):
        loo_i = {k: v[i] for k, v in loo.items()}
        V, ER = compliant_values(nu, q[i], N, loo_i)
        for x in range(2):
            for z in range(2):
                for y in (0, 1):
                    jw = np.zeros((Wn, 2))
                    for w in range(Wn):
                        jw[w, S.SELL] = nu[z, w]*q[i, z, w, y]
                        jw[w, S.HOLD] = nu[z, w]*(1-q[i, z, w, y])
                    for rec in (S.HOLD, S.SELL):
                        prec = jw[:, rec].sum()
                        if prec < 1e-14: continue
                        post = jw[:, rec]/prec
                        def val(a):
                            er = float(post @ ER[z, :, x, a])
                            x2 = S.next_x(a, x, y)
                            return er + S.GAMMA_D*float(S.PZ[z] @ V[x2])
                        alt = 1 - rec
                        worst = max(worst, val(alt) - val(rec))
    return max(0.0, worst)

def rule(N, k_by_z, y_cond=False, Wn=1, rotate=False):
    """k_by_z[z] grids SELL in regime z; optionally only when y_i=1;
       optionally rotate the selected subset across signal values w."""
    nu = np.ones((2, Wn))/Wn
    q = np.zeros((N, 2, Wn, 2))
    for z in range(2):
        k = k_by_z[z]
        for w in range(Wn):
            sel = [(j + w*k) % N for j in range(k)] if rotate else list(range(k))
            for i in sel:
                if y_cond: q[i, z, w, 1] = 1.0
                else:      q[i, z, w, :] = 1.0
    return nu, q
