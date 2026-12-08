"""Joint welfare dispatch and contextual deviation audit; see WELFARE.md."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import csv
import numpy as np
from experiment import N, K, WARM, TRAIN, TEST, days

MODES = ('volume', 'welfare', 'certified', 'frozen', 'known')


def rank(mask, score, k):
    candidates = np.flatnonzero(mask)
    order = np.argsort(-score[candidates], kind='stable')
    return candidates[order[:k]]


def simulate(trace, seed, scenario, mode):
    n = np.zeros(2,int)
    positive = np.zeros((2,N))
    observations = np.full((2,N),4.)
    responses = np.full((2,N),2.6)
    upper_regret = np.zeros(N)
    training_regret = np.zeros(N)
    hurts = np.zeros(N,bool)
    served = np.zeros(N,bool)
    optimal = expected = realized = paid = energy = invitations = 0.
    check_days = len(trace)
    values = np.random.default_rng([9124, seed]).choice([28.,35.],size=check_days)
    for day, (c, elig, _, cost, prob, outcome, group, affinity, epoch, outage,
              radio, tie, explore, draw) in enumerate(trace):
        evaluation = day>=WARM+TRAIN
        value = values[day]
        preferred = affinity ^ ((group<4) & (scenario=='change' and epoch))
        up = np.where(c==preferred,.94,.54)
        link = (radio<up) & (outage[group]>.12)
        q = .88*up
        spread = cost[1]-cost[0]
        truth = value-(cost[0]+prob*spread)
        estimate = (positive[c]+1)/(n[c]+2)
        pred = value-(cost[0]+estimate*spread)
        follows = pred>=0
        safe = follows.copy()
        if mode in ('certified','frozen'):
            high = np.ones(N)
            if n[c]:
                radius = np.sqrt(np.log(2*N*check_days/.05)/(2*n[c]))
                high = np.minimum(1,positive[c]/n[c]+radius)
            safe &= cost[0]+high*spread<=value
        if mode=='known':
            safe = truth>=0
            follows = safe
        qhat = responses[c]/observations[c]
        score = qhat*np.maximum(pred,0)
        if mode=='volume':
            score = qhat
        if mode=='known':
            score = q*truth
        eligible = elig & safe
        # Two messages reserved for random discovery; selected targets may
        # supply only if the household eligibility rule permits an offer.
        k = K if mode=='known' else K-2
        chosen = rank(eligible,score+tie*1e-12,k)
        msg = np.zeros(N,bool)
        msg[chosen] = True
        if mode!='known':
            extra = rank(elig & ~msg,tie, K-len(chosen))
            msg[extra] = True
        offer = msg & eligible
        obey = follows if evaluation else np.where(explore<.10,draw<.5,follows)
        actual = offer & link & obey
        if not evaluation:
            # Integrate the private exploration draw (uniform random with probability .10).
            acceptance = .9*follows + .05
            training_regret += q*offer*(np.maximum(truth,0)-acceptance*truth)
        if evaluation:
            best = rank(elig & (truth>0),q*truth,K)
            bound = (q*truth)[best].sum()
            achieved = (q*truth*offer*obey).sum()
            assert achieved<=bound+1e-8 and msg.sum()<=K
            optimal += bound
            expected += achieved
            realized += (actual*(value-cost[outcome.astype(int),np.arange(N)])).sum()
            paid += actual.sum()*value
            energy += actual.sum()
            invitations += (offer & link).sum()
            served |= offer & link
            hurts |= offer & link & (truth < -1e-9)
            # Integrate over possible delivery even for offers that got lost.
            upper_regret += q*offer*np.maximum(np.where(obey,-truth,truth),0)
        n[c] += 1
        positive[c] += outcome
        if not evaluation or mode!='frozen':
            observations[c] = 4+.97*(observations[c]-4)+msg
            responses[c] = 2.6+.97*(responses[c]-2.6)+(msg & link)
    return dict(seed=seed,scenario=scenario,mode=mode,expected=expected/TEST,
                optimum=optimal/TEST,realized=realized/TEST,kWh=energy/TEST,
                payout=paid/TEST,max_regret_bound=upper_regret.max()/TEST,
                train_bound=training_regret.max()/(WARM+TRAIN),
                full_bound=(training_regret+upper_regret).max()/check_days,
                harmed=hurts.sum(),reached=served.sum(),receipts=invitations)


def replicate(seed):
    trace=list(days(seed))
    return [simulate(trace,seed,s,m) for s in ('stable','change') for m in MODES]


if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=[r for batch in pool.map(replicate,range(24,48)) for r in batch]
    with Path(__file__).with_name('welfare_results.csv').open('w') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
