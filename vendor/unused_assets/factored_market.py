"""Factored multi-microgrid market: Go/No-Go test for the information setting
    "joint mediator optimisation intractable, fixed-mediator unilateral
     exploitability exactly verifiable".

Environment (N grids)
  common state   z in {0,1}      price regime (low / high), exogenous 2-state chain
  local state    x_i in {0,1}    battery SoC (empty / charged), own dynamics
  local shock    y_i in {0,1}    PV/load realisation, i.i.d. across grids and time
  action         a_i in {HOLD, SELL}
  aggregate      C = #{i : a_i = SELL}          <-- the ONLY coupling
  private reward  SELL, x=1 : pi_z - kappa*C - degr        ; x -> 0
                  SELL, x=0 : pi_z - kappa*C - c_buy       ; x -> 0 stays
                  HOLD      : v (+ charge if y=1)          ; x -> 1 if y=1
  network cost    gamma*C^2 charged as a flat share gamma*C^2/N to each grid
                  -> each grid internalises 1/N of the externality, so conflict
                     intensity GROWS with N (congestion externality)
  welfare         sum_i private_i - gamma*C^2   (transfers/penalties excluded)

Mediator class (same class for the exact selector and for any learned mediator):
  shared signal  w ~ nu(.|z),  then per-grid conditional rule f_i(a_i | z, w, y_i).
  Justification: the operator observes the market regime and metered PV/load but
  NOT private SoC. The shared signal w is the correlation device.

Why verification is polynomial:
  given (z,w) the other grids act independently, so the distribution of C_{-i} is
  an (N-1)-fold convolution of Bernoulli terms -- O(N^2) by DP, O(N) per grid.
  The deviator's exact BR is a DP over (x_i, z) with a within-period expansion over
  (y_i, rec_i) and the posterior over w. Size independent of N.

Why selection is exponential:
  the exact utilitarian CE selector on this Markov game must choose a joint
  distribution over A^N at every state (z, x_1..x_N, y_1..y_N):
      contexts  = 2 * 2^N * 2^N = 2*4^N
      LP vars   = 2^N per context,  IC constraints = 2N per context
      Q storage = N * 2*4^N * 2^N = 2N*8^N floats
"""
import numpy as np, time, sys
from scipy.optimize import linprog

GAMMA_D = 0.95            # discount
PI = (1.0, 2.6)           # price by regime z
KAPPA = 0.15              # private price impact per unit of aggregate selling
GAMMA_N = 0.5             # network congestion coefficient
DEGR = 0.10               # battery degradation on discharge
C_BUY = 1.4               # cost of selling without stored energy
V_HOLD = 0.35             # self-consumption value of holding
PZ = np.array([[0.8, 0.2],[0.35, 0.65]])   # z chain
PY = 0.5                  # P(y_i = 1)
HOLD, SELL = 0, 1

def private_reward(a, x, z, C, N):
    share = GAMMA_N*C*C/N
    if a == SELL:
        base = PI[z] - KAPPA*C - (DEGR if x == 1 else C_BUY)
    else:
        base = V_HOLD
    return base - share

def next_x(a, x, y):
    if a == SELL: return 0
    return 1 if (y == 1 or x == 1) else 0

# ---------------- exact verification (polynomial in N) ----------------
def conv_bernoulli(ps):
    """Distribution of the sum of independent Bernoulli(p) variables. O(len^2)."""
    d = np.zeros(1); d[0] = 1.0
    for p in ps:
        d = np.convolve(d, [1-p, p])
    return d

def make_mediator(N, W=2, seed=0):
    """Random-but-fixed factored mediator: nu(w|z) and f_i(SELL | z,w,y_i)."""
    rng = np.random.default_rng([seed, 7])
    nu = rng.dirichlet(np.ones(W)*2.0, size=2)              # (z, w)
    q = rng.random((N, 2, W, 2))*0.9 + 0.05                 # P(SELL | i,z,w,y)
    return nu, q

def exact_verify(nu, q, N, agent=0, iters=3000, tol=1e-13):
    """Exact discounted BR value and complying value for `agent`. Poly in N."""
    W = nu.shape[1]
    # pre-compute, for each (z,w): distribution of C_{-agent}
    cdist = {}
    for z in range(2):
        for w in range(W):
            ps = [PY*q[j, z, w, 1] + (1-PY)*q[j, z, w, 0] for j in range(N) if j != agent]
            cdist[(z, w)] = conv_bernoulli(ps)
    Vb = np.zeros((2, 2)); Vf = np.zeros((2, 2))   # (x, z)
    for _ in range(iters):
        nb = np.zeros((2, 2)); nf = np.zeros((2, 2))
        for x in range(2):
            for z in range(2):
                tot_b = 0.0; tot_f = 0.0
                for y in (0, 1):
                    py = PY if y == 1 else 1-PY
                    # joint prob of (w, rec) then posterior over w given rec
                    jw = np.zeros((W, 2))
                    for w in range(W):
                        pw = nu[z, w]
                        jw[w, SELL] = pw*q[agent, z, w, y]
                        jw[w, HOLD] = pw*(1 - q[agent, z, w, y])
                    for rec in (HOLD, SELL):
                        prec = jw[:, rec].sum()
                        if prec < 1e-15: continue
                        post = jw[:, rec]/prec
                        # value of each own action, expectation over w and C_{-i}
                        vals = []
                        for a in (HOLD, SELL):
                            v = 0.0
                            for w in range(W):
                                if post[w] < 1e-15: continue
                                d = cdist[(z, w)]
                                for c_other, pc in enumerate(d):
                                    if pc < 1e-15: continue
                                    C = c_other + (1 if a == SELL else 0)
                                    r = private_reward(a, x, z, C, N)
                                    x2 = next_x(a, x, y)
                                    cont = sum(PZ[z, z2]*Vb[x2, z2] for z2 in range(2))
                                    v += post[w]*pc*(r + GAMMA_D*cont)
                            vals.append(v)
                        tot_b += py*prec*max(vals)
                        # complying value (uses Vf continuation)
                        vf = 0.0
                        for w in range(W):
                            if post[w] < 1e-15: continue
                            d = cdist[(z, w)]
                            for c_other, pc in enumerate(d):
                                if pc < 1e-15: continue
                                C = c_other + (1 if rec == SELL else 0)
                                r = private_reward(rec, x, z, C, N)
                                x2 = next_x(rec, x, y)
                                cont = sum(PZ[z, z2]*Vf[x2, z2] for z2 in range(2))
                                vf += post[w]*pc*(r + GAMMA_D*cont)
                        tot_f += py*prec*vf
                nb[x, z] = tot_b; nf[x, z] = tot_f
        if max(np.abs(nb-Vb).max(), np.abs(nf-Vf).max()) < tol:
            Vb, Vf = nb, nf; break
        Vb, Vf = nb, nf
    x0, z0 = 1, 0
    return float(Vb[x0, z0]), float(Vf[x0, z0]), float(Vb[x0, z0] - Vf[x0, z0])

# ---------------- exact selector cost (exponential in N) ----------------
def selector_one_context(N, timeit=True):
    """Build and solve ONE utilitarian CE LP over joint actions A^N (|A|=2)."""
    nA = 2**N
    rng = np.random.default_rng(0)
    Q = rng.random((N, nA))*5.0                       # stand-in payoffs
    c = -Q.sum(axis=0)
    rows = []
    for i in range(N):
        bit = 1 << i
        for a_i in (0, 1):
            row = np.zeros(nA)
            for a in range(nA):
                if ((a >> i) & 1) != a_i: continue
                a_alt = a ^ bit
                row[a] = Q[i, a] - Q[i, a_alt]
            rows.append(-row)
    A_ub = np.array(rows)
    t0 = time.perf_counter()
    res = linprog(c, A_ub=A_ub, b_ub=np.zeros(len(rows)),
                  A_eq=np.ones((1, nA)), b_eq=[1.0], bounds=[(0,1)]*nA, method="highs")
    dt = time.perf_counter() - t0
    mem = A_ub.nbytes
    return dt, mem, nA, len(rows), res.success

def selector_total_cost(N, sweeps=50):
    dt, mem_lp, nA, ncon, ok = selector_one_context(N)
    contexts = 2 * (2**N) * (2**N)          # z * x-vector * y-vector
    q_floats = N * contexts * nA
    return dict(per_lp_s=dt, lp_vars=nA, lp_cons=ncon, contexts=contexts,
                sweep_s=dt*contexts, total_s=dt*contexts*sweeps,
                q_bytes=q_floats*8, lp_matrix_bytes=mem_lp, ok=ok)

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "both"
    if which in ("verify", "both"):
        print("=== exact fixed-mediator verification (should be polynomial in N) ===")
        print(f"{'N':>5} {'time_s':>9} {'E_exact':>10} {'J_comply':>10}")
        for N in [2, 4, 8, 16, 32, 64, 128, 256]:
            nu, q = make_mediator(N, seed=1)
            t0 = time.perf_counter()
            vb, vf, e = exact_verify(nu, q, N, agent=0)
            dt = time.perf_counter() - t0
            print(f"{N:>5} {dt:>9.3f} {e:>10.5f} {vf:>10.3f}")
    if which in ("select", "both"):
        print("\n=== exact joint-action CE selector cost (measured per-LP, exact context count) ===")
        print(f"{'N':>4} {'LP vars':>9} {'cons':>6} {'per-LP s':>9} {'contexts':>12} "
              f"{'1 sweep':>12} {'50 sweeps':>13} {'Q memory':>12}")
        for N in [2, 3, 4, 5, 6, 7, 8]:
            r = selector_total_cost(N)
            def fmt_t(s):
                if s < 60: return f"{s:.2f}s"
                if s < 3600: return f"{s/60:.1f}min"
                if s < 86400: return f"{s/3600:.1f}h"
                return f"{s/86400:.0f}d"
            def fmt_b(b):
                for u in ("B","KB","MB","GB","TB","PB"):
                    if b < 1024: return f"{b:.1f}{u}"
                    b /= 1024
                return f"{b:.1f}EB"
            print(f"{N:>4} {r['lp_vars']:>9} {r['lp_cons']:>6} {r['per_lp_s']:>9.4f} "
                  f"{r['contexts']:>12} {fmt_t(r['sweep_s']):>12} {fmt_t(r['total_s']):>13} "
                  f"{fmt_b(r['q_bytes']):>12}")
