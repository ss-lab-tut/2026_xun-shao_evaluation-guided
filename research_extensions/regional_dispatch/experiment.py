"""Paired 256-home daily DER dispatch with independent household cost learning."""
import argparse
import csv
from pathlib import Path
import numpy as np

N, K = 256, 64
WARM, TRAIN, TEST = 120, 360, 240
ETA, PEAK, NIGHT, WEAR, PAY = .94, 42., 18., 2., 35.
H = np.arange(N)


def days(seed):
    rng = np.random.default_rng(seed)
    capacity = rng.uniform(4, 12, N)
    power = rng.uniform(1.6, 4., N)
    panel = rng.uniform(.3, 5., N)
    base = rng.uniform(.4, 1.4, N)
    group = rng.integers(0, 8, N)
    affinity = rng.integers(0, 2, N)
    high_prob = rng.uniform(.15, .85, (2, N))
    for day in range(WARM + TRAIN + TEST):
        cloudy = rng.integers(2)
        # Overnight restoration to full capacity is feasible in an eight-hour window.
        assert np.all(capacity < 8 * power * ETA)
        soc = capacity.copy()
        for hour in range(7, 18):
            sun = max(0., np.sin(np.pi * (hour-6)/12))
            pv = panel * sun * (.42 if cloudy else .9) * rng.uniform(.75, 1.1, N)
            load = base * (1.8 if hour < 10 or hour >= 16 else .9) * rng.uniform(.65, 1.4, N)
            surplus = pv-load
            soc += np.minimum(capacity-soc, np.clip(surplus, 0, power)*ETA)
            soc -= np.minimum(soc, np.clip(-surplus, 0, power)/ETA)
        # After local service, a one-hour export of 1 kWh must fit the inverter.
        eligible = (soc*ETA >= 1) & (power - np.clip(-surplus, 0, power) >= 1)
        service = soc*ETA
        # Remaining peak-period demand, two possible outcomes known locally ex ante.
        low = base * (1.4 + .5*cloudy)
        high = low + base * 3.2
        demand_high = rng.random(N) < high_prob[cloudy]
        # Equivalent change in bill plus wear for one AC kWh exported now.
        # Remaining load is spread across four hours within the inverter limit.
        high = np.minimum(high, 4*power)
        def marginal_cost(load):
            lost_peak = np.clip(load-(service-1), 0, 1)
            # Lost evening self-supply buys peak electricity. The rest needs
            # extra overnight charging to restore the same next-day SOC.
            return PEAK*lost_peak + NIGHT*(1-lost_peak)/ETA**2 + WEAR
        costs = np.stack((marginal_cost(low), marginal_cost(high)))
        firmware_epoch = (day >= WARM + TRAIN)
        yield (cloudy, eligible, service, costs, high_prob[cloudy], demand_high,
               group, affinity, firmware_epoch, rng.random(8), rng.random(N),
               rng.random(N), rng.random(N), rng.random(N))


def run(seed):
    rows = []
    trace = list(days(seed))
    for scenario in ('stationary','changed_links'):
        for mode in ('physical','calibrated','learning','oracle'):
            counts = np.ones((2,N))*2
            high_counts = np.ones((2,N))
            trials = np.full((2,N), 4.)
            success = trials*.65
            delivered = received = accepted = 0
            conditions = np.zeros(N,int)
            reject_gain = np.zeros(N)
            regular_gain = np.zeros(N)
            action_gain = np.zeros(N)
            for day, data in enumerate(trace):
                c, elig, soc, costs, true_prob, outcome, groups, affinity, epoch, outage, radio, tie, explore, action_draw = data
                preferred = affinity ^ ((groups<4) & (scenario=='changed_links' and epoch))
                up = np.where(c==preferred,.94,.54)
                # A shared outage drops all messages to a neighborhood that day.
                link = (radio<up) & (outage[groups]>.12)
                estimate = high_counts[c]/counts[c]
                personal = PAY - (costs[0]*(1-estimate) + costs[1]*estimate)
                truth = PAY - (costs[0]*(1-true_prob) + costs[1]*true_prob)
                # Household sends its scalar willingness estimate with its
                # morning telemetry. The event-time downlink may subsequently fail.
                willing = personal >= 0
                if mode=='physical':
                    priority = soc
                else:
                    q = up*.88 if mode=='oracle' else success[c]/trials[c]
                    priority = q*willing
                # All methods receive the same kWh, SOC and willingness telemetry.
                # Uniform ties, plus occasional uniform training solicitations.
                score = np.where(elig,priority+tie*1e-8,-np.inf)
                if day<WARM or day%20==0:
                    score = np.where(elig,tie,-np.inf)
                chosen = np.argpartition(score,-K)[-K:]
                req = np.zeros(N,bool)
                req[chosen] = elig[chosen]
                arrived = req & link
                accept = willing.copy()
                if day < WARM+TRAIN:
                    accept = np.where(explore<.10,action_draw<.5,accept)
                active = arrived & accept
                # Home meters reveal gross demand even when they discharge.
                high_counts[c] += outcome
                counts[c] += 1
                if day<WARM+TRAIN or mode=='learning':
                    # Forget older ACKs but retain a common two-count prior.
                    trials[c] = 4. + .97*(trials[c]-4.) + req
                    success[c] = 2.6 + .97*(success[c]-2.6) + arrived
                if day>=WARM+TRAIN:
                    delivered += active.sum()
                    received += arrived.sum()
                    accepted += req.sum()
                    if day%20:
                        regular_gain = np.maximum(regular_gain,np.where(arrived,-truth,0))
                    conditions += arrived
                    reject_gain = np.maximum(reject_gain,np.where(arrived,-truth,0))
                    action_gain = np.maximum(action_gain,np.where(arrived,np.where(accept,-truth,truth),0))
            for i in H:
                rows.append((seed,scenario,mode,i,conditions[i],reject_gain[i],action_gain[i],regular_gain[i],
                             delivered/TEST,received,accepted))
    return rows


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=Path.cwd())
    parser.add_argument('--workers',type=int,default=4)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(args.workers) as pool, (args.out/'households.csv').open('w') as f:
        writer=csv.writer(f)
        writer.writerow('seed scenario mode home arrivals max_gain_refuse max_gain_switch max_gain_refuse_regular kWh_day total_received total_requested'.split())
        for result in pool.map(run,range(12)):
            writer.writerows(result)
