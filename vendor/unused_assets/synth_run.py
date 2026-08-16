"""Oracle-in-the-loop synthesis and baselines.

Synthesis: maximise exact welfare subject to exact per-grid exploitability <= eps.
  augmented Lagrangian, SPSA gradient (2 oracle evaluations per step regardless of
  the parameter count), multiplier ascent on the violated constraints.

Baselines (all evaluated with the SAME exact oracle):
  B1 independent local rule      : W_signal = 1 (no correlation device), same optimiser
  B2 hand-crafted congestion rule: SELL iff x_i = 1 and z = 1 (sell when price high)
  B3 best safe deterministic rule: enumerate all deterministic rules on (z,y) with
                                   W=1 (16 per grid, homogeneous), keep the exact-safe
                                   one with highest welfare
  B4 always HOLD                 : trivially safe reference
"""
import numpy as np, time, sys
import synthesis as S

EPS = 1e-3

def penalty_obj(nu, q, N, lam, rho):
    W, Es = S.evaluate(nu, q, N)
    viol = np.maximum(Es - EPS, 0.0)
    L = -W + float(lam @ viol) + 0.5*rho*float(viol @ viol)
    return L, W, Es

def synthesise(N, Wn, steps=40, seed=0, a0=0.35, c0=0.12, rho=8.0, verbose=True):
    rng = np.random.default_rng([seed, 11])
    theta = rng.normal(0, 0.5, S.n_params(N, Wn))
    lam = np.zeros(N)
    calls = 0
    best = None
    for t in range(steps):
        ck = c0/((t+1)**0.101)
        ak = a0/((t+10)**0.602)
        d = rng.choice([-1.0, 1.0], size=theta.size)
        nu_p, q_p = S.unpack(theta + ck*d, N, Wn)
        nu_m, q_m = S.unpack(theta - ck*d, N, Wn)
        Lp, _, _ = penalty_obj(nu_p, q_p, N, lam, rho)
        Lm, _, _ = penalty_obj(nu_m, q_m, N, lam, rho)
        calls += 2
        g = (Lp - Lm)/(2*ck)*d
        theta = theta - ak*g
        nu, q = S.unpack(theta, N, Wn)
        L, W, Es = penalty_obj(nu, q, N, lam, rho); calls += 1
        lam = np.maximum(lam + rho*np.maximum(Es - EPS, 0.0), 0.0)
        lam = np.minimum(lam, 1e4)
        safe = Es.max() <= EPS
        if safe and (best is None or W > best[0]):
            best = (W, nu.copy(), q.copy(), Es.max(), t)
        if verbose and (t % 10 == 0 or t == steps-1):
            print(f"    step {t:3d}  W={W:8.3f}  maxE={Es.max():8.4f}  "
                  f"lam_max={lam.max():8.2f}  {'SAFE' if safe else ''}")
    return best, calls, (nu, q)

def b2_handcrafted(N, Wn=1):
    """SELL iff x=1 and z=1. Rule cannot see x, so approximate: SELL iff z=1."""
    nu = np.ones((2, Wn))/Wn
    q = np.zeros((N, 2, Wn, 2))
    q[:, 1, :, :] = 1.0
    return nu, q

def b3_best_safe_det(N):
    """Enumerate deterministic homogeneous rules on (z,y), W=1; keep best exact-safe."""
    nu = np.ones((2, 1))
    best = None
    for bits in range(16):
        q = np.zeros((N, 2, 1, 2))
        for z in range(2):
            for y in range(2):
                q[:, z, 0, y] = float((bits >> (2*z + y)) & 1)
        W, Es = S.evaluate(nu, q, N)
        if Es.max() <= EPS and (best is None or W > best[0]):
            best = (W, bits, Es.max())
    return best

def b4_hold(N):
    nu = np.ones((2, 1)); q = np.zeros((N, 2, 1, 2))
    return S.evaluate(nu, q, N)

if __name__ == "__main__":
    Ns = [int(x) for x in sys.argv[1:]] or [8]
    for N in Ns:
        t0 = time.perf_counter()
        print(f"\n################  N = {N}  ################")
        Wh, Eh = S.evaluate(*b2_handcrafted(N), N)
        print(f"B2 hand-crafted (SELL iff z=1):     W={Wh:8.3f}  maxE={Eh.max():8.4f}  "
              f"{'safe' if Eh.max()<=EPS else 'UNSAFE'}")
        Wo, Eo = b4_hold(N)
        print(f"B4 always HOLD:                     W={Wo:8.3f}  maxE={Eo.max():8.4f}  "
              f"{'safe' if Eo.max()<=EPS else 'UNSAFE'}")
        b3 = b3_best_safe_det(N)
        if b3: print(f"B3 best safe deterministic rule:    W={b3[0]:8.3f}  maxE={b3[2]:8.4f}  (rule bits={b3[1]})")
        else:  print("B3 best safe deterministic rule:    none safe")
        print("B1 independent (W_signal=1), oracle-in-the-loop:")
        b1, c1, _ = synthesise(N, 1, steps=30, seed=1)
        print(f"   -> {'W=%.3f maxE=%.5f (calls %d)'%(b1[0],b1[3],c1) if b1 else 'no safe iterate found'}")
        print("A  correlated (W_signal=2), oracle-in-the-loop:")
        ba, ca, _ = synthesise(N, 2, steps=30, seed=1)
        print(f"   -> {'W=%.3f maxE=%.5f (calls %d)'%(ba[0],ba[3],ca) if ba else 'no safe iterate found'}")
        print(f"[N={N} total {time.perf_counter()-t0:.0f}s]")
