"""Cheapest uniform (flat) price that sustains all-comply in the PR #7 final model (public ACK update).

usage: python flat_price.py <dynamic_contract dir at 9b2bdf6> <outdir>

For every region (seed 96..107), cell (0..63) and link condition hi in {0.5, 0.85}:
  * B's recommendation/update rule pi = optimal policy in B's estimated 128-state model
    (reviewer's value iteration; checked equal to the original planner's choice),
  * for a flat price c paid per delivered kWh, the accept-minus-refuse advantage on receipt
    under all-comply is affine in c:  adv(s;c) = alpha(s) + c*beta(s)   (derived, not assumed
    monotone; beta(s) = 1 + G*(Y-F)(s) @ W, W = discounted future paid deliveries),
  * all-comply is optimal for home i  <=>  adv >= 0 on every asked state with q>0  (one-shot
    deviation principle for a finite discounted MDP), so the feasible set is an interval.
Writes per-cell coefficients summary and region/common evaluations.
"""
import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import indep_model as IM

ORIG = sys.argv[1] if len(sys.argv) > 1 else None
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else '.')
N = IM.N


def household_policy(dA, pay):
    """Each home's best response to all-others-comply in its own (estimated) model; tie -> accept."""
    take = np.ones(N, bool)
    allyes = np.ones(N, bool)
    for i in range(4):
        asked = dA['pi'] == i + 1
        v = IM.br_value_iteration(dA, allyes, pay, i)
        a = dA['q'] * (dA['r1'][:, i] - dA['r0'][:, i] + pay) + IM.G * (dA['X'] + dA['q'][:, None] * (dA['Y'] - dA['X'])) @ v
        b = dA['q'] * 0 + IM.G * (dA['X'] + dA['q'][:, None] * (dA['F'] - dA['X'])) @ v
        # compare only the part that differs (r0 common)
        take[asked] = (a - b)[asked] >= -1e-9
    return take


def gaps(dT, others, pay):
    g = []
    for i in range(4):
        v = IM.policy_value(dT, others, pay, i)
        vopt = IM.br_value_iteration(dT, others, pay, i)
        g.append(max(0.0, float((vopt - v).max())))
    return g


def cell_job(args):
    seed, cell_id, hi = args
    true, B, A, price = IM.draw_cell(seed, cell_id)
    mB = IM.build(B, price, hi); mT = IM.build(true, price, hi); mA = IM.build(A, price, hi)
    pi, _, _ = IM.planner_vi(mB)
    dT, dB, dA = IM.reduced(mT, pi), IM.reduced(mB, pi), IM.reduced(mA, pi)
    rowsT = IM.flat_coefficients(dT)
    rowsB = IM.flat_coefficients(dB)
    rowsA = IM.flat_coefficients(dA)
    res = dict(seed=seed, cell=cell_id, hi=hi, pi=pi.tolist())
    for tag, rows in (('T', rowsT), ('B', rowsB), ('A', rowsA)):
        lo, up = IM.feasible_interval(rows, 0.0)
        lo6, up6 = IM.feasible_interval(rows, 6.0)
        res[f'lo_{tag}'] = lo; res[f'up_{tag}'] = up; res[f'lo6_{tag}'] = lo6; res[f'up6_{tag}'] = up6
        res[f'beta_min_{tag}'] = min(r[3] for r in rows) if rows else np.nan
        res[f'beta_max_{tag}'] = max(r[3] for r in rows) if rows else np.nan
    # proposed tariff (B model, margin 6) and truth zero-margin state-dependent tariff
    payP = IM.tariff_joint(dB, 6.0)
    asked = (pi > 0) & (dB['q'] > 0)
    res['prop_unclipped_min'] = float(payP[asked].min()); res['prop_unclipped_max'] = float(payP[asked].max())
    res['prop_pay'] = np.clip(payP, 0, 55).tolist()
    res['truth0_pay'] = np.clip(IM.tariff_joint(dT, 0.0), 0, 55).tolist()
    return res


def evaluate(job):
    """Evaluate a cell at a given pay vector: obedience (truth), learned agents (A), outcomes."""
    seed, cell_id, hi, pi, pay = job
    true, B, A, price = IM.draw_cell(seed, cell_id)
    pi = np.array(pi); pay = np.array(pay, float)
    dT = IM.reduced(IM.build(true, price, hi), pi)
    dA = IM.reduced(IM.build(A, price, hi), pi)
    allyes = np.ones(N, bool)
    g_all = gaps(dT, allyes, pay)
    agents = household_policy(dA, pay)
    g_learn = gaps(dT, agents, pay)
    w, k, paid = IM.outcomes(dT, agents, pay)
    w1, k1, paid1 = IM.outcomes(dT, allyes, pay)
    return dict(seed=seed, cell=cell_id, hi=hi,
                obey_homes=sum(x > 1e-7 for x in g_all), obey_gap=max(g_all),
                learned_homes=sum(x > 1e-7 for x in g_learn), learned_gap=max(g_learn),
                refused_states=int(((pi > 0) & ~agents).sum()),
                welfare=w, kWh=k, paid=paid, welfare_allcomply=w1, kWh_allcomply=k1, paid_allcomply=paid1)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(s, c, hi) for hi in (.85, .5) for s in range(96, 108) for c in range(64)]
    with ProcessPoolExecutor(4) as pool:
        cells = list(pool.map(cell_job, jobs, chunksize=8))
    keys = [k for k in cells[0] if k not in ('pi', 'prop_pay', 'truth0_pay')]
    with open(OUT / 'flat_cells.csv', 'w') as f:
        w = csv.DictWriter(f, keys); w.writeheader()
        for r in cells:
            w.writerow({k: r[k] for k in keys})
    summary = {}
    evals = []
    for hi in (.85, .5):
        C = [r for r in cells if r['hi'] == hi]
        s = {}
        for tag in ('T', 'B', 'A'):
            s[f'common_min_{tag}'] = max(r[f'lo_{tag}'] for r in C)
            s[f'common_upper_{tag}'] = min(r[f'up_{tag}'] for r in C)
            s[f'common_min6_{tag}'] = max(r[f'lo6_{tag}'] for r in C)
            s[f'beta_min_{tag}'] = min(r[f'beta_min_{tag}'] for r in C)
            s[f'beta_max_{tag}'] = max(r[f'beta_max_{tag}'] for r in C)
            s[f'region_min_{tag}'] = {seed: max(r[f'lo_{tag}'] for r in C if r['seed'] == seed) for seed in range(96, 108)}
        s['prop_unclipped_range'] = [min(r['prop_unclipped_min'] for r in C), max(r['prop_unclipped_max'] for r in C)]
        summary[str(hi)] = s
        # schemes to evaluate (pay vectors per cell)
        schemes = {
            'flat_common_T': lambda r: np.full(N, s['common_min_T']),
            'flat_common_T+0.01': lambda r: np.full(N, s['common_min_T'] + .01),
            'flat_common_T-0.01': lambda r: np.full(N, s['common_min_T'] - .01),
            'flat_common_B': lambda r: np.full(N, s['common_min_B']),
            'flat_common_B_m6': lambda r: np.full(N, min(55., s['common_min6_B'])),
            'flat_region_T': lambda r: np.full(N, s['region_min_T'][r['seed']]),
            'flat_region_B': lambda r: np.full(N, s['region_min_B'][r['seed']]),
            'flat_cell_T': lambda r: np.full(N, r['lo_T']),
            'flat35': lambda r: np.full(N, 35.), 'flat45': lambda r: np.full(N, 45.),
            'proposed_m6': lambda r: np.array(r['prop_pay']),
            'truth_state_m0': lambda r: np.array(r['truth0_pay']),
        }
        for name, f in schemes.items():
            jobs = [(r['seed'], r['cell'], hi, r['pi'], f(r).tolist()) for r in C]
            with ProcessPoolExecutor(4) as pool:
                for e in pool.map(evaluate, jobs, chunksize=8):
                    e['scheme'] = name
                    evals.append(e)
    with open(OUT / 'flat_evals.csv', 'w') as f:
        w = csv.DictWriter(f, list(evals[0].keys())); w.writeheader(); w.writerows(evals)
    json.dump(summary, open(OUT / 'flat_summary.json', 'w'), indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
