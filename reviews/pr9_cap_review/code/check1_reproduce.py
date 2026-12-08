"""Task 1: independent re-evaluation of all PR #9 designs, seeds 96-119, 64 cells, 5 modes.

(a) my model arrays vs the study's arrays (all 128 states, all actions; ACK-refuse vs miss)
(b) my own planner / construct tariff / hold / reroute vs the study's pi and pay
(c) my evaluator on the study's (pi, pay, learned agents) vs cap_cells.csv
(d) my evaluator on my own learned agents
Usage: python check1_reproduce.py <dir with capped_dispatch.py> <out.csv>
"""
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd

SRC, OUT = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else None)
sys.path.insert(0, SRC)
import indep_core as ic

CAP, MARGIN = 35., 6.


def my_design(m, pi0, mode):
    pi = pi0.copy()
    blocked = np.zeros((ic.NS, 5), bool)
    for it in range(ic.NS * 4 + 1):
        pay = np.clip(ic.construct_tariff(ic.reduce(m, pi), MARGIN), 0, 55)
        bad = (pi > 0) & (pay > CAP + 1e-9)
        if not bad.any():
            return pi, np.minimum(pay, CAP), it, blocked
        if mode == 'hold':
            pi[bad] = 0
        else:
            blocked[np.flatnonzero(bad), pi[bad]] = True
            pi[bad] = 0
            pi, _ = ic.planner(m, blocked, start=pi)
    raise RuntimeError


def cell(args):
    seed, c = args
    import public_update as pub, capped_dispatch as cd
    price, tp, op, hp = ic.draw(seed, c)
    T, O, H = (ic.build(p, price) for p in (tp, op, hp))
    truth, operator, home = cd.models(seed, c)
    # (a) model arrays
    err = 0.
    for mine, theirs in ((T, truth), (O, operator), (H, home)):
        yes, ref, mis, own, w, q = theirs
        live = mine['q'] > 0
        err = max(err, np.abs(mine['q'] - q).max(),
                  np.abs(np.where(live[..., None], mine['acc'] - yes, 0)).max(),
                  np.abs(np.where(live[..., None], mine['ref'] - ref, 0)).max(),
                  np.abs(np.where(live[..., None], mine['mis'] - mis, 0)).max(),
                  np.abs(mine['mis'][:, 0] - mis[:, 0]).max(),
                  np.abs(mine['own0'] - own[:, 0]).max(),
                  np.abs(np.where(live[..., None], mine['own1'] - own, 0)).max(),
                  np.abs(np.where(live, mine['w1'] - w, 0)).max())
    pi0 = pub.planner(operator)
    pay0 = pub.tariff(pub.reduce_model(operator, pi0), MARGIN)
    mypi0, _ = ic.planner(O)
    rows = []
    for mode in ('reference', 'flat', 'clip', 'hold', 'reroute'):
        pi = pi0.copy(); it = 0
        if mode in ('hold', 'reroute'):
            pi, pay, it = cd.design(operator, pi, pay0, mode, CAP)
            mpi, mpay, mit, _ = my_design(O, pi0, mode)
            same_pi = int((mpi != pi).sum()); pay_err = float(np.abs(np.where(pi > 0, mpay - pay, 0)).max())
        else:
            pay = {'flat': np.full(128, CAP), 'clip': np.minimum(pay0, CAP), 'reference': pay0}[mode]
            same_pi = 0; pay_err = 0.
            if mode == 'reference':
                my = np.clip(ic.construct_tariff(ic.reduce(O, pi0), MARGIN), 0, 55)
                pay_err = float(np.abs(np.where(pi0 > 0, my - pay0, 0)).max())
        r_true = ic.reduce(T, pi)
        # agents exactly as the study builds them
        est = pub.reduce_model(home, pi)
        agents = np.ones(128, bool)
        for i in range(4):
            b, _ = pub.best(est, np.ones(128, bool), pay, i)
            agents[pi == i + 1] = b[pi == i + 1]
        mine_agents = ic.learned_agents(ic.reduce(H, pi), pay)
        a1 = ic.audit(r_true, pay, agents)
        a2 = ic.audit(r_true, pay, mine_agents) if not np.array_equal(agents, mine_agents) else a1
        offered = pay[pi > 0]
        rows.append(dict(seed=seed, cell=c, mode=mode, model_err=err, pi0_diff=int((mypi0 != pi0).sum()),
                         pi_diff_mydesign=same_pi, pay_err_mydesign=pay_err,
                         agents_diff=int((agents != mine_agents).sum()),
                         max_offered=offered.max() if len(offered) else 0., n_offer_over_cap=int((offered > CAP + 1e-9).sum()),
                         **{k: v for k, v in a1.items()},
                         **{'own_' + k: v for k, v in a2.items()}))
    return rows


if __name__ == '__main__':
    jobs = [(s, c) for s in range(96, 120) for c in range(64)]
    with ProcessPoolExecutor(10) as ex:
        out = [r for rows in ex.map(cell, jobs, chunksize=8) for r in rows]
    pd.DataFrame(out).to_csv(OUT, index=False)
