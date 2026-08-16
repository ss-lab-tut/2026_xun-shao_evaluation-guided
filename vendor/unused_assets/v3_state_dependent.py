"""v3: energy-flavoured environment with STATE-VARYING conflict intensity,
to test scalar margin m vs state-dependent margin m(s) under a binding
enforcement cap p_max.

Why a cap is needed for the question to be meaningful: pure penalties cost
nothing on-path, so raising p is free. State-dependent enforcement only buys
something when the contractually available penalty is finite and insufficient
in SOME states. Then a scalar margin must back off everywhere to fix the worst
state; m(s) backs off only where the constraint binds.

States s in {0,1,2} = scarcity/stress level (low, mid, high).
Actions: 0 = SELL (export aggressively: high private revenue, causes congestion)
         1 = HOLD (charge/curtail: lower private revenue, no congestion)
Stage payoffs, with state-dependent private gain from selling g_s and
congestion cost c_s:
   (HOLD,HOLD): r_i = 3                          -> W = 6
   (SELL,HOLD): seller 3+g_s, holder 0.5         -> W = 3.5+g_s
   (SELL,SELL): both -c_s                        -> W = -2 c_s
g = (0.5, 1.5, 2.4)  -> conflict intensity rises with scarcity
c = (1.0, 2.0, 3.0)
(HOLD,HOLD) is the welfare optimum in every state since g_s < 2.5.
Transitions: exogenous scarcity chain, pushed toward high stress by mutual
selling (congestion begets stress):
   base chain P0, plus if both SELL -> mix toward s=2.
"""
import numpy as np, itertools, time
from scipy.optimize import linprog

G = 0.95
NS, NA = 3, 2
GS = np.array([0.5, 1.5, 2.4])
CS = np.array([1.0, 2.0, 3.0])
P_BASE = np.array([[0.70, 0.25, 0.05],
                   [0.25, 0.50, 0.25],
                   [0.10, 0.30, 0.60]])
P_STRESS = np.array([0.05, 0.25, 0.70])   # transition when both SELL

def build_v3():
    R = np.zeros((2, NS, NA, NA)); W = np.zeros((NS, NA, NA))
    P = np.zeros((NS, NA, NA, NS))
    for s in range(NS):
        for a1 in range(NA):
            for a2 in range(NA):
                if a1 == 1 and a2 == 1:
                    r1 = r2 = 3.0
                elif a1 == 0 and a2 == 1:
                    r1, r2 = 3.0 + GS[s], 0.5
                elif a1 == 1 and a2 == 0:
                    r1, r2 = 0.5, 3.0 + GS[s]
                else:
                    r1 = r2 = -CS[s]
                R[0, s, a1, a2], R[1, s, a1, a2] = r1, r2
                W[s, a1, a2] = r1 + r2
                P[s, a1, a2] = P_STRESS if (a1 == 0 and a2 == 0) else P_BASE[s]
    return R, W, P

R, WT, PT = build_v3()

# ---------- exact machinery (n-state) ----------
def policy_eval(mu):
    """mu: list of NS arrays (NA,NA). Returns Q[i][s,a1,a2], V[i][s], discounted."""
    V = []
    for i in (0, 1):
        A = np.eye(NS); b = np.zeros(NS)
        for s in range(NS):
            for a1 in range(NA):
                for a2 in range(NA):
                    pr = mu[s][a1, a2]
                    if pr < 1e-15: continue
                    b[s] += pr * R[i, s, a1, a2]
                    A[s] -= pr * G * PT[s, a1, a2]
        V.append(np.linalg.solve(A, b))
    Q = []
    for i in (0, 1):
        Qi = np.zeros((NS, NA, NA))
        for s in range(NS):
            for a1 in range(NA):
                for a2 in range(NA):
                    Qi[s, a1, a2] = R[i, s, a1, a2] + G * float(PT[s, a1, a2] @ V[i])
        Q.append(Qi)
    return Q, V

def disc_welfare(mu, s0=0):
    A = np.eye(NS); b = np.zeros(NS)
    for s in range(NS):
        for a1 in range(NA):
            for a2 in range(NA):
                pr = mu[s][a1, a2]
                if pr < 1e-15: continue
                b[s] += pr * WT[s, a1, a2]
                A[s] -= pr * G * PT[s, a1, a2]
    return float(np.linalg.solve(A, b)[s0])

def per_state_requirement(mu):
    """Exact minimal per-step penalty needed in each state (one-shot deviation)."""
    Q, _ = policy_eval(mu)
    req = np.zeros(NS)
    for s in range(NS):
        worst = 0.0
        for i in (0, 1):
            marg = mu[s].sum(axis=1 - i)
            for a_i in range(NA):
                if marg[a_i] < 1e-12: continue
                for a_ip in range(NA):
                    if a_ip == a_i: continue
                    gain = 0.0
                    for a_o in range(NA):
                        pr = (mu[s][a_i, a_o] if i == 0 else mu[s][a_o, a_i]) / marg[a_i]
                        if pr < 1e-15: continue
                        d = (a_ip, a_o) if i == 0 else (a_o, a_ip)
                        c = (a_i, a_o) if i == 0 else (a_o, a_i)
                        gain += pr * (Q[i][s, d[0], d[1]] - Q[i][s, c[0], c[1]])
                    worst = max(worst, gain)
        req[s] = max(0.0, worst)
    return req

def solve_ce_state(Q1s, Q2s, slack):
    c = -(Q1s + Q2s).flatten()
    A_ub = []
    for a1 in range(NA):
        row = np.zeros(NA*NA)
        for a2 in range(NA):
            row[a1*NA + a2] = Q1s[a1, a2] - Q1s[1-a1, a2] + slack
        A_ub.append(-row)
    for a2 in range(NA):
        row = np.zeros(NA*NA)
        for a1 in range(NA):
            row[a1*NA + a2] = Q2s[a1, a2] - Q2s[a1, 1-a2] + slack
        A_ub.append(-row)
    res = linprog(c, A_ub=np.array(A_ub), b_ub=np.zeros(len(A_ub)),
                  A_eq=np.ones((1, NA*NA)), b_eq=np.array([1.0]),
                  bounds=[(0, 1)]*(NA*NA), method="highs")
    if res.success:
        x = np.clip(res.x, 0, None); return (x/x.sum()).reshape(NA, NA)
    return np.full((NA, NA), 1.0/(NA*NA))

def exact_selector(slacks, sweeps=400):
    """slacks: array (NS,) of per-state LP slack."""
    Q1 = np.zeros((NS, NA, NA)); Q2 = np.zeros((NS, NA, NA))
    for _ in range(sweeps):
        mu = [solve_ce_state(Q1[s], Q2[s], slacks[s]) for s in range(NS)]
        V1 = np.array([float(np.sum(mu[s]*Q1[s])) for s in range(NS)])
        V2 = np.array([float(np.sum(mu[s]*Q2[s])) for s in range(NS)])
        for s in range(NS):
            for a1 in range(NA):
                for a2 in range(NA):
                    Q1[s,a1,a2] = R[0,s,a1,a2] + G*float(PT[s,a1,a2] @ V1)
                    Q2[s,a1,a2] = R[1,s,a1,a2] + G*float(PT[s,a1,a2] @ V2)
    return [solve_ce_state(Q1[s], Q2[s], slacks[s]) for s in range(NS)]

# ---------- learning ----------
def sample_joint(mu, u):
    flat = mu.flatten(); cs = np.cumsum(flat)
    idx = int(np.searchsorted(cs, u*cs[-1], side="right")); idx = min(idx, NA*NA-1)
    return idx // NA, idx % NA

def learn_Qhat(slacks, seed, rounds=3, epr=4000, T_H=20, eps=0.15):
    rng = np.random.default_rng([seed, 101])
    noise = np.random.default_rng([seed, 1]).random((1500, T_H))
    mu = [np.full((NA,NA), 1.0/(NA*NA)) for _ in range(NS)]
    Q = None
    for rd in range(rounds):
        Q = [np.zeros((NS,NA,NA)), np.zeros((NS,NA,NA))]; N = np.zeros((NS,NA,NA))
        for ep in range(epr):
            s = 0
            for t in range(T_H):
                if rng.random() < eps:
                    a1, a2 = int(rng.integers(NA)), int(rng.integers(NA))
                else:
                    a1, a2 = sample_joint(mu[s], rng.random())
                u = noise[ep % 1500, t]
                s2 = int(np.searchsorted(np.cumsum(PT[s,a1,a2]), u, side="right"))
                s2 = min(s2, NS-1)
                N[s,a1,a2] += 1; lr = max(0.005, 1.0/(1.0 + N[s,a1,a2]/50.0))
                v1 = float(np.sum(mu[s2]*Q[0][s2])); v2 = float(np.sum(mu[s2]*Q[1][s2]))
                Q[0][s,a1,a2] += lr*((R[0,s,a1,a2] + G*v1) - Q[0][s,a1,a2])
                Q[1][s,a1,a2] += lr*((R[1,s,a1,a2] + G*v2) - Q[1][s,a1,a2])
                s = s2
        mu = [solve_ce_state(Q[0][s], Q[1][s], slacks[s]) for s in range(NS)]
    return Q

def auto_margin(Q, p_cap, per_state, max_iter=60, eps_step=1e-3):
    """p_cap: scalar contractual maximum penalty (same in all states).
       per_state=False -> single scalar m; True -> m(s) vector."""
    m = np.zeros(NS) if per_state else 0.0
    for it in range(max_iter):
        slacks = (p_cap - m) if per_state else np.full(NS, p_cap - m)
        mu = [solve_ce_state(Q[0][s], Q[1][s], slacks[s]) for s in range(NS)]
        req = per_state_requirement(mu)
        d = req - p_cap
        if d.max() <= 0:
            return m, mu, it+1, req
        if per_state:
            m = m + np.maximum(d, 0.0) + eps_step*(d > 0)
            m = np.minimum(m, p_cap)
        else:
            m = m + max(d.max(), 0.0) + eps_step
            if m >= p_cap: return m, mu, it+1, req
    return m, mu, max_iter, req

if __name__ == "__main__":
    t0 = time.time()
    print("=== v3 energy-flavoured env: state-varying conflict intensity ===")
    print(f"g_s (private gain from SELL against a holder) = {GS}")
    full_hold = [np.array([[0.,0.],[0.,1.]]) for _ in range(NS)]
    req_opt = per_state_requirement(full_hold)
    print(f"exact per-state enforcement needed for the welfare optimum (all HOLD): "
          f"{np.round(req_opt,4)}")
    print(f"  -> requirements DIFFER across states (unlike v2 where both were 2.0000)")
    print(f"welfare of all-HOLD: {disc_welfare(full_hold):.2f}")
    print(f"welfare of pure-Nash all-SELL: {disc_welfare([np.array([[1.,0.],[0.,0.]]) for _ in range(NS)]):.2f}")

    P_CAP = 1.60   # contractual cap: sufficient for s=0,1 but NOT for s=2
    print(f"\nenforcement cap p_max = {P_CAP}: sufficient in states "
          f"{[s for s in range(NS) if req_opt[s] <= P_CAP]}, insufficient in "
          f"{[s for s in range(NS) if req_opt[s] > P_CAP]}")
    print(f"exact best with uniform slack p_max:      W={disc_welfare(exact_selector(np.full(NS,P_CAP))):.3f}")
    print(f"exact best with per-state ideal slack:    W="
          f"{disc_welfare(exact_selector(np.minimum(np.full(NS,P_CAP), req_opt))):.3f}")

    print(f"\n--- learned Q_hat + auto-margin, 8 seeds, cap p_max={P_CAP} ---")
    print(f"{'seed':>4} | {'scalar m':>8} {'W_scalar':>8} {'it':>3} | "
          f"{'m(s) vector':>22} {'W_state':>8} {'it':>3} | {'gain':>6} {'safe':>10}")
    rows = []
    for seed in range(1, 9):
        Q = learn_Qhat(np.full(NS, P_CAP), seed)
        m_s, mu_s, it_s, req_s = auto_margin(Q, P_CAP, per_state=False)
        m_v, mu_v, it_v, req_v = auto_margin(Q, P_CAP, per_state=True)
        W_s = disc_welfare(mu_s); W_v = disc_welfare(mu_v)
        safe_s = (req_s - P_CAP).max() <= 0; safe_v = (req_v - P_CAP).max() <= 0
        rows.append((m_s, W_s, m_v.copy(), W_v, it_s, it_v, safe_s, safe_v))
        print(f"{seed:>4} | {m_s:>8.4f} {W_s:>8.3f} {it_s:>3} | "
              f"{str(np.round(m_v,3)):>22} {W_v:>8.3f} {it_v:>3} | "
              f"{W_v-W_s:>+6.3f} {str(safe_s)+'/'+str(safe_v):>10}")
    Ws = np.array([r[1] for r in rows]); Wv = np.array([r[3] for r in rows])
    ms = np.array([r[0] for r in rows]); mv = np.array([r[2] for r in rows])
    print(f"\nmean scalar m={ms.mean():.4f}  W={Ws.mean():.3f}+/-{Ws.std():.3f}"
          f"   |  mean m(s)={np.round(mv.mean(axis=0),3)}  W={Wv.mean():.3f}+/-{Wv.std():.3f}")
    print(f"state-dependent margin welfare gain: {(Wv-Ws).mean():+.3f} "
          f"(positive in {int((Wv>Ws).sum())}/8 seeds)")
    print(f"safety: scalar {sum(1 for r in rows if r[6])}/8, state-dep {sum(1 for r in rows if r[7])}/8"
          f"   ({time.time()-t0:.0f}s)")
