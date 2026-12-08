"""Reviewer's independent check of two closed forms used by the OLD manuscript's Theorem 1
(tcns/body.tex, Lemma 'Stationary charge' and the phi system of Prop. 'Coupling representation').
Builds the 4-state compliance chain on (x,z) from the model text only; no repository code is imported.
usage: python old_lemma_check.py <out.json>"""
import json, sys
import numpy as np
rng = np.random.default_rng(2026)
worst = dict(stationary=0.0, phi=0.0); n = 0
for _ in range(2000):
    P01, P10 = rng.uniform(.05, .6, 2); P00, P11 = 1 - P01, 1 - P10
    p = rng.uniform(.2, .8); s = rng.uniform(.05, .9); a = rng.uniform(max(0, p - s), min(p, 1 - s))
    b = 1 - s - a; g = rng.uniform(.8, .99)
    Pz = np.array([[P00, P01], [P10, P11]]); zeta1 = P01 / (P01 + P10)
    # state order (x,z): (0,0),(0,1),(1,0),(1,1); x transition happens within the current period z
    K = np.zeros((4, 4))
    for x in (0, 1):
        for z in (0, 1):
            if z == 1:
                nx = {1: [(0, s), (1, 1 - s)], 0: [(1, a), (0, 1 - a)]}[x]
            else:
                nx = {1: [(1, 1.0)], 0: [(1, p), (0, 1 - p)]}[x]
            for x2, px in nx:
                for z2 in (0, 1):
                    K[2 * x + z, 2 * x2 + z2] += px * Pz[z, z2]
    w, V = np.linalg.eig(K.T); st = np.real(V[:, np.argmin(abs(w - 1))]); st /= st.sum()
    rho1 = (1 - p) * P01 / (1 - (1 - p) * P00); eps = P11 + P10 * rho1
    closed = zeta1 * (1 - eps * s / (1 - eps * b))
    worst['stationary'] = max(worst['stationary'], abs(st[3] - closed))
    # phi system (eq:phi): phi1 = s + b g sum P1z' phi(z'), phi0 = (1-p) g sum P0z' phi(z')
    A = np.array([[1 - b * g * P11, -b * g * P10], [-(1 - p) * g * P01, 1 - (1 - p) * g * P00]])
    phi1, phi0 = np.linalg.solve(A, [s, 0])
    rho = (1 - p) * g * P01 / (1 - (1 - p) * g * P00); e = P11 + P10 * rho
    worst['phi'] = max(worst['phi'], abs(phi1 - s / (1 - g * e * b)), abs(phi0 - rho * phi1))
    n += 1
worst['cases'] = n
json.dump(worst, open(sys.argv[1], 'w'), indent=1); print(worst)
