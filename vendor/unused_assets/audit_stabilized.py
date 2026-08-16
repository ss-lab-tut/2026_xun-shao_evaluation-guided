"""Audit the stabilized v2 (alpha=2.5, beta=0.5) results:
   1) CE-type DevGain on CE+T recommendations, both agents, all 8 seeds (r~ basis).
   2) Deficit D and T_gross of CE+T at eval.
   3) Exact best-response check of the suspicious Ind+T profiles (seed 4 at b=.5,
      seed 3 at b=1.0, W~115 > best pure MPE): expected to be non-equilibrium
      (premature freezing artifact) -> large unilateral deviation gain.
"""
import numpy as np
import toy_ce_transfer as m
from verify_toy import pure_policy_value, best_response_value

m.ENV = "v2"
N_EP = 6000
EPS0, EPSF = 0.30, 0.05
T_H = m.T_HORIZON; G = m.GAMMA
alpha, beta = 2.5, 0.5

def eps_at(ep): return max(EPSF, EPS0 + (ep/(0.7*N_EP))*(EPSF-EPS0))
def lr_of(n): return max(0.005, 1.0/(1.0 + n/50.0))

def train_ce(tables, transfer, tn, rng):
    R1,R2,T1,T2,W,P1 = tables
    Q = [np.zeros((2,2,2)), np.zeros((2,2,2))]; N = np.zeros((2,2,2))
    mu = [np.full((2,2),0.25)]*2
    for ep in range(N_EP):
        if ep % m.MU_RECOMPUTE_EVERY == 0:
            mu = [m.solve_ce(Q[0][s], Q[1][s]) for s in range(2)]
        s, e = 0, eps_at(ep)
        for t in range(T_H):
            if rng.random() < e:
                a1, a2 = int(rng.integers(2)), int(rng.integers(2))
            else:
                a1, a2 = m.sample_joint(mu[s], rng.random())
            r1 = R1[s,a1,a2] + (T1[s,a1,a2] if transfer else 0.0)
            r2 = R2[s,a1,a2] + (T2[s,a1,a2] if transfer else 0.0)
            s2 = 1 if tn[ep % tn.shape[0], t] < P1[s,a1,a2] else 0
            done = (t == T_H-1)
            N[s,a1,a2] += 1; lr = lr_of(N[s,a1,a2])
            v1 = float(np.sum(mu[s2]*Q[0][s2])); v2 = float(np.sum(mu[s2]*Q[1][s2]))
            Q[0][s,a1,a2] += lr*((r1 + (0.0 if done else G*v1)) - Q[0][s,a1,a2])
            Q[1][s,a1,a2] += lr*((r2 + (0.0 if done else G*v2)) - Q[1][s,a1,a2])
            s = s2
    return [m.solve_ce(Q[0][s], Q[1][s]) for s in range(2)]

print(f"=== audit: v2 stabilized, alpha={alpha}, beta={beta} ===")
tb = m.build_tables(alpha, beta)
R1,R2,T1,T2,W,P1 = tb
all_dg = []
for seed in range(1, 9):
    tn = np.random.default_rng([seed, 1]).random((1500, T_H))
    rng = np.random.default_rng([seed, 21, int(alpha*1000), int(beta*1000)])
    mu = train_ce(tb, True, tn, rng)
    # deficit at eval
    ev = np.random.default_rng([seed, 2]).random((m.N_EVAL_EP, T_H))
    ergn = np.random.default_rng([seed, 3])
    Wr, D, Tg = 0.0, 0.0, 0.0
    for ep in range(m.N_EVAL_EP):
        s = 0
        for t in range(T_H):
            a1, a2 = m.sample_joint(mu[s], ergn.random())
            Wr += W[s,a1,a2]; D += T1[s,a1,a2]+T2[s,a1,a2]
            Tg += abs(T1[s,a1,a2])+abs(T2[s,a1,a2])
            s = 1 if ev[ep,t] < P1[s,a1,a2] else 0
    Wr/=m.N_EVAL_EP; D/=m.N_EVAL_EP; Tg/=m.N_EVAL_EP
    dgs = []
    for agent in (0,1):
        atn = np.random.default_rng([seed+5000, 1]).random((1500, T_H))
        aev = np.random.default_rng([seed+5000, 2]).random((m.N_EVAL_EP, T_H))
        argn = np.random.default_rng([seed, 4, agent, int(beta*1000)])
        ergn2 = np.random.default_rng([seed, 5, agent])
        dg = m.audit_ce(mu, tb, agent, atn, aev, argn, ergn2)
        dgs.append(dg); all_dg.append(dg)
    print(f"seed {seed}: W_raw={Wr:6.1f} D={D:5.1f} Tg={Tg:5.1f} "
          f"mu(s=0)={np.round(mu[0].flatten(),2)} DevGain(a0,a1)=({dgs[0]:+.2f},{dgs[1]:+.2f})")
adg = np.array(all_dg)
print(f"\nDevGain over 8 seeds x 2 agents: max={adg.max():+.2f} mean={adg.mean():+.2f} "
      f"(scale: per-episode effective return ~ CE+T welfare + transfers)")

print("\n=== exact deviation check of suspicious Ind+T profiles (premature freezing?) ===")
# seed 4 beta=0.5 and seed 3 beta=1.0 landed at W~115 (> best pure MPE 106.2).
# W~115 is consistent with the pure both-C profile; verify it is NOT an equilibrium.
for b in (0.5, 1.0):
    tbb = m.build_tables(alpha, b)
    polC = (1, 1)  # C in both states
    v1, v2 = pure_policy_value(tbb, polC, polC, True)
    br0 = best_response_value(tbb, polC, 0, True)
    br1 = best_response_value(tbb, polC, 1, True)
    print(f"beta={b}: both-C profile value=({v1[0]:.1f},{v2[0]:.1f}); "
          f"exact unilateral BR values=({br0:.1f},{br1:.1f}); "
          f"deviation gain=({br0-v1[0]:+.1f},{br1-v2[0]:+.1f}) "
          f"-> {'NOT an equilibrium' if max(br0-v1[0], br1-v2[0])>1e-6 else 'equilibrium'}")
