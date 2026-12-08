"""Compare joint and independent activations after a common 64-message shortlist."""
from concurrent.futures import ProcessPoolExecutor
import csv
from pathlib import Path
import numpy as np
from experiment import days, N, K, WARM, TRAIN, TEST

PRICE, EXCESS, MC = 35.,8.,96
METHODS = ('joint','iid_matched','iid_tuned','deterministic')


def benefit(delivered, demand):
    return PRICE*delivered-(PRICE-EXCESS)*np.maximum(delivered-demand,0)


def simulate(seed):
    trace=list(days(seed))
    rows=[]
    for change in (False,True):
        for adaptive in (False,True):
            rng=np.random.default_rng([seed,773])
            high=np.zeros((2,N))
            counts=np.zeros(2,int)
            ack=np.full((2,N),2.6)
            attempts=np.full((2,N),4.)
            sums={}
            for day,(c,eligible,_,cost,truep,outcome,group,affinity,epoch,outage,
                     radio,tie,unused,draw) in enumerate(trace):
                eval_day=day>=WARM+TRAIN
                q=ack[c]/attempts[c]
                n=counts[c]
                p=(high[c]+1)/(n+2)
                upper=np.ones(N) if not n else np.minimum(1,high[c]/n+np.sqrt(np.log(2*N*len(trace)/.05)/(2*n)))
                spread=cost[1]-cost[0]
                pred=cost[0]+p*spread
                safe=eligible & (cost[0]+upper*spread<=PRICE) & (pred<=PRICE)
                rank=np.argsort(-(q*(PRICE-pred)+tie*1e-9))
                chosen=rank[safe[rank]][:K]
                # Fill unused communication slots with diagnostic messages.
                probes=np.setdiff1d(np.flatnonzero(eligible),chosen)
                probes=probes[np.argsort(tie[probes])[:K-len(chosen)]]
                contacted=np.r_[chosen,probes]
                if day<WARM:
                    contacted=np.flatnonzero(eligible)
                    contacted=contacted[np.argsort(tie[contacted])[:K]]
                up=np.where(c==(affinity ^ ((group<4)&(change and epoch))),.94,.54)
                link=(radio<up)&(outage[group]>.12)
                if eval_day:
                    L=len(chosen)
                    # Separate random streams for design worlds and the live ballot.
                    order=np.argsort(rng.random((MC,L)),axis=1)
                    alive=rng.random((MC,8))>.12
                    links=(rng.random((MC,L))<np.minimum(1,q[chosen]/.88)) & alive[:,group[chosen]]
                    gross=links*pred[chosen]
                    def prefixes(arr):
                        return np.pad(np.cumsum(arr,axis=1),((0,0),(1,0)))
                    ys=prefixes(np.take_along_axis(links,order,1))
                    cs=prefixes(np.take_along_axis(gross,order,1))
                    yd,cd=prefixes(links),prefixes(gross)
                    # For independent Bernoulli(p), count is Binomial(L,p)
                    # and the active subset given count is uniform.
                    grid=np.arange(L+1)/max(L,1)
                    from scipy.stats import binom
                    weights=binom.pmf(np.arange(L+1)[None,:],L,grid[:,None])
                    live_order=rng.permutation(L)
                    live_coin=rng.random(L)
                    for demand in (12,24,40,64):
                        curve=(benefit(ys,demand)-cs).mean(axis=0)
                        m=int(curve.argmax())
                        independent=int((weights@curve).argmax())
                        deterministic=int((benefit(yd,demand)-cd).mean(axis=0).argmax())
                        for method,ids in (
                            ('joint',live_order[:m]),
                            ('iid_matched',np.flatnonzero(live_coin<grid[m])),
                            ('iid_tuned',np.flatnonzero(live_coin<grid[independent])),
                            ('deterministic',np.arange(deterministic))):
                            homes=chosen[ids]
                            delivered=homes[link[homes]]
                            quantity=len(delivered)
                            bill=cost[outcome[delivered].astype(int),delivered].sum()
                            gain=(cost[0]+truep*spread-PRICE)[delivered]
                            stats=sums.setdefault((demand,method),[np.zeros(6),np.zeros(N,bool)])
                            stats[0]+=np.array([benefit(quantity,demand)-bill,quantity,max(0,quantity-demand),len(ids),len(contacted),PRICE*quantity])
                            stats[1][delivered[gain>1e-9]]=True
                high[c]+=outcome
                counts[c]+=1
                if adaptive or not eval_day:
                    attempts[c]=4+.97*(attempts[c]-4)
                    ack[c]=2.6+.97*(ack[c]-2.6)
                    attempts[c,contacted]+=1
                    ack[c,contacted]+=link[contacted]
            for (d,method),(values,hurt) in sums.items():
                rows.append([seed,change,adaptive,d,method,*(values/TEST),hurt.sum()])
    return rows

if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool, Path(__file__).with_name('correlation_results.csv').open('w') as f:
        writer=csv.writer(f)
        writer.writerow('seed change adaptive demand method welfare kWh excess activations messages payout hurt'.split())
        for batch in pool.map(simulate,range(48,72)):
            writer.writerows(batch)
