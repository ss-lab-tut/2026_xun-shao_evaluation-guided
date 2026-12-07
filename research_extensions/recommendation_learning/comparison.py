"""Two-home, exactly-one-slot experiment on Paper 1's canonical model."""
import csv
from itertools import product
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'research_extensions/paper1_strengthening/src'))
import design_v3
import jr_core as J
import jr_sim as sim
from pilot import encode


def designs():
    env = J.Env(2, 1, .05, .10)
    anchor = np.full(4, .5)
    fine = J.evaluate(env, anchor)['p'] + .2
    residual, allocation = J.realizability_lp(env, anchor, return_r=True)
    assert residual < 1e-9
    method = design_v3.method3_v3(env, fine, anchor, keep_mech=True)
    assert method['status'] == 'ok' and method['method'] == 'M3'
    lots = [method['_mech'], J.construct(env, allocation)]
    for lot in lots:
        assert J.check_mechanism(env, lot)[0]
        assert J.evaluate(env, J.induced_pi(env, lot))['p'] <= fine
    return env, fine, lots


def train(env, fine, lots, mode, repeats=32, steps=24000):
    """Each replica has independent tables; all modes consume the same weather draws."""
    weather, lottery, exploration, operator = [np.random.default_rng(s) for s in (831,832,833,834)]
    samplers = [sim.Mechanism(env, lot) for lot in lots]
    x = np.zeros((repeats,2),int)
    z = np.zeros(repeats,int)
    index = np.arange(repeats)
    agents = np.arange(2)
    book = (index[:,None],agents[None,:])
    visit = np.zeros((repeats,2,16,2))
    reward_sum = np.zeros_like(visit)
    trans = np.zeros((*visit.shape,16))
    policy = np.zeros((repeats,2,16),int)
    arm = np.zeros(repeats,int)
    returns = np.zeros((repeats,2))
    rounds = np.zeros_like(returns)
    total = np.zeros(repeats)
    for t in range(steps+1):
        if t%100 == 0:
            if t:
                rounds[index,arm] += 1
                returns[index,arm] += block_reward/100
            # Same tie convention in every replica. Force initial coverage of both choices.
            scores = returns/np.maximum(rounds,1)
            if t<steps and mode=='joint':
                arm = np.where(operator.random(repeats)<.18,operator.integers(0,2,repeats),scores.argmax(1))
                if t<200:
                    arm.fill(t//100)
            block_reward = np.zeros(repeats)
        y = sim.draw_y(env,repeats,weather)
        # Sampling both menus keeps the random-number consumption matched across modes.
        menus = np.stack([m.select(y,lottery) for m in samplers])
        rec = menus[arm,index]*(z[:,None]==1)
        state = encode(x,z[:,None],y,rec)
        if t:
            np.add.at(trans,(*book,old_state,old_actions,state),1)
        if t and t%200 == 0:
            denom = np.maximum(1,visit)
            prob = trans/denom[...,None]
            mean = reward_sum/denom
            value = np.zeros_like(policy,dtype=float)
            for _ in range(180):
                q = mean+J.G*np.einsum('rhiaj,rhj->rhia',prob,value)
                value = q.max(axis=-1)
            policy = q.argmax(axis=-1)
        if t==steps:
            break
        greedy = policy[(*book,state)]
        eps = .12
        a = np.where(exploration.random(x.shape)<eps,exploration.integers(0,2,x.shape),greedy)
        base = sim.step_rewards(env,x,z,a)
        private = base-fine*(a!=rec)
        np.add.at(visit,(*book,state,a),1)
        np.add.at(reward_sum,(*book,state,a),private)
        block_reward += base.sum(1)
        total += base.sum(1)
        old_state,old_actions = state,a
        x = sim.next_x(x,y,a)
        z = sim.next_z(env,z,weather)
    frozen = scores.argmax(1) if mode=='joint' else np.zeros(repeats,int)
    return frozen,policy,total/steps


STATES=list(product(range(2),repeat=3)) # (x_L,x_H,z)
EVENTS=list(product(range(2),repeat=2))


def events(env,lot):
    """Exact exogenous and recommendation events; one owner per group."""
    result=[]
    for x0,x1,z in STATES:
        batch=[]
        for y0,y1 in EVENTS:
            py=np.prod([env.py[i] if y else 1-env.py[i] for i,y in enumerate((y0,y1))])
            draws=[(1,(0,0))] if not z else [
                (weight,(int(counts[y0]),int(counts[2+y1]))) for weight,counts in lot[y0,y1]]
            for weight,rec in draws:
                obs=np.array([encode(x0,z,y0,rec[0]),encode(x1,z,y1,rec[1])])
                outcomes={}
                for acts in EVENTS:
                    a=np.array([acts])
                    nx=sim.next_x(np.array([[x0,x1]]),np.array([[y0,y1]]),a)[0]
                    next_indices=[STATES.index((*nx,j)) for j in (0,1)]
                    gross=sim.step_rewards(env,np.array([[x0,x1]]),np.array([z]),a)[0]
                    outcomes[acts]=(gross,next_indices)
                batch.append((py*weight,np.array(rec),obs,outcomes))
        assert abs(sum(b[0] for b in batch)-1)<1e-9
        result.append(batch)
    return result


def kernel(env,fine,ev,policy):
    P=np.zeros((8,8));R=np.zeros((8,3))
    for s,batch in enumerate(ev):
        for p,rec,obs,outcomes in batch:
            a=policy[np.arange(2),obs]
            gross,nx=outcomes[tuple(a)]
            P[s,nx]+=p*env.pz[STATES[s][2]]
            R[s,:2]+=p*(gross-fine*(a!=rec))
            R[s,2]+=p*gross.sum()
    return P,R


def audit(env,fine,ev,policy):
    P,R=kernel(env,fine,ev,policy)
    V=np.linalg.solve(np.eye(8)-J.G*P,R)
    # Unconditional gain from changing only the current action, conditional on own
    # information under the frozen-policy discounted occupancy, then reverting.
    mu=np.zeros(8);mu[:2]=J.S.PZ_STAT
    occ=np.linalg.solve((np.eye(8)-J.G*P).T,(1-J.G)*mu)
    mass=np.zeros((2,16));gain=np.zeros_like(mass)
    obey=0.
    for s,batch in enumerate(ev):
        for p,rec,obs,outcomes in batch:
            a=policy[np.arange(2),obs]
            weight=occ[s]*p
            obey+=weight*np.mean(a==rec)
            for i in (0,1):
                vals=[]
                for b in (a[i],1-a[i]):
                    changed=a.copy();changed[i]=b
                    gross,nx=outcomes[tuple(changed)]
                    vals.append(gross[i]-fine*(b!=rec[i])+J.G*(env.pz[STATES[s][2]]@V[nx,i]))
                mass[i,obs[i]]+=weight
                gain[i,obs[i]]+=weight*(vals[1]-vals[0])
    conditional=np.divide(gain,mass,out=np.zeros_like(gain),where=mass>1e-12)
    return (1-J.G)*mu@V[:,2],obey,max(0.,conditional.max())


def main():
    env,fine,lots=designs()
    ev=[events(env,m) for m in lots]
    exact=[J.evaluate(env,J.induced_pi(env,m)) for m in lots]
    names=['Method3','flat_marginals']
    compliance=np.tile(np.arange(16)%2,(2,1))
    for i in range(2):
        w,o,g=audit(env,fine,ev[i],compliance)
        assert abs(o-1)<1e-8 and g<1e-8
        P,R=kernel(env,fine,ev[i],compliance)
        mat=(P.T-np.eye(8)).copy();mat[-1]=1
        stationary=np.linalg.solve(mat,np.r_[np.zeros(7),1])
        assert abs(stationary@R[:,2]-exact[i]['W'])<1e-8
    w,o,g=audit(env,fine,ev[0],compliance)
    rows=[['reference',0,names[0],fine,exact[0]['p'],exact[0]['W'],w,o,g,'']]
    for mode in ('fixed','joint'):
        arms,policies,training=train(env,fine,lots,mode)
        for j,(a,policy) in enumerate(zip(arms,policies)):
            w,o,g=audit(env,fine,ev[a],policy)
            rows.append([mode,j,names[a],fine,exact[a]['p'],exact[a]['W'],w,o,g,training[j]])
    writer=csv.writer(sys.stdout)
    writer.writerow('mode replica menu fine design_p_star design_stationary_W frozen_discounted_W obedience max_conditional_one_step_gain training_mean_W'.split())
    writer.writerows(rows)


if __name__=='__main__':
    main()
