"""Task 4 (small scale): exact constrained optimum by full enumeration.

Reduced cell: 3 homes, one link block (fixed arrival prob QA, so ACK carries no information),
16 states (stress x 3 reserves).  Same physics, prices, wear, regional value, delta=0.95.
Known model (design = evaluation).  For every deterministic stationary recommendation
policy (746,496 of them) we compute the discounted welfare and kWh; then, in decreasing
order, the first policy for which the price LP (0<=p<=35, obedience advantage >= m at
every asked state of every home, others obeying) is feasible is the exact optimum over
deterministic stationary policies with stationary state-dependent prices.
It is compared with: unconstrained optimum, permanent-removal reroute, hold, and the
re-insertion local search.
Usage: python small_exact.py <out.csv>
"""
import sys, time
from itertools import product
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
from scipy.optimize import linprog
import indep_core as ic

G, WEAR, VALUE, CAP = .95, 2., (28., 52.), 35.
NH = 3
QA = .85
PH = [(z, np.array(x)) for z in (0, 1) for x in product((0, 1), repeat=NH)]
NS = len(PH)
BITS = np.array(list(product((0, 1), repeat=NH)))
START = [NS // 2 - 1, NS - 1]


def build(par, price):
    h, r, j = par['h'][:, :NH], par['r'][:, :NH], par['j']
    price = price[:NH]
    acc = np.zeros((NS, NH + 1, NS)); stay = np.zeros((NS, NS)); q = np.zeros((NS, NH + 1))
    own0 = np.zeros((NS, NH)); own1 = np.zeros((NS, NH + 1, NH)); w0 = np.zeros(NS); w1 = np.zeros((NS, NH + 1))

    def nxt(z, rem):
        full = r[z] + (1 - r[z]) * rem * (1 - h[z])
        p = np.prod(np.where(BITS == 1, full, 1 - full), axis=1)
        return np.concatenate([(1 - j[z]) * p, j[z] * p])
    for s, (z, x) in enumerate(PH):
        stay[s] = nxt(z, x); own0[s] = x * h[z] * price; w0[s] = own0[s].sum()
        for a in range(1, NH + 1):
            if not x[a - 1]: continue
            q[s, a] = QA
            rem = x.copy(); rem[a - 1] = 0
            acc[s, a] = nxt(z, rem)
            o = rem * h[z] * price; o[a - 1] -= WEAR
            own1[s, a] = o; w1[s, a] = o.sum() + VALUE[z]
    return dict(acc=acc, stay=stay, q=q, own0=own0, own1=own1, w0=w0, w1=w1)


def T_R(m):
    T = m['stay'][:, None, :] + m['q'][:, :, None] * (m['acc'] - m['stay'][:, None, :])
    T[:, 0] = m['stay']
    R = m['w0'][:, None] + m['q'] * (m['w1'] - m['w0'][:, None]); R[:, 0] = m['w0']
    K = m['q'] * (np.arange(NH + 1) > 0)
    return T, R, K


def all_policies(m):
    choices = [[0] + [a + 1 for a in range(NH) if x[a]] for _, x in PH]
    return np.array(list(product(*choices)), dtype=np.int8)


def objective_all(m, pols, chunk=40000):
    T, R, K = T_R(m)
    mu = np.zeros(NS); mu[START] = .5
    W = np.empty(len(pols)); E = np.empty(len(pols)); S = np.arange(NS)
    for i in range(0, len(pols), chunk):
        p = pols[i:i + chunk].astype(int)
        P = T[S, p]                       # (c, NS, NS)
        A = np.eye(NS) - G * P
        occ = np.linalg.solve(np.transpose(A, (0, 2, 1)), np.broadcast_to((1 - G) * mu, (len(p), NS))[..., None])[..., 0]
        W[i:i + chunk] = np.einsum('cs,cs->c', occ, R[S, p])
        E[i:i + chunk] = np.einsum('cs,cs->c', occ, K[S, p])
    return W, E


def operator(m, pi, i):
    S = np.arange(NS)
    q = m['q'][S, pi]; ask = pi == i + 1
    acc = m['acc'][S, pi]; acc[pi == 0] = m['stay'][pi == 0]
    P = m['stay'] + q[:, None] * (acc - m['stay'])
    Minv = np.linalg.inv(np.eye(NS) - G * P)
    ex = pi > 0
    u0 = m['own0'][:, i] + q * ex * (m['own1'][S, pi, i] - m['own0'][:, i])
    D = np.diag(q * ask)
    Delta = acc - m['stay']
    A = np.eye(NS) + G * Delta @ Minv @ D
    c = m['own1'][S, pi, i] - m['own0'][:, i] + G * Delta @ Minv @ u0
    return A, c, ask


def lp(m, pi, margin, cap=CAP):
    off = np.flatnonzero(pi > 0)
    if not len(off): return True, np.zeros(NS)
    rows, rhs = [], []
    for i in range(NH):
        A, c, ask = operator(m, pi, i)
        for s in np.flatnonzero(ask):
            rows.append(-A[s, off]); rhs.append(c[s] - margin)
    res = linprog(np.ones(len(off)), A_ub=np.array(rows), b_ub=np.array(rhs), bounds=[(0, cap)] * len(off), method='highs')
    pay = np.zeros(NS)
    if res.status == 0: pay[off] = res.x; return True, pay
    assert res.status == 2, res.message
    return False, None


def construct(m, pi, margin):
    pay = np.zeros(NS)
    for i in range(NH):
        A, c, ask = operator(m, pi, i)
        idx = np.flatnonzero(ask)
        if len(idx): pay[idx] = np.linalg.solve(A[np.ix_(idx, idx)], margin - c[idx])
    return pay


def planner(m, blocked=None, start=None, R=None):
    T, Rw, _ = T_R(m); R = Rw if R is None else R
    valid = m['q'] > 0; valid[:, 0] = True
    if blocked is not None: valid &= ~blocked
    S = np.arange(NS)
    pi = np.zeros(NS, int) if start is None else np.where(valid[S, start], start, 0)
    for _ in range(200):
        v = np.linalg.solve(np.eye(NS) - G * T[S, pi], R[S, pi])
        Q = np.where(valid, R + G * T @ v, -np.inf)
        new = np.where(Q[S, pi] >= Q.max(1) - 1e-9, pi, Q.argmax(1))
        if np.array_equal(new, pi): return pi
        pi = new
    raise RuntimeError


def repair(m, margin, mode):
    pi = planner(m); blocked = np.zeros((NS, NH + 1), bool)
    for _ in range(NS * (NH + 1) + 1):
        pay = np.clip(construct(m, pi, margin), 0, 55)
        bad = (pi > 0) & (pay > CAP + 1e-9)
        if not bad.any(): return pi
        if mode == 'hold': pi[bad] = 0; continue
        blocked[np.flatnonzero(bad), pi[bad]] = True; pi[bad] = 0
        pi = planner(m, blocked, start=pi)
    raise RuntimeError


def value_of(m, pi, kind='w'):
    T, R, K = T_R(m); S = np.arange(NS)
    mu = np.zeros(NS); mu[START] = .5
    v = np.linalg.solve(np.eye(NS) - G * T[S, pi], (R if kind == 'w' else K)[S, pi])
    return (1 - G) * mu @ v


def reinsert(m, pi, margin, kind='w'):
    T, R, K = T_R(m); R = R if kind == 'w' else K
    valid = m['q'] > 0; valid[:, 0] = True
    while True:
        cur = value_of(m, pi, kind)
        cand = []
        for s in range(NS):
            for a in np.flatnonzero(valid[s]):
                if a == pi[s]: continue
                new = pi.copy(); new[s] = a
                g = value_of(m, new, kind) - cur
                if g > 1e-9: cand.append((g, s, a))
        for g, s, a in sorted(cand, reverse=True):
            new = pi.copy(); new[s] = a
            if lp(m, new, margin)[0]: pi = new; break
        else: return pi


def exact(m, pols, score, margin):
    order = np.argsort(-score, kind='stable')
    for n, k in enumerate(order):
        if lp(m, pols[k].astype(int), margin)[0]:
            return k, n + 1
    raise RuntimeError


def instance(args):
    seed, cell = args
    t0 = time.time()
    price, tp, op, hp = ic.draw(seed, cell)
    m = build(tp, price)
    pols = all_policies(m)
    W, E = objective_all(m, pols)
    pi0 = planner(m)
    row = dict(seed=seed, cell=cell, n_policies=len(pols),
               unconstrained_W=W.max(), unconstrained_E=E.max(),
               pi0_W=value_of(m, pi0), pi0_E=value_of(m, pi0, 'e'))
    row['binding_states_m6'] = int(((pi0 > 0) & (construct(m, pi0, 6.) > CAP)).sum())
    for mg in (6., 0.):
        tag = f'm{int(mg)}'
        k, tried = exact(m, pols, W, mg)
        row[f'exact_W_{tag}'] = W[k]; row[f'exact_W_{tag}_E'] = E[k]; row[f'exact_W_{tag}_lps'] = tried
        k2, tried2 = exact(m, pols, E, mg)
        row[f'exact_E_{tag}'] = E[k2]; row[f'exact_E_{tag}_W'] = W[k2]
        for name in ('reroute', 'hold'):
            p = repair(m, mg, name)
            row[f'{name}_W_{tag}'] = value_of(m, p); row[f'{name}_E_{tag}'] = value_of(m, p, 'e')
        p = reinsert(m, repair(m, mg, 'reroute'), mg)
        row[f'reinsert_W_{tag}'] = value_of(m, p); row[f'reinsert_E_{tag}'] = value_of(m, p, 'e')
    row['seconds'] = time.time() - t0
    return row


if __name__ == '__main__':
    jobs = [(s, c) for s in range(108, 120) for c in range(3)]
    with ProcessPoolExecutor(10) as ex:
        rows = list(ex.map(instance, jobs))
    pd.DataFrame(rows).to_csv(sys.argv[1], index=False)
