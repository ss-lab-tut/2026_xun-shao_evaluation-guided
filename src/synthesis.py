"""Scalable synthesis of incentive-compatible mediators with exact unilateral
verification, under aggregate coupling.

Environment: as in factored_market.py (N grids, common price regime z, private SoC
x_i, i.i.d. PV/load shock y_i, actions {HOLD,SELL}, aggregate C = #sellers).
  base_i   = pi_z - 2*kappa*(C/N) - degr        (SELL, x=1)
             pi_z - 2*kappa*(C/N) - c_buy       (SELL, x=0)
             v                                  (HOLD)
  network cost  gamma*C^2/N, charged as gamma*C^2/N^2 to each grid
  Since sum_i charge_i = gamma*C^2/N exactly (budget balanced),
      social welfare  W = sum_i base_i - gamma*C^2/N = sum_i private_i.
  (The previous implementation subtracted the network cost a second time; fixed.)

Mediator class: nu(w|z) shared signal, then q_i = P(SELL | i, z, w, y_i).

STRUCTURE EXPLOITED (this is what makes the oracle cheap):
  the reward depends on the aggregate only, and the transition of (x_i, z) does not
  depend on C at all. Hence E_C[reward] can be precomputed per (z,w,x,a) ONCE and
  the deviator's DP becomes O(1) in N. The only N-dependence left is the
  leave-one-out convolution, computed for all i in O(N^2) by prefix/suffix products.
"""
import numpy as np, time

GAMMA_D = 0.95
PI = (1.0, 2.6)
KAPPA = 0.15
GAMMA_N = 0.5
DEGR = 0.10
C_BUY = 1.4
V_HOLD = 0.35
PZ = np.array([[0.8, 0.2], [0.35, 0.65]])
PY = 0.5
HOLD, SELL = 0, 1

def z_stationary():
    w, v = np.linalg.eig(PZ.T)
    k = np.argmin(np.abs(w - 1.0))
    p = np.real(v[:, k]); p = p/p.sum()
    return p

PZ_STAT = z_stationary()

def base_reward(a, x, z, C, N):
    if a == SELL:
        return PI[z] - 2*KAPPA*(C/N) - (DEGR if x == 1 else C_BUY)
    return V_HOLD

def charge(C, N):
    return GAMMA_N*C*C/(N*N)

def next_x(a, x, y):
    if a == SELL: return 0
    return 1 if (y == 1 or x == 1) else 0

# ---------- aggregate distributions ----------
def sell_probs(q, z, w):
    return PY*q[:, z, w, 1] + (1-PY)*q[:, z, w, 0]

def conv_all(ps):
    d = np.array([1.0])
    for p in ps:
        d = np.convolve(d, [1-p, p])
    return d

def loo_convolutions(ps):
    """Leave-one-out sum distributions for all i, via prefix/suffix. O(N^2)."""
    n = len(ps)
    pre = [np.array([1.0])]
    for p in ps:
        pre.append(np.convolve(pre[-1], [1-p, p]))
    suf = [np.array([1.0])]
    for p in reversed(ps):
        suf.append(np.convolve(suf[-1], [1-p, p]))
    suf = suf[::-1]
    return [np.convolve(pre[i], suf[i+1]) for i in range(n)]

# ---------- exact welfare (poly) ----------
def stationary_xz(qi, nu, iters=600, tol=1e-13):
    """Joint stationary distribution of (x_i, z) under the mediator."""
    W = nu.shape[1]
    d = np.zeros((2, 2)); d[1, 0] = 1.0
    for _ in range(iters):
        nd = np.zeros((2, 2))
        for x in range(2):
            for z in range(2):
                if d[x, z] < 1e-16: continue
                for w in range(W):
                    pw = nu[z, w]
                    if pw < 1e-16: continue
                    for y in (0, 1):
                        py = PY if y == 1 else 1-PY
                        for a in (HOLD, SELL):
                            pa = qi[z, w, y] if a == SELL else 1-qi[z, w, y]
                            if pa < 1e-16: continue
                            x2 = next_x(a, x, y)
                            nd[x2, :] += d[x, z]*pw*py*pa*PZ[z, :]
        if np.abs(nd-d).max() < tol:
            d = nd; break
        d = nd
    return d

def exact_welfare(nu, q, N):
    """W = sum_i E[private_i] under the stationary distribution. Exact, poly."""
    Wn = nu.shape[1]
    # E over C given (z,w) of base and charge, per (x,a)
    ER = np.zeros((2, Wn, 2, 2))
    for z in range(2):
        for w in range(Wn):
            full = conv_all(sell_probs(q, z, w))
            # for grid i we need C_{-i}; use per-i below. Here: precompute per-i lazily.
            ER[z, w] = 0.0
    tot = 0.0
    loo = {}
    for z in range(2):
        for w in range(Wn):
            loo[(z, w)] = loo_convolutions(list(sell_probs(q, z, w)))
    for i in range(N):
        d = stationary_xz(q[i], nu)
        for z in range(2):
            for w in range(Wn):
                pw = nu[z, w]
                if pw < 1e-16: continue
                dm = loo[(z, w)][i]
                cs = np.arange(len(dm))
                for a in (HOLD, SELL):
                    C = cs + (1 if a == SELL else 0)
                    for x in range(2):
                        rew = np.array([base_reward(a, x, z, float(c), N) - charge(float(c), N)
                                        for c in C])
                        er = float(dm @ rew)
                        for y in (0, 1):
                            py = PY if y == 1 else 1-PY
                            pa = q[i, z, w, y] if a == SELL else 1-q[i, z, w, y]
                            tot += d[x, z]*pw*py*pa*er
    return tot

# ---------- exact IC oracle (structured; O(1) in N inside the DP) ----------
def exact_exploitability(nu, q, N, agent, loo=None, iters=800, tol=1e-13, p_enf=0.0):
    Wn = nu.shape[1]
    if loo is None:
        loo = {(z, w): loo_convolutions(list(sell_probs(q, z, w)))
               for z in range(2) for w in range(Wn)}
    # precompute E_{C_{-i}}[ private reward ] per (z,w,x,a)   <-- kills N-dependence
    ER = np.zeros((2, Wn, 2, 2))
    for z in range(2):
        for w in range(Wn):
            dm = loo[(z, w)][agent]
            cs = np.arange(len(dm))
            for a in (HOLD, SELL):
                C = cs + (1 if a == SELL else 0)
                for x in range(2):
                    rew = np.array([base_reward(a, x, z, float(c), N) - charge(float(c), N)
                                    for c in C])
                    ER[z, w, x, a] = float(dm @ rew)
    Vb = np.zeros((2, 2)); Vf = np.zeros((2, 2))
    qi = q[agent]
    for _ in range(iters):
        nb = np.zeros((2, 2)); nf = np.zeros((2, 2))
        for x in range(2):
            for z in range(2):
                sb = 0.0; sf = 0.0
                for y in (0, 1):
                    py = PY if y == 1 else 1-PY
                    jw = np.zeros((Wn, 2))
                    for w in range(Wn):
                        jw[w, SELL] = nu[z, w]*qi[z, w, y]
                        jw[w, HOLD] = nu[z, w]*(1-qi[z, w, y])
                    for rec in (HOLD, SELL):
                        prec = jw[:, rec].sum()
                        if prec < 1e-16: continue
                        post = jw[:, rec]/prec
                        vals = []
                        for a in (HOLD, SELL):
                            er = float(post @ ER[z, :, x, a])
                            pen = 0.0 if a == rec else -p_enf
                            x2 = next_x(a, x, y)
                            cont = float(PZ[z] @ Vb[x2])
                            vals.append(er + pen + GAMMA_D*cont)
                        sb += py*prec*max(vals)
                        er = float(post @ ER[z, :, x, rec])
                        x2 = next_x(rec, x, y)
                        sf += py*prec*(er + GAMMA_D*float(PZ[z] @ Vf[x2]))
                nb[x, z] = sb; nf[x, z] = sf
        if max(np.abs(nb-Vb).max(), np.abs(nf-Vf).max()) < tol:
            Vb, Vf = nb, nf; break
        Vb, Vf = nb, nf
    # report from the stationary (x,z) distribution rather than a single state
    d = stationary_xz(qi, nu)
    return float(np.sum(d*(Vb-Vf)))

def evaluate(nu, q, N, p_enf=0.0):
    Wn = nu.shape[1]
    loo = {(z, w): loo_convolutions(list(sell_probs(q, z, w)))
           for z in range(2) for w in range(Wn)}
    Wv = exact_welfare(nu, q, N)
    Es = np.array([exact_exploitability(nu, q, N, i, loo=loo, p_enf=p_enf) for i in range(N)])
    return Wv, Es

# ---------- parameterisation ----------
def unpack(theta, N, Wn):
    nl = 2*Wn
    logits = theta[:nl].reshape(2, Wn)
    e = np.exp(logits - logits.max(axis=1, keepdims=True))
    nu = e/e.sum(axis=1, keepdims=True)
    q = 1.0/(1.0 + np.exp(-theta[nl:].reshape(N, 2, Wn, 2)))
    return nu, q

def n_params(N, Wn): return 2*Wn + N*2*Wn*2

if __name__ == "__main__":
    print("=== validation: structured oracle vs the earlier unstructured implementation ===")
    import factored_market as fm
    def pr_fixed(a, x, z, C, N):
        return base_reward(a, x, z, C, N) - charge(C, N)
    fm.private_reward = pr_fixed
    for N in (4, 8):
        nu, q = fm.make_mediator(N, W=2, seed=1)
        t0 = time.perf_counter()
        e_old = fm.exact_verify(nu, q, N, agent=0)[2]
        t_old = time.perf_counter()-t0
        t0 = time.perf_counter()
        # old reports from a single start state (x=1,z=0); match that for comparison
        Wn = nu.shape[1]
        loo = {(z, w): loo_convolutions(list(sell_probs(q, z, w))) for z in range(2) for w in range(Wn)}
        # replicate single-state readout
        ER = np.zeros((2, Wn, 2, 2))
        for z in range(2):
            for w in range(Wn):
                dm = loo[(z, w)][0]; cs = np.arange(len(dm))
                for a in (HOLD, SELL):
                    C = cs + (1 if a == SELL else 0)
                    for x in range(2):
                        ER[z, w, x, a] = float(dm @ np.array([base_reward(a,x,z,float(c),N)-charge(float(c),N) for c in C]))
        Vb = np.zeros((2,2)); Vf = np.zeros((2,2)); qi = q[0]
        for _ in range(2000):
            nb = np.zeros((2,2)); nf = np.zeros((2,2))
            for x in range(2):
                for z in range(2):
                    sb=sf=0.0
                    for y in (0,1):
                        py = PY if y==1 else 1-PY
                        jw = np.zeros((Wn,2))
                        for w in range(Wn):
                            jw[w,SELL]=nu[z,w]*qi[z,w,y]; jw[w,HOLD]=nu[z,w]*(1-qi[z,w,y])
                        for rec in (HOLD,SELL):
                            prec=jw[:,rec].sum()
                            if prec<1e-16: continue
                            post=jw[:,rec]/prec
                            vals=[]
                            for a in (HOLD,SELL):
                                er=float(post@ER[z,:,x,a]); x2=next_x(a,x,y)
                                vals.append(er+GAMMA_D*float(PZ[z]@Vb[x2]))
                            sb+=py*prec*max(vals)
                            er=float(post@ER[z,:,x,rec]); x2=next_x(rec,x,y)
                            sf+=py*prec*(er+GAMMA_D*float(PZ[z]@Vf[x2]))
                    nb[x,z]=sb; nf[x,z]=sf
            if max(np.abs(nb-Vb).max(), np.abs(nf-Vf).max())<1e-13: Vb,Vf=nb,nf; break
            Vb,Vf=nb,nf
        e_new = float(Vb[1,0]-Vf[1,0]); t_new = time.perf_counter()-t0
        print(f"  N={N}: unstructured E={e_old:.8f} ({t_old:.3f}s) | structured E={e_new:.8f} ({t_new:.3f}s) "
              f"| |diff|={abs(e_old-e_new):.2e}")

    print("\n=== structured evaluator cost (welfare + all N exploitabilities) ===")
    print(f"{'N':>5} {'params':>7} {'eval_s':>8} {'W':>10} {'maxE':>9}")
    rows = []
    for N in (4, 8, 16, 32, 64, 128):
        nu, q = fm.make_mediator(N, W=2, seed=3)
        t0 = time.perf_counter(); Wv, Es = evaluate(nu, q, N); dt = time.perf_counter()-t0
        rows.append((N, dt))
        print(f"{N:>5} {n_params(N,2):>7} {dt:>8.3f} {Wv:>10.3f} {Es.max():>9.4f}")
    a = np.array(rows, float); lg = np.polyfit(np.log(a[:,0]), np.log(a[:,1]), 1)
    print(f"structured evaluation ~ N^{lg[0]:.2f}")
