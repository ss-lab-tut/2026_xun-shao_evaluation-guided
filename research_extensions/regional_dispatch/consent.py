"""Paired consent and communication ablations. Run alongside experiment.py."""
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from experiment import N, K, PAY, TEST, TRAIN, WARM, days

MODES = ('original', 'probe_day', 'point', 'certified', 'certified_fixed')


def operate(trace, seed, scenario, mode):
    totals = dict(messages=0, probes=0, requests=0, arrivals=0, delivered=0,
                  unfavorable=0)
    seen = np.zeros(N, bool)
    hurt = seen.copy()
    max_gain = 0.
    high = np.ones((2, N))
    count = np.full(2, 2)
    attempts = np.full((2, N), 4.)
    acks = np.full((2, N), 2.6)
    for day, event in enumerate(trace):
        c, eligible, _, cost, true_p, outcome, group, affinity, epoch, outage, radio, tie, explore, draw = event
        evaluating = day >= WARM + TRAIN
        preferred = affinity ^ ((group < 4) & (scenario == 'changed_links' and epoch))
        link = (radio < np.where(c == preferred, .94, .54)) & (outage[group] > .12)
        estimate = high[c]/count[c]
        willing = cost[0]*(1-estimate) + cost[1]*estimate <= PAY
        gate = willing
        guarded = evaluating and mode in ('point', 'certified', 'certified_fixed')
        if guarded and mode != 'point':
            # Union over all homes, both contexts and all possible sample counts.
            n = count[c]-2
            bound = min(1., np.sqrt(np.log(2*N*(WARM+TRAIN+TEST)/.05)/(2*n)))
            upper = np.minimum(1., (high[c]-1)/n + bound)
            gate = cost[0] + upper*(cost[1]-cost[0]) <= PAY
        q = acks[c]/attempts[c]
        priority = q*(gate if guarded else willing)
        if day < WARM or day%20 == 0:
            priority = tie
        scores = np.where(eligible, priority+tie*1e-8, -np.inf)
        chosen = np.argpartition(scores,-K)[-K:]
        msg = np.zeros(N,bool)
        msg[chosen] = eligible[chosen]
        request = msg.copy()
        if evaluating and mode == 'probe_day' and day%20 == 0:
            request[:] = False
        if guarded:
            request &= gate
        arrived = request & link
        accept = willing if evaluating else np.where(explore < .10, draw < .5, willing)
        active = arrived & accept
        if evaluating:
            # True conditional demand law is used only by the auditor.
            gain = cost[0]*(1-true_p) + cost[1]*true_p - PAY
            bad = arrived & (gain > 1e-9)
            seen |= arrived
            hurt |= bad
            max_gain = max(max_gain, gain[bad].max(initial=0.))
            for key, mask in [('messages',msg), ('probes',msg & ~request),
                              ('requests',request), ('arrivals',arrived),
                              ('delivered',active), ('unfavorable',bad)]:
                totals[key] += mask.sum()
        high[c] += outcome
        count[c] += 1
        if not evaluating or mode != 'certified_fixed':
            attempts[c] = 4 + .97*(attempts[c]-4) + msg
            acks[c] = 2.6 + .97*(acks[c]-2.6) + (msg & link)
    assert totals['requests']+totals['probes']==totals['messages']<=K*TEST
    assert totals['delivered']<=totals['arrivals']<=totals['requests']
    return dict(seed=seed,scenario=scenario,mode=mode,**totals,seen=seen.sum(),
                hurt=hurt.sum(),max_gain=max_gain,kWh=totals['delivered']/TEST,
                yen=PAY*totals['delivered']/TEST)


def replicate(seed):
    trace = list(days(seed))
    return [operate(trace,seed,s,m) for s in ('stationary','changed_links') for m in MODES]


if __name__ == '__main__':
    with ProcessPoolExecutor(4) as pool:
        rows = [r for group in pool.map(replicate,range(24)) for r in group]
    with Path(__file__).with_name('consent_results.csv').open('w') as f:
        writer = csv.DictWriter(f,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
