"""Confirm the binding cell's flat-price boundary with the ORIGINAL best-response routine (policy iteration)
and with the reviewer's value iteration.  usage: python boundary_check.py <dynamic_contract dir> <raw dir>"""
import sys, json
import numpy as np, pandas as pd
import indep_model as IM
sys.path.insert(0, sys.argv[1])
import public_update as impl
raw = sys.argv[2]
cells = pd.read_csv(f'{raw}/flat_cells.csv')
out = {}
for hi in (.85, .5):
    c = cells[cells.hi == hi]
    row = c.loc[c.lo_T.idxmax()]
    seed, cell = int(row.seed), int(row.cell)
    true, B, A, price = IM.draw_cell(seed, cell)
    mB = IM.build(B, price, hi)
    pi, _, _ = IM.planner_vi(mB)
    pi_orig = impl.planner(impl.extend(impl.base.model(B, price), hi, True))
    T = impl.reduce_model(impl.extend(impl.base.model(true, price), hi, True), pi_orig)
    dT = IM.reduced(IM.build(true, price, hi), pi)
    res = dict(seed=seed, cell=cell, c_star=float(row.lo_T), pi_equal=bool((pi == pi_orig).all()))
    for dc in (-0.01, -1e-6, 0.0, 1e-6, 0.01):
        pay = np.full(IM.N, row.lo_T + dc)
        allyes = np.ones(IM.N, bool)
        g_orig, g_vi = [], []
        for i in range(4):
            P = impl.chain(T, allyes)
            v = np.linalg.solve(np.eye(IM.N) - IM.G * P, impl.private(T, allyes, pay, i))
            _, opt = impl.best(T, allyes, pay, i)
            g_orig.append(float(max(0, (opt - v).max())))
            g_vi.append(float(max(0, (IM.br_value_iteration(dT, allyes, pay, i) - IM.policy_value(dT, allyes, pay, i)).max())))
        res[f'dc={dc}'] = dict(max_gain_original_best=max(g_orig), max_gain_reviewer_vi=max(g_vi))
    out[str(hi)] = res
json.dump(out, open(f'{raw}/boundary_check.json', 'w'), indent=1)
print(json.dumps(out, indent=1))
