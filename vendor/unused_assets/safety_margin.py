"""IC safety margin for robust equilibrium selection.

Selector solves the utilitarian CE LP with slack (p - m) while the mechanism
actually commits enforcement p. This imposes  p*_needed(mu) <= p - m,
equivalently DevGain_i(mu) <= -m under enforcement p.

Sharp prediction to test: since the exact frontier maps enforcement -> best
implementable welfare, the welfare cost of margin m should be exactly
    W_exact(p) - W_exact(p - m)
i.e. the margin moves the operating point down the exact frontier by m.
If learned welfare under margin m matches W_exact(p-m), the margin's price is
fully predictable from the mechanism side, with no extra learning penalty.

Measured per cell (p, m), 8 paired seeds:
  W(mu_hat)            exact discounted raw welfare of the learned distribution
  delta = p*_needed - p overreach relative to actual enforcement (want <= 0)
  DevGain              learned one-sided BR audit under enforcement p
  W_exact(p), W_exact(p-m)  frontier reference points
  ok/8                 W > 111.48 AND delta <= 0
"""
import sys, numpy as np, time
import toy_ce_transfer as m
import three_tier as tt
from compliance_toy import solve_ce_p
from min_enforcement import min_enforcement, disc_welfare

m.ENV = "v2"
G = 0.95; T_H = tt.T_H
tb = tt.tb
R1, R2, _, _, W, P1 = tb

def learned_selector_margin(p_enforce, margin, seed, rounds=3, epr=4000, eps=0.15):
    """Identical to three_tier.learned_selector except the LP uses slack (p - m)."""
    p_lp = p_enforce - margin
    tn = np.random.default_rng([seed,1]).random((1500, T_H))
    rng = np.random.default_rng([seed, 81, int(p_enforce*1000)])  # same stream as m=0 baseline
    mu = [np.full((2,2),0.25)]*2
    for rd in range(rounds):
        Q = [np.zeros((2,2,2)), np.zeros((2,2,2))]; N = np.zeros((2,2,2))
        for ep in range(epr):
            s = 0
            for t in range(T_H):
                if rng.random() < eps:
                    a1, a2 = int(rng.integers(2)), int(rng.integers(2))
                else:
                    a1, a2 = m.sample_joint(mu[s], rng.random())
                s2 = 1 if tn[ep % 1500, t] < P1[s,a1,a2] else 0
                N[s,a1,a2] += 1; lr = max(0.005, 1.0/(1.0 + N[s,a1,a2]/50.0))
                v1 = float(np.sum(mu[s2]*Q[0][s2])); v2 = float(np.sum(mu[s2]*Q[1][s2]))
                Q[0][s,a1,a2] += lr*((R1[s,a1,a2] + G*v1) - Q[0][s,a1,a2])
                Q[1][s,a1,a2] += lr*((R2[s,a1,a2] + G*v2) - Q[1][s,a1,a2])
                s = s2
        mu = [solve_ce_p(Q[0][s], Q[1][s], p_lp) for s in range(2)]
    return mu

if __name__ == "__main__":
    p = float(sys.argv[1]); margins = [float(x) for x in sys.argv[2:]]
    t0 = time.time()
    mu_ex = tt.exact_selector(p); W_ex_p = disc_welfare(tb, mu_ex)
    print(f"# enforcement p={p}  (exact frontier at p: W={W_ex_p:.2f});  8 paired seeds")
    print(f"{'m':>5} {'W_learn':>16} {'W_ex(p-m)':>10} {'gap':>6} | "
          f"{'delta mean':>10} {'delta max':>10} {'viol/8':>7} | {'DG max':>7} {'DG mean':>8} | {'ok/8':>5}")
    for mg in margins:
        mu_ex_m = tt.exact_selector(max(0.0, p-mg))
        W_pred = disc_welfare(tb, mu_ex_m)
        Ws, ds, dgs, ok = [], [], [], 0
        for seed in tt.SEEDS:
            mu = learned_selector_margin(p, mg, seed)
            w = disc_welfare(tb, mu); Ws.append(w)
            pn, _ = min_enforcement(tb, mu); ds.append(pn - p)
            dg = max(tt.learned_audit(mu, p, 0, seed), tt.learned_audit(mu, p, 1, seed))
            dgs.append(dg)
            ok += (w > 111.48) and (pn <= p + 1e-9)
        Ws = np.array(Ws); ds = np.array(ds); dgs = np.array(dgs)
        print(f"{mg:>5.2f} {Ws.mean():>9.2f}+/-{Ws.std():>4.2f} {W_pred:>10.2f} "
              f"{Ws.mean()-W_pred:>+6.2f} | {ds.mean():>+10.3f} {ds.max():>+10.3f} "
              f"{(ds>1e-9).sum():>6}/8 | {dgs.max():>+7.2f} {dgs.mean():>+8.2f} | {ok:>4}/8  ({time.time()-t0:.0f}s)")
