"""Same-information controls with identical five-yen margin and unit-price cap."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
import public_update as pub
from capped_dispatch import models, design, YES, CAP

def region(seed):
    rows = []
    for cell in range(64):
        truth, operator, household = models(seed, cell)
        initial = pub.planner(operator)
        payment = pub.tariff(pub.reduce_model(operator, initial), 5.)
        for mode in ('hold', 'reroute'):
            pi, pay, _ = design(operator, initial, payment, mode, CAP, margin=5.)
            learner = pub.reduce_model(household, pi)
            agents = YES.copy()
            for i in range(4):
                response, _ = pub.best(learner, YES, pay, i)
                agents[pi == i+1] = response[pi == i+1]
            rows.append([mode, *pub.audit(pub.reduce_model(truth, pi), pay, agents)])
    frame = pd.DataFrame(rows, columns='method welfare kWh payout objections max_gain learned learned_gain refused'.split())
    out = frame.groupby('method').agg({c: ('max' if c.endswith('gain') else 'sum') for c in frame.columns[1:]}).reset_index()
    out['seed'] = seed
    return out

if __name__ == '__main__':
    with ProcessPoolExecutor(6) as pool:
        pd.concat(list(pool.map(region, range(144,168)))).to_csv(Path(__file__).with_name('matched.csv'), index=False)
