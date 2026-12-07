"""Fixed-rule prerequisite: can one independent learner recover the original compliance boundary?"""
import csv
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/paper1/src"))
import jr_core as core
import jr_sim as sim


def encode(x, z, y, recommendation):
    return 8*x + 4*z + 2*y + recommendation


def observe(y, z, mechanism, rng):
    rec = mechanism.select(y, rng)
    return np.where(z[:, None] == 1, rec, 0)


def main():
    env = core.Env(8, 4, .05, .10)
    pi = np.full(4, .5)
    residual, allocation = core.realizability_lp(env, pi, return_r=True)
    lottery = core.construct(env, allocation)
    assert residual < 1e-9 and core.check_mechanism(env, lottery)[0]
    assert np.allclose(core.induced_pi(env, lottery), pi)
    mechanism = sim.Mechanism(env, lottery)
    oracle = core.evaluate(env, pi)
    binding_group = 0 if oracle["binding"][0] == "L" else 1
    owner = 0 if binding_group == 0 else env.nL
    gains = oracle["L" if binding_group == 0 else "H"]["gains"]
    support = np.array([encode(*key) for key in gains])
    reps = 32
    idx = np.arange(reps)
    rng = np.random.default_rng(210079)
    x = np.zeros((reps, env.N), dtype=int)
    z = np.zeros(reps, dtype=int)
    y = sim.draw_y(env,reps,rng)
    rec = observe(y,z,mechanism,rng)
    transitions = np.zeros((reps,16,2,16))
    rewards = np.zeros((reps,16,2))
    for _ in range(15000):
        st = encode(x[:,owner],z,y[:,owner],rec[:,owner])
        actions = rec.copy()
        a = rng.integers(0,2,size=reps)
        actions[:,owner] = a
        rewards[idx,st,a] += sim.step_rewards(env,x,z,actions)[:,owner]
        x = sim.next_x(x,y,actions)
        z = sim.next_z(env,z,rng)
        y = sim.draw_y(env,reps,rng)
        rec = observe(y,z,mechanism,rng)
        nxt = encode(x[:,owner],z,y[:,owner],rec[:,owner])
        transitions[idx,st,a,nxt] += 1
    counts = transitions.sum(axis=3)
    assert (counts[:,support,:]>0).all()
    denom = np.maximum(counts,1)
    kernel = transitions/denom[:,:,:,None]
    rows = []
    for offset in (-.20,.20):
        fine = oracle['p'] + offset
        immediate = rewards/denom - fine*(np.arange(16)[:,None]%2 != np.arange(2))
        v = np.zeros((reps,16))
        for _ in range(1000):
            q = immediate + core.G*np.einsum('nsaj,nj->nsa',kernel,v)
            new = q.max(axis=2)
            if np.max(np.abs(v-new)) < 1e-10:
                break
            v = new
        follows = (q[:,support,:].argmax(axis=2) == support%2).all(axis=1)
        rows.append((env.N,env.k,oracle['W'],oracle['p'],fine,offset,reps,int(follows.sum())))
    writer = csv.writer(sys.stdout)
    writer.writerow('N k W p_star fine offset replicas all_supported_states_obey'.split())
    writer.writerows(rows)


if __name__ == '__main__':
    main()
