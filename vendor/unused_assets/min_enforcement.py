"""Exact minimal-enforcement analysis (no learning), v2 chicken, alpha=2.5.

Fixes the criterion mismatch: everything discounted infinite-horizon, gamma=0.95.

For a stationary correlated policy mu (per state), under universal compliance:
  Q_i(s,a) = r_i(s,a) + gamma * E_{s'|s,a}[ V_i(s') ],  V_i(s) = sum_a mu(a|s) Q_i(s,a)
Minimal per-step penalty making compliance IC (one-shot deviation principle):
  p*(mu) = max_i max_{s: reachable} max_{a_i: mu_i(a_i|s)>0} max_{a_i' != a_i}
             sum_{a_-i} mu(a_-i | s, a_i) [ Q_i(s, a_i', a_-i) - Q_i(s, a_i, a_-i) ]
(clipped at 0). This is the exact enforcement magnitude that must be committed;
expected on-path payment is 0 for any p >= p*, so E|tau| is NOT the right objective.

Frontier: target policies mu_w = w on (C,C), (1-w)/2 each on (D,C),(C,D), 0 on (D,D),
in both states. Report discounted raw welfare and p*(w).
Also: RI-transfer comparison at its exact best (beta sweep) -> welfare and on-path deficit.
"""
import numpy as np
import toy_ce_transfer as m

m.ENV = "v2"
ALPHA = 2.5
G = 0.95

def policy_eval(tables, mu, use_ri):
    """Discounted Q_i and V_i under stationary correlated policy mu (list of (2,2))."""
    R1,R2,T1,T2,W,P1 = tables
    R = (R1, R2); TT = (T1, T2)
    # V_i(s) solves linear system
    # V_i(s) = sum_a mu(a|s)[ r_i(s,a) + gamma( P1 V_i(1) + (1-P1) V_i(0) ) ]
    V = []
    for i in (0,1):
        A = np.eye(2); b = np.zeros(2)
        for s in range(2):
            for a1 in range(2):
                for a2 in range(2):
                    pr = mu[s][a1,a2]
                    if pr < 1e-15: continue
                    r = R[i][s,a1,a2] + (TT[i][s,a1,a2] if use_ri else 0.0)
                    b[s] += pr*r
                    A[s,1] -= pr*G*P1[s,a1,a2]
                    A[s,0] -= pr*G*(1-P1[s,a1,a2])
        V.append(np.linalg.solve(A, b))
    Q = []
    for i in (0,1):
        Qi = np.zeros((2,2,2))
        for s in range(2):
            for a1 in range(2):
                for a2 in range(2):
                    r = R[i][s,a1,a2] + (TT[i][s,a1,a2] if use_ri else 0.0)
                    Qi[s,a1,a2] = r + G*(P1[s,a1,a2]*V[i][1] + (1-P1[s,a1,a2])*V[i][0])
        Q.append(Qi)
    return Q, V

def min_enforcement(tables, mu, use_ri=False):
    """Exact minimal per-step penalty p* for compliance IC under mu."""
    Q, V = policy_eval(tables, mu, use_ri)
    worst = 0.0; where = None
    for i in (0,1):
        for s in range(2):
            marg = mu[s].sum(axis=1-i)
            for a_i in range(2):
                if marg[a_i] < 1e-12: continue
                for a_ip in range(2):
                    if a_ip == a_i: continue
                    gain = 0.0
                    for a_o in range(2):
                        pr = (mu[s][a_i,a_o] if i == 0 else mu[s][a_o,a_i]) / marg[a_i]
                        if pr < 1e-15: continue
                        a1d, a2d = (a_ip, a_o) if i == 0 else (a_o, a_ip)
                        a1c, a2c = (a_i, a_o) if i == 0 else (a_o, a_i)
                        gain += pr*(Q[i][s,a1d,a2d] - Q[i][s,a1c,a2c])
                    if gain > worst:
                        worst = gain; where = (i, s, a_i, a_ip)
    return max(0.0, worst), where

def disc_welfare(tables, mu, use_ri=False):
    """Discounted expected raw welfare from s=0 (raw r only, excludes transfers)."""
    R1,R2,T1,T2,W,P1 = tables
    A = np.eye(2); b = np.zeros(2)
    for s in range(2):
        for a1 in range(2):
            for a2 in range(2):
                pr = mu[s][a1,a2]
                if pr < 1e-15: continue
                b[s] += pr*W[s,a1,a2]
                A[s,1] -= pr*G*P1[s,a1,a2]
                A[s,0] -= pr*G*(1-P1[s,a1,a2])
    return float(np.linalg.solve(A, b)[0])

def on_path_deficit(tables, mu):
    """Discounted on-path RI transfer flow D = sum_i tau_i (raw-basis accounting)."""
    R1,R2,T1,T2,W,P1 = tables
    A = np.eye(2); b = np.zeros(2)
    for s in range(2):
        for a1 in range(2):
            for a2 in range(2):
                pr = mu[s][a1,a2]
                if pr < 1e-15: continue
                b[s] += pr*(T1[s,a1,a2] + T2[s,a1,a2])
                A[s,1] -= pr*G*P1[s,a1,a2]
                A[s,0] -= pr*G*(1-P1[s,a1,a2])
    return float(np.linalg.solve(A, b)[0])

def mix(w):
    M = np.zeros((2,2))
    M[1,1] = w; M[0,1] = (1-w)/2; M[1,0] = (1-w)/2
    return [M.copy(), M.copy()]

if __name__ == "__main__":
    tb = m.build_tables(ALPHA, 0.0)
    print(f"=== exact minimal-enforcement frontier (v2 chicken, alpha={ALPHA}, gamma={G}) ===")
    print("target mu_w: w on (C,C), (1-w)/2 each on (D,C)/(C,D); all discounted, no criterion mismatch")
    hdr_last = "binding (i,s,a,adev)"
    print(f"{'w(CC)':>6} {'W_disc(raw)':>12} {'p* (min enforce)':>17} {hdr_last:>20}")
    for w in [0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]:
        mu = mix(w)
        Wd = disc_welfare(tb, mu)
        p, wh = min_enforcement(tb, mu)
        print(f"{w:>6.2f} {Wd:>12.2f} {p:>17.4f} {str(wh):>20}")

    print("\n--- reference: unenforced CE (p=0) and pure Nash ---")
    # utilitarian CE of the raw discounted game, from exact CE-VI
    from compliance_toy import exact_ce_vi_p
    mu_ce = exact_ce_vi_p(tb, 0.0)
    print(f"exact CE (p=0):   mu(s0)={np.round(mu_ce[0].flatten(),3)}  W_disc={disc_welfare(tb,mu_ce):.2f}  "
          f"p*={min_enforcement(tb,mu_ce)[0]:.4f}")
    mu_nash = [np.array([[0.,1.],[0.,0.]]), np.array([[0.,1.],[0.,0.]])]  # (D,C) pure
    print(f"pure Nash (D,C):  W_disc={disc_welfare(tb,mu_nash):.2f}  p*={min_enforcement(tb,mu_nash)[0]:.4f}")

    print("\n--- RI transfer (recommendation-independent, marginal contribution) at its exact best ---")
    from verify_toy import exact_ce_vi as exact_ce_vi_ri
    print(f"{'beta':>5} {'mu(s0) [DD,DC,CD,CC]':>26} {'W_disc(raw)':>12} {'D_disc':>9} {'p* needed':>10}")
    for beta in [0.25, 0.5, 1.0, 2.0, 3.0, 4.0, 6.0]:
        tbb = m.build_tables(ALPHA, beta)
        res = exact_ce_vi_ri(tbb, True)
        mu_ri = res["mu_final"]
        Wd = disc_welfare(tbb, mu_ri)
        D  = on_path_deficit(tbb, mu_ri)
        p, _ = min_enforcement(tbb, mu_ri, use_ri=True)
        print(f"{beta:>5.2f} {str(np.round(mu_ri[0].flatten(),3)):>26} {Wd:>12.2f} {D:>9.2f} {p:>10.4f}")

    print("\n--- cost of enforcement vs cost of subsidy, at matched welfare ---")
    tgt = disc_welfare(tb, mix(1.0))
    print(f"full-CC welfare target W_disc={tgt:.2f}")
    p_star, _ = min_enforcement(tb, mix(1.0))
    print(f"  compliance transfer: commit p={p_star:.4f}/step off-path; on-path D=0, T_gross=0")
    reach = None
    for beta in np.arange(0.0, 8.01, 0.25):
        tbb = m.build_tables(ALPHA, float(beta))
        mu_ri = exact_ce_vi_ri(tbb, True)["mu_final"]
        if disc_welfare(tbb, mu_ri) >= tgt - 1e-6:
            reach = (float(beta), on_path_deficit(tbb, mu_ri)); break
    if reach:
        print(f"  RI transfer: needs beta={reach[0]:.2f}, on-path discounted deficit D={reach[1]:.2f}")
    else:
        print(f"  RI transfer: does NOT reach this welfare for beta up to 8.0 (checked)")
