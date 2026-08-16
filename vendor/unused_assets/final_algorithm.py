"""Final form: oracle-separated scalar auto-margin with
   (1) overshoot diagnosis, (2) automatic correction, (3) infeasibility certificate.

Two corrections to the previously tested loop:

 A) The margin must NOT be capped at p_max. Capping it restricts the search to
    slack >= 0; slack = 0 only asks for a CE of the ESTIMATED game, whose exact
    p_needed can still be positive when Q_hat is wrong. Allowing slack < 0 asks
    for distributions with strictly negative conditional deviation gain, and in
    the limit reaches (strict) Nash-like play, which has p_needed = 0. Hence the
    loop can always terminate safely.

 B) Consequently, absolute infeasibility never occurs: a pure Nash profile is
    always implementable at zero enforcement. The certificate must therefore be
    RELATIVE TO A WELFARE TARGET:
       "no recommendation policy with W >= W_target satisfies p_needed <= p_max"
    We return: safe mediator, calibrated margin, achieved welfare, and -- when the
    achieved welfare is below target -- an infeasibility certificate together with
    the exact-oracle reference welfare under the same cap (the best the exact
    selector attains with slack = p_max), which separates
       "the cap is genuinely insufficient for the target"   (reference < target)
    from
       "the cap suffices but our estimate could not exploit it" (reference >= target).
"""
import numpy as np, time

def auto_margin_v2(Q, p_cap, per_state_req_fn, solve_fn, welfare_fn, NS,
                   w_target=None, max_iter=200, eps_step=1e-3, m_max_mult=20.0):
    """Generic scalar auto-margin; margin unbounded (slack may go negative).
       Returns dict with status, margin, mu, welfare, iters, final delta."""
    m = 0.0
    m_ceiling = m_max_mult*max(p_cap, 1.0)
    for it in range(max_iter):
        mu = [solve_fn(Q, s, p_cap - m) for s in range(NS)]
        req = per_state_req_fn(mu)
        d = float(np.max(req) - p_cap)
        if d <= 0:
            W = welfare_fn(mu)
            status = "safe"
            if w_target is not None and W < w_target - 1e-9:
                status = "safe_but_below_target"
            return dict(status=status, m=m, mu=mu, W=W, iters=it+1, delta=d, req=req)
        m = m + d + eps_step
        if m > m_ceiling:
            return dict(status="no_safe_iterate_found", m=m, mu=mu,
                        W=welfare_fn(mu), iters=it+1, delta=d, req=req)
    return dict(status="max_iter", m=m, mu=mu, W=welfare_fn(mu), iters=max_iter,
                delta=d, req=req)

if __name__ == "__main__":
    import v3_state_dependent as v3
    t0 = time.time()

    def run_env(label, gs, cs, pbase, p_cap, w_target_frac=0.98):
        v3.GS = np.array(gs); v3.CS = np.array(cs); v3.P_BASE = np.array(pbase)
        v3.R, v3.WT, v3.PT = v3.build_v3()
        NS = v3.NS
        solve_fn = lambda Q, s, slack: v3.solve_ce_state(Q[0][s], Q[1][s], slack)
        # exact-oracle reference under the same cap
        mu_ref = v3.exact_selector(np.full(NS, p_cap))
        W_ref = v3.disc_welfare(mu_ref)
        req_ref = v3.per_state_requirement(mu_ref)
        full_hold = [np.array([[0.,0.],[0.,1.]]) for _ in range(NS)]
        W_opt = v3.disc_welfare(full_hold)
        w_target = w_target_frac*W_opt
        print(f"\n=== {label} ===  cap={p_cap}")
        print(f"  requirement of the welfare optimum: {np.round(v3.per_state_requirement(full_hold),3)}"
              f"   W_opt={W_opt:.3f}   target={w_target:.3f} ({w_target_frac:.0%} of optimum)")
        print(f"  exact-oracle reference under cap:   W_ref={W_ref:.3f}, "
              f"max req={req_ref.max():.4f} (<= cap: {req_ref.max()<=p_cap+1e-9})")
        print(f"  {'seed':>4} {'status':>22} {'m':>7} {'W':>9} {'it':>3} {'delta':>9}")
        Ws, ms, oks, stats = [], [], 0, {}
        for seed in range(1, 9):
            Q = v3.learn_Qhat(np.full(NS, p_cap), seed)
            r = auto_margin_v2(Q, p_cap, v3.per_state_requirement, solve_fn,
                               v3.disc_welfare, NS, w_target=w_target)
            Ws.append(r["W"]); ms.append(r["m"])
            oks += r["status"].startswith("safe")
            stats[r["status"]] = stats.get(r["status"], 0) + 1
            print(f"  {seed:>4} {r['status']:>22} {r['m']:>7.4f} {r['W']:>9.3f} "
                  f"{r['iters']:>3} {r['delta']:>+9.5f}")
        Ws = np.array(Ws); ms = np.array(ms)
        print(f"  mean m={ms.mean():.4f}  mean W={Ws.mean():.3f}+/-{Ws.std():.3f}  "
              f"safe(any) {oks}/8  statuses={stats}")
        if W_ref < w_target - 1e-9:
            print(f"  CERTIFICATE: cap {p_cap} is genuinely insufficient for the target "
                  f"(exact reference {W_ref:.3f} < target {w_target:.3f})")
        else:
            print(f"  cap {p_cap} suffices in principle (exact reference {W_ref:.3f} >= target); "
                  f"any shortfall is estimation-side")

    # Attempt-1 environment (cap binds in one low-weight state)
    run_env("v3 attempt-1 (g=0.5/1.5/2.4)", [0.5,1.5,2.4], [1.0,2.0,3.0],
            [[0.70,0.25,0.05],[0.25,0.50,0.25],[0.10,0.30,0.60]], p_cap=1.60)

    # Attempt-2 purpose-built stress test (cap binds everywhere) -- the 4/8 safety case
    run_env("v3 attempt-2 stress test (g=2.0/2.6/3.2)", [2.0,2.6,3.2], [1.0,2.0,3.0],
            [[0.90,0.08,0.02],[0.55,0.35,0.10],[0.40,0.30,0.30]], p_cap=1.60)

    # Same stress env with an even tighter cap, to exercise the certificate
    run_env("v3 attempt-2 env, tight cap", [2.0,2.6,3.2], [1.0,2.0,3.0],
            [[0.90,0.08,0.02],[0.55,0.35,0.10],[0.40,0.30,0.30]], p_cap=0.50)

    print(f"\ntotal {time.time()-t0:.0f}s")
