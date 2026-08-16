"""Algorithm: auto-margin robust IC-aware mediator selection (RIML, oracle-evaluation form).

Oracle separation (this is the key structural point):
  - policy IMPROVEMENT uses the learned Q_hat  (approximate, expensive)
  - policy EVALUATION of the current mu is exact (cheap: 2x2 linear solve)
    -> exact p*_needed(mu) and delta = p*_needed - p are computable per iterate
Therefore the margin loop needs NO retraining: fix Q_hat, then iterate
    mu   <- argmax_utilitarian { LP(Q_hat) s.t. cond. dev. gain <= p - m }
    delta <- p*_needed(mu) - p        (exact)
    m    <- m + max(delta, 0) + eps_step   if delta > 0
until delta <= 0. Monotone in m, bounded by p, so it terminates.

Compared against:
  (i)  m = 0            (welfare-max selector; the overshoot baseline)
  (ii) m = 0.20 fixed   (conservative margin that was safe for all seeds)
  (iii) exact frontier  W_exact(p - m_final): the predicted price of the margin found
"""
import sys, numpy as np, time
import toy_ce_transfer as m_env
import three_tier as tt
from compliance_toy import solve_ce_p
from min_enforcement import min_enforcement, disc_welfare

m_env.ENV = "v2"
G = 0.95; T_H = tt.T_H
tb = tt.tb
R1, R2, _, _, W, P1 = tb
EPS_STEP = 1e-3   # small positive step so the loop crosses the boundary, not lands on it

def learn_Qhat(p_lp_init, seed, rounds=3, epr=4000, eps=0.15):
    """CE policy iteration; returns the final Q_hat (and the mu it induced)."""
    tn = np.random.default_rng([seed,1]).random((1500, T_H))
    rng = np.random.default_rng([seed, 81, int(p_lp_init*1000)])
    mu = [np.full((2,2),0.25)]*2
    Q = None
    for rd in range(rounds):
        Q = [np.zeros((2,2,2)), np.zeros((2,2,2))]; N = np.zeros((2,2,2))
        for ep in range(epr):
            s = 0
            for t in range(T_H):
                if rng.random() < eps:
                    a1, a2 = int(rng.integers(2)), int(rng.integers(2))
                else:
                    a1, a2 = m_env.sample_joint(mu[s], rng.random())
                s2 = 1 if tn[ep % 1500, t] < P1[s,a1,a2] else 0
                N[s,a1,a2] += 1; lr = max(0.005, 1.0/(1.0 + N[s,a1,a2]/50.0))
                v1 = float(np.sum(mu[s2]*Q[0][s2])); v2 = float(np.sum(mu[s2]*Q[1][s2]))
                Q[0][s,a1,a2] += lr*((R1[s,a1,a2] + G*v1) - Q[0][s,a1,a2])
                Q[1][s,a1,a2] += lr*((R2[s,a1,a2] + G*v2) - Q[1][s,a1,a2])
                s = s2
        mu = [solve_ce_p(Q[0][s], Q[1][s], p_lp_init) for s in range(2)]
    return Q

def auto_margin(Q, p, max_iter=40):
    """Inner loop: no retraining, only LP re-solve + exact evaluation."""
    m = 0.0; hist = []
    for it in range(max_iter):
        mu = [solve_ce_p(Q[0][s], Q[1][s], p - m) for s in range(2)]
        pn, _ = min_enforcement(tb, mu)
        d = pn - p
        hist.append((m, d))
        if d <= 0:
            return m, mu, it+1, hist
        m = m + d + EPS_STEP
        if m >= p:   # cannot enforce anything meaningful
            return m, mu, it+1, hist
    return m, mu, max_iter, hist

if __name__ == "__main__":
    ps = [float(x) for x in sys.argv[1:]] or [1.0, 1.5, 1.8]
    t0 = time.time()
    print("=== auto-margin RIML (Q_hat fixed; LP re-solve + exact delta only) ===")
    for p in ps:
        W_ex_p = disc_welfare(tb, tt.exact_selector(p))
        print(f"\n--- enforcement p={p}  (exact frontier at p: W={W_ex_p:.2f}) ---")
        print(f"{'seed':>4} {'iters':>5} {'m_auto':>7} {'delta_f':>8} {'W_auto':>8} "
              f"{'W_ex(p-m)':>9} {'W(m=0)':>7} {'W(m=.20)':>9} {'safe':>5}")
        rows = []
        for seed in tt.SEEDS:
            Q = learn_Qhat(p, seed)
            m_a, mu_a, its, hist = auto_margin(Q, p)
            pn, _ = min_enforcement(tb, mu_a); d_f = pn - p
            W_a = disc_welfare(tb, mu_a)
            mu0 = [solve_ce_p(Q[0][s], Q[1][s], p) for s in range(2)]
            W_0 = disc_welfare(tb, mu0)
            mu_c = [solve_ce_p(Q[0][s], Q[1][s], p-0.20) for s in range(2)]
            W_c = disc_welfare(tb, mu_c)
            W_pred = disc_welfare(tb, tt.exact_selector(max(0.0, p-m_a)))
            rows.append((m_a, W_a, W_pred, W_0, W_c, d_f, its))
            print(f"{seed:>4} {its:>5} {m_a:>7.4f} {d_f:>+8.4f} {W_a:>8.2f} "
                  f"{W_pred:>9.2f} {W_0:>7.2f} {W_c:>9.2f} {str(d_f<=0):>5}")
        A = np.array([(r[0], r[1], r[2], r[3], r[4]) for r in rows])
        its = np.array([r[6] for r in rows])
        safe = sum(1 for r in rows if r[5] <= 0)
        print(f"mean: m_auto={A[:,0].mean():.4f} (fixed conservative 0.20)  "
              f"W_auto={A[:,1].mean():.2f}  W(m=0)={A[:,3].mean():.2f}  W(m=.20)={A[:,4].mean():.2f}")
        print(f"      welfare recovered vs fixed m=0.20: {A[:,1].mean()-A[:,4].mean():+.2f}  "
              f"| residual vs exact frontier: {(A[:,1]-A[:,2]).mean():+.3f}  "
              f"| safe {safe}/8 | iters mean {its.mean():.1f} max {its.max()}  ({time.time()-t0:.0f}s)")
