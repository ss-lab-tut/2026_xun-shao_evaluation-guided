"""Independent re-implementation of the PR #7 public-update model (dynamic_contract/public_update.py).

Written by the reviewer WITHOUT importing study.py / public_update.py.  Only the random-number
draw order is copied (so that the same synthetic cells are produced); the model, planner,
tariff, best responses and values are derived and coded separately:

  * model: built state by state with explicit loops (comm memory b, stress z, four reserve bits)
  * planner: value iteration to 1e-12, then greedy (not policy iteration)
  * tariff: solved as ONE joint linear system in (V, pay) from the defining equations
      V = compliance value under pay,  accept-advantage on receipt = margin  (asked states)
    instead of the authors' "always-refuse reference chain" construction
  * best response: value iteration over a home's binary choice (not policy iteration)
  * latent check: the chain over (public state, hidden good class) under a fixed policy,
    to verify the 128-state belief model, and that "received-and-refused" != "missed".

State index convention (matches the authors so that policies can be compared):
  idx = b*32 + z*16 + x1*8 + x2*4 + x3*2 + x4   (b: 0 fresh, 1 evid. class0, 2 evid. class1, 3 none)
"""
import numpy as np

G = 0.95
WEAR = 2.0
VALUE = (28.0, 52.0)
CLASS = (0, 1, 0, 1)
M_CAL = 480
NB, NS = 4, 32
N = NB * NS


def bits(x):
    return [(x >> (3 - k)) & 1 for k in range(4)]


def draw_cell(seed, cell_id):
    """Same draw order as public_update.cell(); returns true, operator(B) and household(A) params."""
    rng = np.random.default_rng([seed, cell_id])
    h = rng.uniform(.1, .35, (2, 4)); h[1] += .22
    r = rng.uniform(.32, .68, (2, 4)); r[1] *= .35
    q = np.full((2, 4), .5)
    j = np.array([.24, .77])
    price = rng.uniform(28, 45, 4)
    true = (h, r, q, j)
    est = lambda: tuple((1 + rng.binomial(M_CAL, p)) / (M_CAL + 2) for p in true)
    B = est(); A = est()
    return true, B, A, price


def posterior0(b, hi, learn=True):
    """P(class 0 is the good class | public comm memory b)."""
    if not learn:
        return .5
    return (.5, hi, 1 - hi, .5)[b]


def build(params, price, hi, learn=True):
    """Return dict with per (state, action):
       reach[s,a]   P(message received)  (0 if a==0 or target has no reserve)
       Tacc[s,a,:]  next-state dist if received and accepted (export)
       Tref[s,a,:]  next-state dist if received and refused (ACK, reserve kept)
       Tmis[s,a,:]  next-state dist if not received (no ACK, reserve kept)
       own_keep[s,i], own_exp[s,a,i]  household i private stage utility (no payment)
       wel_keep[s], wel_exp[s,a]      stage welfare
    """
    h, r, _, j = params
    reach = np.zeros((N, 5))
    Tacc = np.zeros((N, 5, N)); Tref = np.zeros_like(Tacc); Tmis = np.zeros_like(Tacc)
    own_keep = np.zeros((N, 4)); own_exp = np.zeros((N, 5, 4))
    wel_keep = np.zeros(N); wel_exp = np.zeros((N, 5))

    memo = {}

    def phys_next(z, rem):
        key = (z, tuple(rem))
        if key in memo:
            return memo[key]
        # next reserve bit k = 1 w.p. r + (1-r)*rem*(1-h); next stress from j[z]
        out = np.zeros(NS)
        pk = [r[z][k] + (1 - r[z][k]) * rem[k] * (1 - h[z][k]) for k in range(4)]
        for z2 in (0, 1):
            pz = j[z] if z2 else 1 - j[z]
            for x2 in range(16):
                p = pz
                for k, bk in enumerate(bits(x2)):
                    p *= pk[k] if bk else 1 - pk[k]
                out[z2 * 16 + x2] += p
        memo[key] = out
        return out

    for b in range(NB):
        p0 = posterior0(b, hi, learn)
        for z in (0, 1):
            for x in range(16):
                s = b * NS + z * 16 + x
                xb = bits(x)
                keep_util = [xb[k] * h[z][k] * price[k] for k in range(4)]
                own_keep[s] = keep_util
                wel_keep[s] = sum(keep_util)
                keep_next = phys_next(z, xb)
                for a in range(5):
                    if a == 0:
                        nb_ok = nb_fail = (3 if b == 0 else 0)
                    else:
                        c = CLASS[a - 1]
                        if b == 0:
                            nb_ok = 1 + c          # ACK from class c -> evidence that c is good
                            nb_fail = 2 - c        # silence from class c -> evidence for the other
                        else:
                            nb_ok = nb_fail = 0
                    if a == 0:
                        Tmis[s, a, nb_fail * NS:(nb_fail + 1) * NS] = keep_next
                        Tacc[s, a] = Tref[s, a] = Tmis[s, a]
                        own_exp[s, a] = keep_util; wel_exp[s, a] = sum(keep_util)
                        continue
                    i = a - 1
                    rp = (p0 if CLASS[i] == 0 else 1 - p0) * hi + \
                         ((1 - p0) if CLASS[i] == 0 else p0) * (1 - hi)
                    reach[s, a] = rp * xb[i]
                    rem = list(xb); rem[i] = 0
                    Tacc[s, a, nb_ok * NS:(nb_ok + 1) * NS] = phys_next(z, rem)
                    Tref[s, a, nb_ok * NS:(nb_ok + 1) * NS] = keep_next
                    Tmis[s, a, nb_fail * NS:(nb_fail + 1) * NS] = keep_next
                    u = [rem[k] * h[z][k] * price[k] for k in range(4)]
                    u[i] -= WEAR
                    own_exp[s, a] = u
                    wel_exp[s, a] = sum(u) + VALUE[z]
    return dict(reach=reach, Tacc=Tacc, Tref=Tref, Tmis=Tmis, own_keep=own_keep,
                own_exp=own_exp, wel_keep=wel_keep, wel_exp=wel_exp)


def reach_check(hi):
    """Reach prob of the same class next day: start of block, after ACK, after silence."""
    out = {}
    for name, b in (('fresh', 0), ('after_ack', 1), ('after_silence', 2)):
        p0 = posterior0(b, hi)
        out[name] = p0 * hi + (1 - p0) * (1 - hi)   # class 0 (class 0 was the one asked)
    return out


def planner_vi(m, tol=1e-12):
    """Optimal stationary recommendation assuming all received requests are executed."""
    q = m['reach']
    T = m['Tmis'] + q[:, :, None] * (m['Tacc'] - m['Tmis'])
    R = m['wel_keep'][:, None] + q * (m['wel_exp'] - m['wel_keep'][:, None])
    valid = (q > 0); valid[:, 0] = True
    v = np.zeros(N)
    for _ in range(20000):
        Q = np.where(valid, R + G * T @ v, -np.inf)
        nv = Q.max(1)
        if np.max(abs(nv - v)) < tol:
            v = nv; break
        v = nv
    Q = np.where(valid, R + G * T @ v, -np.inf)
    return Q.argmax(1), Q, v


def reduced(m, pi):
    I = np.arange(N)
    return dict(pi=pi, q=m['reach'][I, pi], Y=m['Tacc'][I, pi], F=m['Tref'][I, pi], X=m['Tmis'][I, pi],
                r0=m['own_keep'], r1=m['own_exp'][I, pi], w0=m['wel_keep'], w1=m['wel_exp'][I, pi])


def chain(d, take):
    q = d['q'][:, None]
    return d['X'] + q * (np.where(take[:, None], d['Y'], d['F']) - d['X'])


def home_reward(d, take, pay, i):
    asked = d['pi'] == i + 1
    return d['r0'][:, i] + d['q'] * take * (d['r1'][:, i] - d['r0'][:, i] + asked * pay)


def tariff_joint(d, margin):
    """Solve for (V_i, pay) jointly.  Unknowns: V_i (128) for each home, pay on its asked states.
       V_i = r_i(pay) + G P_comply V_i   and, on asked states with q>0,
       pay + r1 - r0 + G (Y - F) V_i = margin."""
    pay = np.zeros(N)
    all_yes = np.ones(N, bool)
    P = chain(d, all_yes)
    for i in range(4):
        asked = (d['pi'] == i + 1) & (d['q'] > 0)
        idx = np.flatnonzero(asked)
        k = len(idx)
        if k == 0:
            continue
        # unknown vector u = [V (N), p (k)]
        Amat = np.zeros((N + k, N + k)); rhs = np.zeros(N + k)
        Amat[:N, :N] = np.eye(N) - G * P
        rhs[:N] = d['r0'][:, i] + d['q'] * (d['r1'][:, i] - d['r0'][:, i]) * asked
        for c, s in enumerate(idx):
            Amat[s, N + c] = -d['q'][s]          # V_s - q_s p_s - ... = ...
            Amat[N + c, N + c] = 1.0
            Amat[N + c, :N] = G * (d['Y'][s] - d['F'][s])
            rhs[N + c] = margin - (d['r1'][s, i] - d['r0'][s, i])
        u = np.linalg.solve(Amat, rhs)
        pay[idx] = u[N:]
    return pay   # NOT clipped


def br_value_iteration(d, others, pay, i, tol=1e-12):
    """Optimal value for home i (others fixed) by value iteration over i's choices on asked states."""
    asked = (d['pi'] == i + 1)
    take_others = others.copy()
    Pacc = chain(d, np.where(asked, True, take_others))
    Pref = chain(d, np.where(asked, False, take_others))
    racc = home_reward(d, np.where(asked, True, take_others), pay, i)
    rref = home_reward(d, np.where(asked, False, take_others), pay, i)
    v = np.zeros(N)
    for _ in range(50000):
        a = racc + G * Pacc @ v
        b = rref + G * Pref @ v
        nv = np.where(asked, np.maximum(a, b), a)
        if np.max(abs(nv - v)) < tol:
            v = nv; break
        v = nv
    return v


def policy_value(d, take, pay, i):
    return np.linalg.solve(np.eye(N) - G * chain(d, take), home_reward(d, take, pay, i))


def flat_coefficients(d):
    """For a flat price c paid on delivery: accept-minus-refuse advantage on receipt
       adv_i(s; c) = alpha(s) + c * beta(s), under all-comply, for the asked home i.
       Returns arrays over asked states with q>0: (home, state, alpha, beta)."""
    all_yes = np.ones(N, bool)
    P = chain(d, all_yes)
    Minv = np.linalg.inv(np.eye(N) - G * P)
    rows = []
    for i in range(4):
        asked = d['pi'] == i + 1
        r_nopay = home_reward(d, all_yes, np.zeros(N), i)
        V0 = Minv @ r_nopay
        Wn = Minv @ (d['q'] * asked)          # discounted expected number of paid deliveries
        for s in np.flatnonzero(asked & (d['q'] > 0)):
            dY = d['Y'][s] - d['F'][s]
            alpha = d['r1'][s, i] - d['r0'][s, i] + G * dY @ V0
            beta = 1 + G * dY @ Wn
            rows.append((i, s, alpha, beta))
    return rows


def feasible_interval(rows, margin=0.0, cap=55.0):
    lo, hi = 0.0, cap
    for _, _, a, b in rows:
        if b > 1e-12:
            lo = max(lo, (margin - a) / b)
        elif b < -1e-12:
            hi = min(hi, (margin - a) / b)
        elif a < margin:
            return np.nan, np.nan
    return lo, hi


def occupancy(d, take):
    mu = np.zeros(N); mu[[15, 31]] = .5
    return np.linalg.solve((np.eye(N) - G * chain(d, take)).T, (1 - G) * mu)


def outcomes(d, take, pay):
    occ = occupancy(d, take)
    wel = d['w0'] + d['q'] * take * (d['w1'] - d['w0'])
    deliv = d['q'] * take
    return occ @ wel, occ @ deliv, occ @ (deliv * pay)


def latent_values(params, price, hi, pi, take, pay, i):
    """Value of home i and welfare computed on the chain over (public state, hidden good class g).
       Returns arrays (N,2): values conditional on g."""
    h, r, _, j = params
    m = build(params, price, hi, learn=True)
    d = reduced(m, pi)
    size = N * 2
    P = np.zeros((size, size)); Ri = np.zeros(size); Rw = np.zeros(size)
    for s in range(N):
        b = s // NS
        for g in (0, 1):
            row = s * 2 + g
            a = pi[s]
            Ri[row] = d['r0'][s, i]; Rw[row] = d['w0'][s]
            if a == 0:
                outs = [(1.0, d['X'][s], False)]
            else:
                c = CLASS[a - 1]
                xbit = bits(s % 16)[a - 1]
                p = (hi if c == g else 1 - hi) * xbit
                acc = bool(take[s])
                outs = [(p, d['Y'][s] if acc else d['F'][s], acc), (1 - p, d['X'][s], False)]
                if acc:
                    Ri[row] += p * (d['r1'][s, i] - d['r0'][s, i] + (a == i + 1) * pay[s])
                    Rw[row] += p * (d['w1'][s] - d['w0'][s])
            for p, dist, _ in outs:
                for s2 in np.flatnonzero(dist):
                    b2 = s2 // NS
                    if b2 == 0:  # new block: hidden class redrawn
                        P[row, s2 * 2] += p * dist[s2] * .5
                        P[row, s2 * 2 + 1] += p * dist[s2] * .5
                    else:
                        P[row, s2 * 2 + g] += p * dist[s2]
    Vi = np.linalg.solve(np.eye(size) - G * P, Ri).reshape(N, 2)
    Vw = np.linalg.solve(np.eye(size) - G * P, Rw).reshape(N, 2)
    return Vi, Vw
