"""Tasks 3-4 at full scale (operator model for design, true model for the post-audit).

For every cell:
  LP feasibility of the ORIGINAL policy pi0 with prices free in [0,35], margins 6 and 0,
    in the operator model (design-time) and in the true model (post-hoc only).
  At every iteration of the study's permanent-removal repair: is the current policy already
    LP-feasible although the constructed price exceeds 35 somewhere? (unnecessary removals)
  Minimum expected payment (LP) for the study's repaired policy vs the constructed price.
  Re-insertion: starting from the study's repaired policy, single-state changes
    (any valid action, including previously removed pairs) are accepted when they raise the
    operator-model welfare and the LP (cap 35, margin m) stays feasible; repeat to a local optimum.
    Done for m=6 and m=0. Priced by the LP minimum payment.
  Upper bounds without the cap/obedience constraints: operator planner, true planner, true max-kWh.
Usage: python check34_lp_reinsert.py <study dir> <out.csv> [seeds a b]
"""
import sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
sys.path.insert(0, sys.argv[1])
import indep_core as ic
from check1_reproduce import my_design

CAP = 35.
NS = ic.NS


def welfare_obey(m, pi):
    r = ic.reduce(m, pi)
    yes = np.ones(NS, bool)
    occ = np.zeros(NS); occ[list(ic.START)] = .5
    W = ic.value(ic.kernel(r, yes), r['w0'] + r['q'] * (pi > 0) * (r['w1'] - r['w0']))
    return (1 - ic.G) * occ @ W


def feasible(m, pi, margin):
    st, pay, cost = ic.lp_tariff(ic.reduce(m, pi), margin, CAP)
    return st in ('ok', 'empty'), pay


def reinsert(m, pi, margin, budget_s=240., objective='welfare'):
    """First-feasible best-gain single-state changes; returns pi, pay, moves, tested."""
    t0 = time.time()
    ok, pay = feasible(m, pi, margin)
    assert ok
    valid = m['q'] > 0; valid[:, 0] = True
    T = m['mis'] + m['q'][:, :, None] * (m['acc'] - m['mis'])
    R = np.where(np.arange(5) == 0, m['w0'][:, None], m['w0'][:, None] + m['q'] * (m['w1'] - m['w0'][:, None]))
    if objective == 'kwh': R = m['q'] * (np.arange(5) > 0)
    occ0 = np.zeros(NS); occ0[list(ic.START)] = .5
    moves = tested = 0
    rejected = set()
    while time.time() - t0 < budget_s:
        S = np.arange(NS)
        P = T[S, pi]
        V = ic.value(P, R[S, pi])
        base = (1 - ic.G) * occ0 @ V
        # exact objective change of a single-state switch s->a:
        # d = mu^T (I - G P')^{-1} ... use occupancy: gain = occ(s) * (Q(s,a) - V(s)) / (1 - G*... )
        # computed exactly with Sherman-Morrison style: evaluate directly for candidates with positive advantage
        occ = np.linalg.solve((np.eye(NS) - ic.G * P).T, (1 - ic.G) * occ0)
        Q = np.where(valid, R + ic.G * T @ V, -np.inf)
        adv = Q - V[:, None]
        cand = [(s, a) for s in range(NS) for a in range(5)
                if valid[s, a] and a != pi[s] and adv[s, a] > 1e-9 and occ[s] > 0 and (s, a, tuple(pi)) not in rejected]
        exact = []
        for s, a in cand:
            new = pi.copy(); new[s] = a
            Vn = ic.value(T[S, new], R[S, new])
            g = (1 - ic.G) * occ0 @ Vn - base
            if g > 1e-9: exact.append((g, s, a))
        exact.sort(reverse=True)
        done = False
        for g, s, a in exact:
            new = pi.copy(); new[s] = a
            tested += 1
            ok, p = feasible(m, new, margin)
            if ok:
                pi, pay, done = new, p, True
                moves += 1
                break
            rejected.add((s, a, tuple(pi)))
        if not done:
            return pi, pay, moves, tested, False
    return pi, pay, moves, tested, True  # time budget hit


def repair(m, pi0, margin):
    pi = pi0.copy(); blocked = np.zeros((NS, 5), bool)
    while True:
        pay = np.clip(ic.construct_tariff(ic.reduce(m, pi), margin), 0, 55)
        bad = (pi > 0) & (pay > CAP + 1e-9)
        if not bad.any(): return pi, np.minimum(pay, CAP), blocked
        blocked[np.flatnonzero(bad), pi[bad]] = True
        pi[bad] = 0
        pi, _ = ic.planner(m, blocked, start=pi)


def kwh_obey(m, pi):
    r = ic.reduce(m, pi); yes = np.ones(NS, bool)
    occ = np.zeros(NS); occ[list(ic.START)] = .5
    return (1 - ic.G) * occ @ ic.value(ic.kernel(r, yes), r['q'] * (pi > 0))


def evaluate(T, H, pi, pay):
    r = ic.reduce(T, pi)
    agents = ic.learned_agents(ic.reduce(H, pi), pay)
    return ic.audit(r, pay, agents)


def cell(args):
    seed, c = args
    t0 = time.time()
    price, tp, op, hp = ic.draw(seed, c)
    T, O, H = (ic.build(p, price) for p in (tp, op, hp))
    pi0, _ = ic.planner(O)
    pay0 = np.clip(ic.construct_tariff(ic.reduce(O, pi0), 6.), 0, 55)
    binding = int(((pi0 > 0) & (pay0 > CAP + 1e-9)).sum())
    row = dict(seed=seed, cell=c, binding_states=binding)
    # Task 3: original policy, prices free in [0,35]
    for nm, mod in (('op', O), ('true', T)):
        for mg in (6., 0.):
            row[f'pi0_feasible_{nm}_m{int(mg)}'] = feasible(mod, pi0, mg)[0]
    # LP minimal payment for pi0 without cap (to compare with the construct)
    st, payfree, cost = ic.lp_tariff(ic.reduce(O, pi0), 6., 1e4)
    con = ic.construct_tariff(ic.reduce(O, pi0), 6.)
    off = pi0 > 0
    row['pi0_lp_vs_construct_maxdiff'] = float(np.abs(payfree - con)[off].max()) if off.any() else 0.
    row['pi0_construct_is_pointwise_min'] = bool((con[off] <= payfree[off] + 1e-6).all()) if off.any() else True
    # study repair, tracking LP feasibility along the iterations
    pi = pi0.copy(); blocked = np.zeros((NS, 5), bool); unnecessary_iters = 0; it = 0
    while True:
        pay = np.clip(ic.construct_tariff(ic.reduce(O, pi), 6.), 0, 55)
        bad = (pi > 0) & (pay > CAP + 1e-9)
        if not bad.any(): break
        if feasible(O, pi, 6.)[0]: unnecessary_iters += 1
        blocked[np.flatnonzero(bad), pi[bad]] = True
        pi[bad] = 0
        pi, _ = ic.planner(O, blocked, start=pi); it += 1
    piR, payR = pi, np.minimum(pay, CAP)
    row['reroute_iterations'] = it
    row['reroute_iterations_with_feasible_lp'] = unnecessary_iters
    row['reroute_blocked_pairs'] = int(blocked.sum())
    okR, payRlp = feasible(O, piR, 6.)
    row['reroute_lp_payment_vs_construct'] = float(
        welfare_paid(O, piR, payRlp) - welfare_paid(O, piR, payR))
    designs = {'reference': (pi0, pay0), 'reroute': (piR, payR), 'reroute_lppay': (piR, payRlp)}
    piH, payH, _, _ = my_design(O, pi0, 'hold')
    designs['hold'] = (piH, payH)
    for mg in (6., 0.):
        start = piR if mg == 6. else piR
        pL, payL, mv, ts, timeout = reinsert(O, start.copy(), mg)
        designs[f'reinsert_m{int(mg)}'] = (pL, payL)
        row[f'reinsert_m{int(mg)}_moves'] = mv; row[f'reinsert_m{int(mg)}_lps'] = ts
        row[f'reinsert_m{int(mg)}_timeout'] = timeout
        row[f'reinsert_m{int(mg)}_restored_pairs'] = int(blocked[np.arange(NS), pL].sum())
    pK, payK, mv, ts, timeout = reinsert(O, piR.copy(), 6., objective='kwh')
    designs['reinsert_kwh_m6'] = (pK, payK); row['reinsert_kwh_m6_timeout'] = timeout
    for name, (pi, pay) in designs.items():
        row[f'{name}_opW'] = welfare_obey(O, pi)
        a = evaluate(T, H, pi, pay)
        for k in ('welfare', 'kWh', 'paid', 'obey_count', 'learned_count', 'obey_gap', 'learned_gap'):
            row[f'{name}_{k}'] = a[k]
        row[f'{name}_maxoffer'] = float(pay[pi > 0].max()) if (pi > 0).any() else 0.
    # known-model (oracle information) designs: what the contract itself forces
    piT0, _ = ic.planner(T)
    for mg in (0., 6.):
        pr, _, bl = repair(T, piT0, mg)
        pl, payl, mv, ts, timeout = reinsert(T, pr.copy(), mg)
        for name, pi in ((f'known_reroute_m{int(mg)}', pr), (f'known_reinsert_m{int(mg)}', pl)):
            row[f'{name}_welfare'] = welfare_obey(T, pi); row[f'{name}_kWh'] = kwh_obey(T, pi)
        row[f'known_reinsert_m{int(mg)}_timeout'] = timeout
        row[f'known_pi0_feasible_m{int(mg)}'] = feasible(T, piT0, mg)[0]
    # upper bounds without cap / obedience
    piT, _ = ic.planner(T)
    yes = np.ones(NS, bool)
    for name, pi in (('ub_truth_welfare', piT), ('ub_truth_kwh', ic.max_kwh_policy(T))):
        a = ic.audit(ic.reduce(T, pi), np.zeros(NS), yes)
        row[f'{name}_welfare'] = a['welfare']; row[f'{name}_kWh'] = a['kWh']
    row['seconds'] = time.time() - t0
    return row


def welfare_paid(m, pi, pay):
    r = ic.reduce(m, pi); yes = np.ones(NS, bool)
    occ = np.zeros(NS); occ[list(ic.START)] = .5
    occ = np.linalg.solve((np.eye(NS) - ic.G * ic.kernel(r, yes)).T, (1 - ic.G) * occ)
    return occ @ (r['q'] * (pi > 0) * pay)


if __name__ == '__main__':
    a, b = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (108, 120)
    jobs = [(s, c) for s in range(a, b) for c in range(64)]
    with ProcessPoolExecutor(11) as ex:
        rows = list(ex.map(cell, jobs, chunksize=2))
    pd.DataFrame(rows).to_csv(sys.argv[2], index=False)
