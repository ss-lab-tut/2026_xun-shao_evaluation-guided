"""Verification of the toy implementation, three layers:
  A) solve_ce unit tests on textbook games with known equilibria.
  B) Exact, learning-free analysis of v1/v2:
     - enumerate all pure stationary Markov policies, find all pure MPE of the
       raw and modified (r~) games under discounted criterion, report their RAW welfare;
     - exact CE value iteration (Correlated-Q operator with utilitarian LP selector)
       on exact tables; report convergence/cycling and RAW welfare of resulting mu.
     If exact CE-VI matches learning results, the negative result is structural.
     If exact CE-VI shows the interaction that learning missed, it is a learning failure.
  C) (run separately) full v1 rerun after the hash fix.
"""
import numpy as np
import toy_ce_transfer as m
from toy_ce_transfer import solve_ce

GAMMA = 0.95
T_H = 20

# ---------- A) LP unit tests ----------
def test_lp():
    print("=== A) solve_ce unit tests ===")
    # Prisoner's dilemma: actions 0=D,1=C. Unique CE = (D,D).
    Q1 = np.array([[1.0, 4.0],[0.0, 3.0]])  # Q1[a1,a2]
    Q2 = Q1.T.copy()
    mu = solve_ce(Q1, Q2)
    print("PD: mu=\n", np.round(mu,3), " -> expect all mass on (D,D)=[0,0]:",
          "PASS" if mu[0,0] > 0.99 else "FAIL")
    # Chicken: 0=D,1=C: (D,D)=(-4,-4),(D,C)=(5,1),(C,D)=(1,5),(C,C)=(3,3)
    Q1 = np.array([[-4.0, 5.0],[1.0, 3.0]]); Q2 = Q1.T.copy()
    mu = solve_ce(Q1, Q2)
    val = float(np.sum(mu*(Q1+Q2)))
    # known: utilitarian CE can weight (C,C); must beat best pure Nash sum=6
    # verify constraints hold numerically
    ok = True
    for a1 in range(2):
        g = sum(mu[a1,a2]*(Q1[a1,a2]-Q1[1-a1,a2]) for a2 in range(2))
        ok &= g >= -1e-8
    for a2 in range(2):
        g = sum(mu[a1,a2]*(Q2[a1,a2]-Q2[a1,1-a2]) for a1 in range(2))
        ok &= g >= -1e-8
    print(f"Chicken: mu=\n{np.round(mu,3)}\n utilitarian value={val:.3f} "
          f"(best pure Nash sum=6.0) constraints_ok={ok} ->",
          "PASS" if (ok and val >= 6.0 - 1e-6) else "FAIL")
    # Pure coordination: (0,0)=(2,2),(1,1)=(1,1), off-diag 0 -> CE mass on (0,0)
    Q1 = np.array([[2.0,0.0],[0.0,1.0]]); Q2 = Q1.copy()
    mu = solve_ce(Q1, Q2)
    print("Coordination: mass on (0,0) =", round(float(mu[0,0]),3),
          "->", "PASS" if mu[0,0] > 0.99 else "FAIL")

# ---------- exact machinery ----------
def exact_tables(env, alpha, beta):
    m.ENV = env
    return m.build_tables(alpha, beta)

def raw_welfare_of_mu(tables, mu_by_state):
    """Exact expected raw welfare over T_H steps from s=0 under state policies mu."""
    R1,R2,T1,T2,W,P1 = tables
    p = np.array([1.0, 0.0])  # state distribution
    tot = 0.0
    for t in range(T_H):
        step = 0.0; p_next = np.zeros(2)
        for s in range(2):
            if p[s] < 1e-12: continue
            mu_s = mu_by_state[s]
            for a1 in range(2):
                for a2 in range(2):
                    pr = p[s]*mu_s[a1,a2]
                    if pr < 1e-15: continue
                    step += pr*W[s,a1,a2]
                    p_next[1] += pr*P1[s,a1,a2]
                    p_next[0] += pr*(1-P1[s,a1,a2])
        tot += step; p = p_next
    return tot

def pure_policy_value(tables, pol1, pol2, use_transfer):
    """Discounted values V1,V2 (2,) of pure stationary joint policy; pol_i: s->a."""
    R1,R2,T1,T2,W,P1 = tables
    P = np.zeros((2,2)); r1 = np.zeros(2); r2 = np.zeros(2)
    for s in range(2):
        a1, a2 = pol1[s], pol2[s]
        r1[s] = R1[s,a1,a2] + (T1[s,a1,a2] if use_transfer else 0.0)
        r2[s] = R2[s,a1,a2] + (T2[s,a1,a2] if use_transfer else 0.0)
        P[s,1] = P1[s,a1,a2]; P[s,0] = 1-P[s,1]
    A = np.eye(2) - GAMMA*P
    return np.linalg.solve(A, r1), np.linalg.solve(A, r2)

def best_response_value(tables, opp_pol, agent, use_transfer):
    """Exact discounted best-response value for `agent` vs fixed opponent policy (DP over 4 own pure policies suffices for 2 states)."""
    best = -1e18
    for own in [(0,0),(0,1),(1,0),(1,1)]:
        if agent == 0:
            v1, _ = pure_policy_value(tables, own, opp_pol, use_transfer)
            best = max(best, v1[0])
        else:
            _, v2 = pure_policy_value(tables, opp_pol, own, use_transfer)
            best = max(best, v2[0])
    return best

def enumerate_pure_mpe(tables, use_transfer):
    """All pure stationary MPE (deviations within pure stationary policies)."""
    pols = [(0,0),(0,1),(1,0),(1,1)]
    mpe = []
    for p1 in pols:
        for p2 in pols:
            v1, v2 = pure_policy_value(tables, p1, p2, use_transfer)
            if v1[0] >= best_response_value(tables, p2, 0, use_transfer) - 1e-8 and \
               v2[0] >= best_response_value(tables, p1, 1, use_transfer) - 1e-8:
                mu = [np.zeros((2,2)) for _ in range(2)]
                for s in range(2): mu[s][p1[s], p2[s]] = 1.0
                mpe.append((p1, p2, raw_welfare_of_mu(tables, mu)))
    return mpe

def exact_ce_vi(tables, use_transfer, sweeps=300):
    """Exact Correlated-Q value iteration with utilitarian CE selector.
       Returns final mu, raw welfare, and cycling diagnostics."""
    R1,R2,T1,T2,W,P1 = tables
    Q1 = np.zeros((2,2,2)); Q2 = np.zeros((2,2,2))
    mus, wraws = [], []
    for it in range(sweeps):
        mu = [solve_ce(Q1[s], Q2[s]) for s in range(2)]
        mus.append(mu); wraws.append(raw_welfare_of_mu(tables, mu))
        V1 = np.array([float(np.sum(mu[s]*Q1[s])) for s in range(2)])
        V2 = np.array([float(np.sum(mu[s]*Q2[s])) for s in range(2)])
        nQ1 = np.zeros_like(Q1); nQ2 = np.zeros_like(Q2)
        for s in range(2):
            for a1 in range(2):
                for a2 in range(2):
                    r1 = R1[s,a1,a2] + (T1[s,a1,a2] if use_transfer else 0.0)
                    r2 = R2[s,a1,a2] + (T2[s,a1,a2] if use_transfer else 0.0)
                    ev1 = P1[s,a1,a2]*V1[1] + (1-P1[s,a1,a2])*V1[0]
                    ev2 = P1[s,a1,a2]*V2[1] + (1-P1[s,a1,a2])*V2[0]
                    nQ1[s,a1,a2] = r1 + GAMMA*ev1
                    nQ2[s,a1,a2] = r2 + GAMMA*ev2
        dQ = max(np.abs(nQ1-Q1).max(), np.abs(nQ2-Q2).max())
        Q1, Q2 = nQ1, nQ2
    tail = wraws[-50:]
    return dict(w_last=wraws[-1], w_tail_mean=float(np.mean(tail)),
                w_tail_minmax=(float(np.min(tail)), float(np.max(tail))),
                dQ_final=float(dQ),
                mu_final=mus[-1])

def analyze(env, alpha, betas):
    print(f"\n=== B) exact (learning-free) analysis: {env}, alpha={alpha} ===")
    tb0 = exact_tables(env, alpha, 0.0)
    mpe0 = enumerate_pure_mpe(tb0, False)
    best0 = max([w for _,_,w in mpe0], default=float('nan'))
    print(f"raw game: pure MPE count={len(mpe0)}, best raw welfare={best0:.1f}"
          f"  (policies: {[(p1,p2,round(w,1)) for p1,p2,w in mpe0]})")
    ce0 = exact_ce_vi(tb0, False)
    print(f"raw game: exact CE-VI  W_raw last={ce0['w_last']:.1f} "
          f"tail mean={ce0['w_tail_mean']:.1f} tail range={ce0['w_tail_minmax']}"
          f" dQ={ce0['dQ_final']:.2e}")
    for beta in betas:
        tb = exact_tables(env, alpha, beta)
        mpe = enumerate_pure_mpe(tb, True)
        best = max([w for _,_,w in mpe], default=float('nan'))
        ce = exact_ce_vi(tb, True)
        print(f"beta={beta:4.2f}: modified-game pure MPE best RAW welfare={best:7.1f} "
              f"(count={len(mpe)}) | exact CE-VI RAW welfare tail mean={ce['w_tail_mean']:7.1f} "
              f"range=({ce['w_tail_minmax'][0]:.1f},{ce['w_tail_minmax'][1]:.1f}) dQ={ce['dQ_final']:.1e}")
        print(f"          -> exact interaction proxy: CE-VI - bestMPE = "
              f"{ce['w_tail_mean']-best:+.1f}   (CE-VI(raw game) - bestMPE(raw) = {ce0['w_tail_mean']-best0:+.1f})")

if __name__ == "__main__":
    test_lp()
    analyze("v1", 2.5, [0.25, 0.5, 1.0])
    analyze("v2", 2.5, [0.25, 0.5, 1.0])
    analyze("v2", 4.0, [0.25, 0.5, 1.0])
