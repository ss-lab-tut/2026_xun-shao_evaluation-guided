"""Four-arm decomposition, all arms implemented as private-recommendation mediators
over the SAME augmented state (x_i, z, y_i is irrelevant here: rules ignore y):

 A  fixed subset      : grids 0..k-1 recommended SELL in z=1, always
 B  independent       : each grid recommended SELL w.p. k/N in z=1, independently
 C  uniform k-subset  : each period a uniformly random size-k subset recommended SELL in z=1
 D  balanced rotation : public 2-signal rotation of a size-k duty (k<=N/2 uses disjoint sets)

Isolations: B-A grid-identity fixation | C-B cross-sectional correlation (Var(C)=0) | D-C temporal structure.

Exact machinery: for each arm we need, from deviator i's viewpoint,
   P(rec_i | z), and  P(C_{-i} = c | z, rec_i)
plus per-grid stationary (x,z). Welfare = sum_i E[private_i]. p_needed by
one-shot deviation against compliant continuation values.
 A: rec deterministic; C_{-i} = k-1{i<k} sellers minus... others deterministic.
 B: rec_i ~ Bern(k/N) indep; C_{-i} ~ Binomial(N-1, k/N), independent of rec_i.
 C: P(rec_i=SELL)=k/N; given rec_i=SELL, C_{-i}=k-1 exactly; given HOLD, C_{-i}=k.
 D: as before via the public signal (handled by existing structured code).
"""
import numpy as np
import synthesis as S
from scipy.stats import binom

def stationary_and_values(N, z_sell_prob_given_recSELL, rec_dist, cminus_dist, k=None):
    """Generic: rec_dist[z] = P(rec=SELL | z); cminus_dist[(z, rec)] = array over c.
       Rules: comply exactly with rec (SELL only possible in z=1 here).
       Returns V_f (2x2), ER table, stationary (x,z) dist, welfare contribution fn."""
    # E_C[reward] per (z, rec, x, a):
    ER = {}
    for z in range(2):
        for rec in (S.HOLD, S.SELL):
            dm = cminus_dist[(z, rec)]
            cs = np.arange(len(dm))
            for a in (S.HOLD, S.SELL):
                C = cs + (1 if a == S.SELL else 0)
                for x in range(2):
                    ER[(z, rec, x, a)] = float(dm @ np.array(
                        [S.base_reward(a, x, z, float(c), N) - S.charge(float(c), N) for c in C]))
    # compliant V_f(x,z): action = rec, rec ~ rec_dist[z]; y matters only via next_x
    A = np.eye(4); b = np.zeros(4)
    idx = lambda x, z: 2*x + z
    for x in range(2):
        for z in range(2):
            r = idx(x, z)
            for rec in (S.HOLD, S.SELL):
                pr = rec_dist[z] if rec == S.SELL else 1-rec_dist[z]
                if pr < 1e-15: continue
                for y in (0, 1):
                    py = S.PY if y == 1 else 1-S.PY
                    b[r] += pr*py*ER[(z, rec, x, rec)]
                    x2 = S.next_x(rec, x, y)
                    for z2 in range(2):
                        A[r, idx(x2, z2)] -= pr*py*S.GAMMA_D*S.PZ[z, z2]
    Vf = np.linalg.solve(A, b).reshape(2, 2)
    # one-shot deviation gain vs compliant continuation
    worst = 0.0
    for x in range(2):
        for z in range(2):
            for rec in (S.HOLD, S.SELL):
                pr = rec_dist[z] if rec == S.SELL else 1-rec_dist[z]
                if pr < 1e-15: continue
                for y in (0, 1):
                    def val(a):
                        er = ER[(z, rec, x, a)]
                        x2 = S.next_x(a, x, y)
                        return er + S.GAMMA_D*float(S.PZ[z] @ Vf[x2])
                    worst = max(worst, val(1-rec) - val(rec))
    # stationary (x,z)
    d = np.zeros((2, 2)); d[1, 0] = 1.0
    for _ in range(3000):
        nd = np.zeros((2, 2))
        for x in range(2):
            for z in range(2):
                if d[x, z] < 1e-16: continue
                for rec in (S.HOLD, S.SELL):
                    pr = rec_dist[z] if rec == S.SELL else 1-rec_dist[z]
                    if pr < 1e-15: continue
                    for y in (0, 1):
                        py = S.PY if y == 1 else 1-S.PY
                        x2 = S.next_x(rec, x, y)
                        nd[x2, :] += d[x, z]*pr*py*S.PZ[z, :]
        if np.abs(nd-d).max() < 1e-14:
            d = nd; break
        d = nd
    # expected per-period private reward
    ev = 0.0
    for x in range(2):
        for z in range(2):
            for rec in (S.HOLD, S.SELL):
                pr = rec_dist[z] if rec == S.SELL else 1-rec_dist[z]
                if pr < 1e-15: continue
                ev += d[x, z]*pr*ER[(z, rec, x, rec)]
    return ev, max(0.0, worst)

def arm_A(N, k):
    """fixed subset: heterogeneous across grids -> evaluate sellers and holders separately."""
    tot = 0.0; worst = 0.0
    for role_sell in (True, False):
        n_role = k if role_sell else N-k
        if n_role == 0: continue
        rec_dist = [0.0, 1.0 if role_sell else 0.0]
        cm = {}
        for z in range(2):
            others = k - (1 if (role_sell and z == 1) else 0) if z == 1 else 0
            for rec in (S.HOLD, S.SELL):
                dmn = np.zeros(N); dmn[others if z == 1 else 0] = 1.0
                cm[(z, rec)] = dmn
        ev, w = stationary_and_values(N, None, rec_dist, cm)
        tot += n_role*ev; worst = max(worst, w)
    return tot, worst

def arm_B(N, k):
    rec_dist = [0.0, k/N]
    cm = {}
    for z in range(2):
        for rec in (S.HOLD, S.SELL):
            if z == 1:
                cm[(z, rec)] = binom.pmf(np.arange(N), N-1, k/N)
            else:
                d0 = np.zeros(N); d0[0] = 1.0; cm[(z, rec)] = d0
    ev, w = stationary_and_values(N, None, rec_dist, cm)
    return N*ev, w

def arm_C(N, k):
    rec_dist = [0.0, k/N]
    cm = {}
    for z in range(2):
        for rec in (S.HOLD, S.SELL):
            d0 = np.zeros(N)
            if z == 1:
                d0[k-1 if rec == S.SELL else k] = 1.0
            else:
                d0[0] = 1.0
            cm[(z, rec)] = d0
    ev, w = stationary_and_values(N, None, rec_dist, cm)
    return N*ev, w

def arm_D(N, k):
    import structured as ST
    nu, q = ST.rule(N, [0, k], Wn=2, rotate=True)
    return S.exact_welfare(nu, q, N), ST.p_needed_local(nu, q, N)

if __name__ == "__main__":
    import sys, time
    Ns = [int(x) for x in sys.argv[1:]] or [8, 16]
    for N in Ns:
        t0 = time.time()
        print(f"\n===== N={N}: four-arm decomposition (exact W and p_needed) =====")
        print(f"{'k':>3} | {'A fixed':>17} | {'B indep':>17} | {'C unif-k':>17} | {'D rotate':>17}")
        print(f"{'':>3} | {'W':>8}{'p':>9} | {'W':>8}{'p':>9} | {'W':>8}{'p':>9} | {'W':>8}{'p':>9}")
        ks = [2,3,4,5,6] if N == 8 else [6,8,9,10,12]
        for k in ks:
            rows = [arm_A(N,k), arm_B(N,k), arm_C(N,k), arm_D(N,k)]
            print(f"{k:>3} | " + " | ".join(f"{w:>8.3f}{p:>9.4f}" for w,p in rows))
        print(f"[{time.time()-t0:.0f}s]")
