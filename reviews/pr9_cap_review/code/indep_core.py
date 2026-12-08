"""Independent re-implementation of the PR #9 capped-dispatch model.

Nothing here imports study.py, public_update.py or capped_dispatch.py.
Only the published specification (docs + random-draw order) is reused.

State s = b*32 + z*16 + x0*8 + x1*4 + x2*2 + x3
  b: communication block (0 fresh day 1, 1 evidence class 0, 2 evidence class 1, 3 no evidence)
  z: stress (0 normal, 1 tight); x_k: home k holds a usable 1 kWh reserve.
Action a: 0 no request, a=k+1 request to home k.
"""
from itertools import product
import numpy as np
from scipy.optimize import linprog

G = .95
WEAR = 2.
VALUE = (28., 52.)
NS = 128
CLASS = (0, 1, 0, 1)
PHYS = [(z, np.array(x)) for z in (0, 1) for x in product((0, 1), repeat=4)]
BITS = np.array(list(product((0, 1), repeat=4)))
START = (15, 31)  # block 0, all homes full, normal / tight, weight 1/2 each


# ---------------------------------------------------------------- data draws
def draw(seed, cell, n=480):
    """Same draw order as the study (data generation only)."""
    rng = np.random.default_rng([seed, cell])
    h = rng.uniform(.1, .35, (2, 4)); h[1] += .22
    r = rng.uniform(.32, .68, (2, 4)); r[1] *= .35
    q = np.full((2, 4), .5); j = np.array([.24, .77])
    price = rng.uniform(28, 45, 4)
    truth = dict(h=h, r=r, j=j)
    est = []
    for _ in range(2):
        hh, rr, _qq, jj = [(1 + rng.binomial(n, p)) / (n + 2) for p in (h, r, q, j)]
        est.append(dict(h=hh, r=rr, j=jj))
    return price, truth, est[0], est[1]  # truth, operator (B and A), homes


# ---------------------------------------------------------------- model
def link_beliefs(hi):
    """Latent mode m in {0,1} = which class is good for a 2-day block.
    Returns P(class0 good) for each block, and the block reached after day 1."""
    prior = {0: .5, 3: .5}
    # Bayes from day-1 observation
    post = {}
    for c in (0, 1):
        for ack in (0, 1):
            num = .5 * (hi if c == 0 else 1 - hi)  # mode 0 (class0 good)
            num = num if ack else .5 * (1 - (hi if c == 0 else 1 - hi))
            den = .5 * (hi if c == 0 else 1 - hi) + .5 * (1 - hi if c == 0 else hi)
            den = den if ack else 1 - den
            post[c, ack] = num / den
    belief = {0: .5, 1: hi, 2: 1 - hi, 3: .5}
    nxt = {}
    for (c, ack), p in post.items():
        if abs(p - hi) < 1e-12: nxt[c, ack] = 1
        elif abs(p - (1 - hi)) < 1e-12: nxt[c, ack] = 2
        else: raise AssertionError((c, ack, p))
    return belief, nxt


def build(par, price, hi=.85):
    """Arrays indexed [s, a(, s')]:
    acc  : kernel if the request arrives and the home exports
    ref  : kernel if it arrives and the home keeps the reserve (ACK sent)
    mis  : kernel if it does not arrive (no ACK)
    q    : arrival probability (0 if the home is empty / no request)
    own0 : private reward of each home with no export [s,4]
    own1 : private reward of each home if home a-1 exports [s,a,4] (pay excluded)
    w0,w1: regional welfare without / with the export."""
    h, r, j = par['h'], par['r'], par['j']
    belief, nxt = link_beliefs(hi)
    acc = np.zeros((NS, 5, NS)); ref = np.zeros_like(acc); mis = np.zeros_like(acc)
    q = np.zeros((NS, 5)); own0 = np.zeros((NS, 4)); own1 = np.zeros((NS, 5, 4))
    w0 = np.zeros(NS); w1 = np.zeros((NS, 5))

    def phys_next(z, rem):
        full = r[z] + (1 - r[z]) * rem * (1 - h[z])
        p = np.prod(np.where(BITS == 1, full, 1 - full), axis=1)
        return np.concatenate([(1 - j[z]) * p, j[z] * p])

    for b in range(4):
        for k, (z, x) in enumerate(PHYS):
            s = b * 32 + k
            stay = phys_next(z, x)
            own0[s] = x * h[z] * price
            w0[s] = own0[s].sum()
            for a in range(5):
                if a == 0 or x[a - 1] == 0:
                    tgt_ok = tgt_no = (3 if b == 0 else 0)
                    if a == 0:
                        for K in (acc, ref, mis):
                            K[s, 0, tgt_ok * 32:(tgt_ok + 1) * 32] = stay
                    continue
                c = CLASS[a - 1]
                pc = belief[b] if c == 0 else 1 - belief[b]
                q[s, a] = pc * hi + (1 - pc) * (1 - hi)
                if b == 0:
                    tgt_ok, tgt_no = nxt[c, 1], nxt[c, 0]
                else:
                    tgt_ok = tgt_no = 0
                rem = x.copy(); rem[a - 1] = 0
                gone = phys_next(z, rem)
                acc[s, a, tgt_ok * 32:(tgt_ok + 1) * 32] = gone
                ref[s, a, tgt_ok * 32:(tgt_ok + 1) * 32] = stay
                mis[s, a, tgt_no * 32:(tgt_no + 1) * 32] = stay
                o = rem * h[z] * price
                o[a - 1] -= WEAR
                own1[s, a] = o
                w1[s, a] = o.sum() + VALUE[z]
    for K in (acc, ref, mis):
        live = K.sum(-1) > 0
        assert np.allclose(K.sum(-1)[live], 1)
    return dict(acc=acc, ref=ref, mis=mis, q=q, own0=own0, own1=own1, w0=w0, w1=w1)


# ---------------------------------------------------------------- planning
def planner(m, blocked=None, start=None):
    q = m['q']
    valid = (q > 0); valid[:, 0] = True
    if blocked is not None: valid &= ~blocked
    T = m['mis'] + q[:, :, None] * (m['acc'] - m['mis'])
    R = m['w0'][:, None] + q * (m['w1'] - m['w0'][:, None])
    R = np.where(np.arange(5) == 0, m['w0'][:, None], R)
    pi = np.zeros(NS, int) if start is None else np.where(valid[np.arange(NS), start], start, 0)
    I = np.eye(NS)
    for _ in range(200):
        v = np.linalg.solve(I - G * T[np.arange(NS), pi], R[np.arange(NS), pi])
        Q = np.where(valid, R + G * T @ v, -np.inf)
        new = Q.argmax(1)
        # keep current action unless strictly better (stable tie handling)
        keep = Q[np.arange(NS), pi] >= Q[np.arange(NS), new] - 1e-9
        new = np.where(keep, pi, new)
        if np.array_equal(new, pi): return pi, v
        pi = new
    raise RuntimeError('planner')


def max_kwh_policy(m):
    q = m['q']; valid = q > 0; valid[:, 0] = True
    T = m['mis'] + q[:, :, None] * (m['acc'] - m['mis'])
    R = q.copy()
    pi = np.zeros(NS, int); I = np.eye(NS)
    for _ in range(200):
        v = np.linalg.solve(I - G * T[np.arange(NS), pi], R[np.arange(NS), pi])
        Q = np.where(valid, R + G * T @ v, -np.inf)
        new = np.where(Q[np.arange(NS), pi] >= Q.max(1) - 1e-9, pi, Q.argmax(1))
        if np.array_equal(new, pi): return pi
        pi = new
    raise RuntimeError


# ---------------------------------------------------------------- evaluation
def reduce(m, pi):
    S = np.arange(NS)
    return dict(pi=pi, q=m['q'][S, pi], acc=m['acc'][S, pi], ref=m['ref'][S, pi],
                mis=m['mis'][S, pi], own0=m['own0'], own1=m['own1'][S, pi],
                w0=m['w0'], w1=m['w1'][S, pi])


def kernel(r, take):
    return r['mis'] + r['q'][:, None] * (np.where(take[:, None], r['acc'], r['ref']) - r['mis'])


def home_reward(r, take, pay, i):
    ask = r['pi'] == i + 1
    ex = take & (r['pi'] > 0)
    return r['own0'][:, i] + r['q'] * ex * (r['own1'][:, i] - r['own0'][:, i] + ask * pay)


def value(P, u):
    return np.linalg.solve(np.eye(NS) - G * P, u)


def best_value(r, others, pay, i):
    """Optimal value of home i (any stationary accept/refuse rule at its own asked
    states, others fixed). Howard iteration from 'refuse' then from 'accept' as check."""
    ask = r['pi'] == i + 1
    out = []
    for init in (False, True):
        take = others.copy(); take[ask] = init
        for _ in range(300):
            v = value(kernel(r, take), home_reward(r, take, pay, i))
            adv = r['own1'][:, i] + pay - r['own0'][:, i] + G * (r['acc'] - r['ref']) @ v
            new = take.copy(); new[ask] = adv[ask] > 1e-11
            # switch only when strictly improving
            new[ask] = np.where(np.abs(adv[ask]) <= 1e-11, take[ask], new[ask])
            if np.array_equal(new, take): break
            take = new
        else: raise RuntimeError('best')
        out.append((v, take))
    assert np.max(np.abs(out[0][0] - out[1][0])) < 1e-8
    return out[1]


def audit(r, pay, agents, tol=1e-7):
    occ = np.zeros(NS); occ[list(START)] = .5
    occ = np.linalg.solve((np.eye(NS) - G * kernel(r, agents)).T, (1 - G) * occ)
    ex = agents & (r['pi'] > 0)
    welfare = occ @ (r['w0'] + r['q'] * ex * (r['w1'] - r['w0']))
    kwh = occ @ (r['q'] * ex); paid = occ @ (r['q'] * ex * pay)
    res = dict(welfare=welfare, kWh=kwh, paid=paid)
    yes = np.ones(NS, bool)
    for name, base in (('obey', yes), ('learned', agents)):
        gains = []
        for i in range(4):
            v = value(kernel(r, base), home_reward(r, base, pay, i))
            vb, _ = best_value(r, base, pay, i)
            gains.append(max(0., (vb - v).max()))
        res[name + '_count'] = int(sum(g > tol for g in gains)); res[name + '_gap'] = max(gains)
    res['refused'] = int(np.count_nonzero((r['pi'] > 0) & ~agents))
    return res


def learned_agents(r_home, pay):
    yes = np.ones(NS, bool); agents = yes.copy()
    for i in range(4):
        # the study's household starts from 'accept' and accepts ties
        ask = r_home['pi'] == i + 1
        take = yes.copy()
        for _ in range(300):
            v = value(kernel(r_home, take), home_reward(r_home, take, pay, i))
            adv = r_home['own1'][:, i] + pay - r_home['own0'][:, i] + G * (r_home['acc'] - r_home['ref']) @ v
            new = take.copy(); new[ask] = adv[ask] >= -1e-9
            if np.array_equal(new, take): break
            take = new
        agents[ask] = take[ask]
    return agents


# ---------------------------------------------------------------- tariffs
def obedience_operator(r, i):
    """Advantage of accepting at the asked states of home i, under all-obey,
    as an affine map of the tariff vector p:  adv = A p + c  (rows = all states)."""
    yes = np.ones(NS, bool)
    ask = r['pi'] == i + 1
    P = kernel(r, yes)
    Minv = np.linalg.inv(np.eye(NS) - G * P)
    u0 = home_reward(r, yes, np.zeros(NS), i)
    D = np.diag(r['q'] * ask)
    Delta = r['acc'] - r['ref']
    A = np.eye(NS) + G * Delta @ Minv @ D
    c = r['own1'][:, i] - r['own0'][:, i] + G * Delta @ Minv @ u0
    return A, c, ask


def construct_tariff(r, margin):
    """Tariff with obedience advantage exactly = margin at every asked state
    (solved as one linear system per home; no clipping)."""
    pay = np.zeros(NS)
    for i in range(4):
        A, c, ask = obedience_operator(r, i)
        idx = np.flatnonzero(ask)
        if not len(idx): continue
        # unknown p only on ask states; other entries of p do not enter home i's value
        sol = np.linalg.solve(A[np.ix_(idx, idx)], margin - c[idx])
        pay[idx] = sol
    return pay


def lp_tariff(r, margin, cap, objective='payment'):
    """min expected discounted payment s.t. obedience advantage >= margin at every
    asked state of every home, 0 <= p <= cap.  Returns (status, pay, payment)."""
    occ = np.zeros(NS); occ[list(START)] = .5
    yes = np.ones(NS, bool)
    occ = np.linalg.solve((np.eye(NS) - G * kernel(r, yes)).T, (1 - G) * occ)
    off = np.flatnonzero(r['pi'] > 0)
    if not len(off): return 'empty', np.zeros(NS), 0.
    rows, rhs = [], []
    for i in range(4):
        A, c, ask = obedience_operator(r, i)
        for s in np.flatnonzero(ask):
            rows.append(-A[s, off]); rhs.append(c[s] - margin)
    cost = (occ * r['q'])[off] if objective == 'payment' else np.ones(len(off))
    res = linprog(cost, A_ub=np.array(rows), b_ub=np.array(rhs),
                  bounds=[(0, cap)] * len(off), method='highs')
    pay = np.zeros(NS)
    if res.status == 0:
        pay[off] = res.x
        return 'ok', pay, float(res.fun) if objective == 'payment' else None
    if res.status == 2: return 'infeasible', None, None
    raise RuntimeError(res.message)


def min_violation(r, margin, cap):
    """Elastic LP: minimise total shortfall of obedience advantage below margin
    with 0<=p<=cap; returns per-state shortfall (identifies states that cannot
    be served under this policy)."""
    off = np.flatnonzero(r['pi'] > 0)
    rows, rhs, who = [], [], []
    for i in range(4):
        A, c, ask = obedience_operator(r, i)
        for s in np.flatnonzero(ask):
            rows.append((A[s, off], c[s])); who.append(s)
    n, k = len(off), len(who)
    Aub = np.zeros((k, n + k)); b = np.zeros(k)
    for t, (row, cs) in enumerate(rows):
        Aub[t, :n] = -row; Aub[t, n + t] = -1; b[t] = cs - margin
    res = linprog(np.r_[np.zeros(n), np.ones(k)], A_ub=Aub, b_ub=b,
                  bounds=[(0, cap)] * n + [(0, None)] * k, method='highs')
    assert res.status == 0
    short = np.zeros(NS); short[who] = res.x[n:]
    return short
