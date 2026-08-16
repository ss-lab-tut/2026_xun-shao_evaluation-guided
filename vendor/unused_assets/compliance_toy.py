"""Compliance-transfer toy on v2 chicken family, alpha=2.5.
   Mechanism: recommendation-dependent transfer, pure penalty form (b=0):
       tau_i = 0 if a_i == rec_i else -p   (per deviating step)
   On-path (all comply): D = 0, T_gross = 0 by construction.
   Selector: utilitarian CE LP with penalty-slackened incentive constraints:
       sum_{a_-i} mu(a)[Q_i(s,a) - Q_i(s,a_i',a_-i) + p] >= 0.
   Pre-registered success criterion (fixed before running):
       exists p in sweep with mean W_raw(CE+CT) >= 111.7 (= CE+RI beta=0.5 mean),
       max found DevGain <= 5% of effective per-episode return,
       and sign consistency W_CT > W_CE in >= 7/8 seeds.
   Exact companion: CE-VI with slackened LP + exact finite-horizon (T=20)
   backward-induction deviation value -> exact minimal enforcement threshold.
"""
import numpy as np
from scipy.optimize import linprog
import toy_ce_transfer as m
from verify_toy import raw_welfare_of_mu

m.ENV = "v2"
ALPHA = 2.5
T_H = m.T_HORIZON; G = m.GAMMA
N_EP = 6000; EPS0, EPSF = 0.30, 0.05
P_SWEEP = [0.0, 0.25, 0.5, 1.0, 2.0, 4.0]

def eps_at(ep): return max(EPSF, EPS0 + (ep/(0.7*N_EP))*(EPSF-EPS0))
def lr_of(n): return max(0.005, 1.0/(1.0 + n/50.0))

def solve_ce_p(Q1s, Q2s, p):
    c = -(Q1s + Q2s).flatten()
    A_ub = []
    for a1 in range(2):
        row = np.zeros(4)
        for a2 in range(2):
            row[a1*2+a2] = Q1s[a1,a2] - Q1s[1-a1,a2] + p
        A_ub.append(-row)
    for a2 in range(2):
        row = np.zeros(4)
        for a1 in range(2):
            row[a1*2+a2] = Q2s[a1,a2] - Q2s[a1,1-a2] + p
        A_ub.append(-row)
    res = linprog(c, A_ub=np.array(A_ub), b_ub=np.zeros(4),
                  A_eq=np.ones((1,4)), b_eq=np.array([1.0]),
                  bounds=[(0,1)]*4, method="highs")
    if res.success:
        mu = np.clip(res.x, 0, None); return (mu/mu.sum()).reshape(2,2)
    return np.full((2,2), 0.25)

# ---------------- exact analysis ----------------
def exact_ce_vi_p(tables, p, sweeps=300):
    R1,R2,T1,T2,W,P1 = tables
    Q1 = np.zeros((2,2,2)); Q2 = np.zeros((2,2,2))
    for it in range(sweeps):
        mu = [solve_ce_p(Q1[s], Q2[s], p) for s in range(2)]
        V1 = np.array([float(np.sum(mu[s]*Q1[s])) for s in range(2)])
        V2 = np.array([float(np.sum(mu[s]*Q2[s])) for s in range(2)])
        nQ1 = np.zeros_like(Q1); nQ2 = np.zeros_like(Q2)
        for s in range(2):
            for a1 in range(2):
                for a2 in range(2):
                    ev1 = P1[s,a1,a2]*V1[1] + (1-P1[s,a1,a2])*V1[0]
                    ev2 = P1[s,a1,a2]*V2[1] + (1-P1[s,a1,a2])*V2[0]
                    nQ1[s,a1,a2] = R1[s,a1,a2] + G*ev1
                    nQ2[s,a1,a2] = R2[s,a1,a2] + G*ev2
        Q1, Q2 = nQ1, nQ2
    mu = [solve_ce_p(Q1[s], Q2[s], p) for s in range(2)]
    return mu

def exact_devgain(mu, tables, p, agent):
    """Exact finite-horizon (T_H, undiscounted to match reporting) deviation value
       by backward induction. Deviator sees (s, rec) each step; opponent complies.
       Follow value computed under same horizon. Returns BR - follow."""
    R1,R2,T1,T2,W,P1 = tables
    R = (R1, R2)[agent]
    # V_br[t][s]: value-to-go for deviator; V_f[t][s] for complier
    V_br = np.zeros((T_H+1, 2)); V_f = np.zeros((T_H+1, 2))
    for t in range(T_H-1, -1, -1):
        for s in range(2):
            vb, vf = 0.0, 0.0
            for j1 in range(2):
                for j2 in range(2):
                    pr = mu[s][j1,j2]
                    if pr < 1e-15: continue
                    rec = (j1, j2)[agent]; a_opp = (j1, j2)[1-agent]
                    # follow
                    a1, a2 = (rec, a_opp) if agent == 0 else (a_opp, rec)
                    vf += pr*(R[s,a1,a2] + (P1[s,a1,a2]*V_f[t+1,1] + (1-P1[s,a1,a2])*V_f[t+1,0]))
                    # best response given rec (opponent action distribution is conditional,
                    # but we know the realized joint sample; deviator only sees rec ->
                    # must average over opponent action conditional on rec)
            # recompute correctly: deviator conditions on rec only
            vb = 0.0
            for rec in range(2):
                pr_rec = mu[s].sum(axis=1-agent)[rec]
                if pr_rec < 1e-15: continue
                best = -1e18
                for a_me in range(2):
                    val = 0.0
                    for a_opp in range(2):
                        pr_o = (mu[s][rec, a_opp] if agent == 0 else mu[s][a_opp, rec]) / pr_rec
                        if pr_o < 1e-15: continue
                        a1, a2 = (a_me, a_opp) if agent == 0 else (a_opp, a_me)
                        pen = 0.0 if a_me == rec else -p
                        val += pr_o*(R[s,a1,a2] + pen +
                                     (P1[s,a1,a2]*V_br[t+1,1] + (1-P1[s,a1,a2])*V_br[t+1,0]))
                    best = max(best, val)
                vb += pr_rec*best
            V_br[t,s] = vb; V_f[t,s] = vf
    return V_br[0,0] - V_f[0,0]

# ---------------- learning ----------------
def train_ce_ct(tables, p, tn, rng):
    """Identical to stabilized CE trainer; penalties never fire on-path
       (device exploration = recommendation), so Q^ is comply-world; the
       penalty enters via the slackened LP."""
    R1,R2,T1,T2,W,P1 = tables
    Q = [np.zeros((2,2,2)), np.zeros((2,2,2))]; N = np.zeros((2,2,2))
    mu = [np.full((2,2),0.25)]*2
    for ep in range(N_EP):
        if ep % m.MU_RECOMPUTE_EVERY == 0:
            mu = [solve_ce_p(Q[0][s], Q[1][s], p) for s in range(2)]
        s, e = 0, eps_at(ep)
        for t in range(T_H):
            if rng.random() < e:
                a1, a2 = int(rng.integers(2)), int(rng.integers(2))
            else:
                a1, a2 = m.sample_joint(mu[s], rng.random())
            s2 = 1 if tn[ep % tn.shape[0], t] < P1[s,a1,a2] else 0
            done = (t == T_H-1)
            N[s,a1,a2] += 1; lr = lr_of(N[s,a1,a2])
            v1 = float(np.sum(mu[s2]*Q[0][s2])); v2 = float(np.sum(mu[s2]*Q[1][s2]))
            Q[0][s,a1,a2] += lr*((R1[s,a1,a2] + (0.0 if done else G*v1)) - Q[0][s,a1,a2])
            Q[1][s,a1,a2] += lr*((R2[s,a1,a2] + (0.0 if done else G*v2)) - Q[1][s,a1,a2])
            s = s2
    return [solve_ce_p(Q[0][s], Q[1][s], p) for s in range(2)]

def eval_mu(mu, tables, seed):
    R1,R2,T1,T2,W,P1 = tables
    ev = np.random.default_rng([seed, 2]).random((m.N_EVAL_EP, T_H))
    ergn = np.random.default_rng([seed, 3])
    ws = []
    for ep in range(m.N_EVAL_EP):
        s, w = 0, 0.0
        for t in range(T_H):
            a1, a2 = m.sample_joint(mu[s], ergn.random())
            w += W[s,a1,a2]
            s = 1 if ev[ep,t] < P1[s,a1,a2] else 0
        ws.append(w)
    return float(np.mean(ws))

def audit_ct(mu, tables, p, agent, tn, evn, rng, ergn):
    """Learned CE-type audit with penalty-aware effective reward."""
    R1,R2,T1,T2,W,P1 = tables
    R = (R1, R2)[agent]
    Qbr = np.zeros((2,2,2)); marg = [mu[s].sum(axis=1-agent) for s in range(2)]
    for ep in range(1500):
        s, e = 0, max(0.02, 0.3 - ep/1500*0.28)
        for t in range(T_H):
            j1, j2 = m.sample_joint(mu[s], rng.random())
            rec = (j1, j2)[agent]; a_opp = (j1, j2)[1-agent]
            a_me = int(rng.integers(2)) if rng.random() < e else int(np.argmax(Qbr[s,rec]))
            a1, a2 = (a_me, a_opp) if agent == 0 else (a_opp, a_me)
            r_eff = R[s,a1,a2] + (0.0 if a_me == rec else -p)
            s2 = 1 if tn[ep % tn.shape[0], t] < P1[s,a1,a2] else 0
            done = (t == T_H-1)
            v2 = float(sum(marg[s2][rp]*np.max(Qbr[s2,rp]) for rp in range(2)))
            Qbr[s,rec,a_me] += 0.1*((r_eff + (0.0 if done else G*v2)) - Qbr[s,rec,a_me])
            s = s2
    def rollout(use_br):
        rets = []
        for ep in range(m.N_EVAL_EP):
            s, g = 0, 0.0
            for t in range(T_H):
                j1, j2 = m.sample_joint(mu[s], ergn.random())
                rec = (j1, j2)[agent]; a_opp = (j1, j2)[1-agent]
                a_me = int(np.argmax(Qbr[s,rec])) if use_br else rec
                a1, a2 = (a_me, a_opp) if agent == 0 else (a_opp, a_me)
                g += R[s,a1,a2] + (0.0 if a_me == rec else -p)
                s = 1 if evn[ep % evn.shape[0], t] < P1[s,a1,a2] else 0
            rets.append(g)
        return float(np.mean(rets))
    return rollout(True) - rollout(False)

if __name__ == "__main__":
    tb = m.build_tables(ALPHA, 0.0)  # no RI transfer; compliance handled in LP/audit
    print(f"=== exact analysis: v2, alpha={ALPHA}, pure-penalty compliance transfer ===")
    print(f"{'p':>5} {'W_raw(exact CE-VI)':>19} {'mu(s=0)':>26} {'exact DevGain(a0,a1)':>22}")
    for p in P_SWEEP:
        mu = exact_ce_vi_p(tb, p)
        w = raw_welfare_of_mu(tb, mu)
        dg = [exact_devgain(mu, tb, p, a) for a in (0,1)]
        print(f"{p:>5.2f} {w:>19.1f} {np.round(mu[0].flatten(),2)!s:>26} "
              f"({dg[0]:+7.2f},{dg[1]:+7.2f})")

    print(f"\n=== stabilized learning, 8 paired seeds ===")
    print("reference: CE+RI beta=0.5 mean W_raw = 111.7 (stabilized run); CE mean = 106.0")
    print(f"{'p':>5} {'W_raw mean+/-sd':>16} {'W_CT>W_CE':>10} {'maxDevGain':>11} {'meanDevGain':>12}")
    for p in P_SWEEP[1:]:
        ws, dgs, wins = [], [], 0
        for seed in range(1, 9):
            tn = np.random.default_rng([seed, 1]).random((1500, T_H))
            rng = np.random.default_rng([seed, 31, int(p*1000)])
            mu = train_ce_ct(tb, p, tn, rng)
            w = eval_mu(mu, tb, seed); ws.append(w)
            # per-seed CE baseline (p=0) for sign test
            rng0 = np.random.default_rng([seed, 31, 0])
            mu0 = train_ce_ct(tb, 0.0, tn, rng0)
            w0 = eval_mu(mu0, tb, seed)
            wins += w > w0
            for agent in (0,1):
                atn = np.random.default_rng([seed+5000, 1]).random((1500, T_H))
                aev = np.random.default_rng([seed+5000, 2]).random((m.N_EVAL_EP, T_H))
                dg = audit_ct(mu, tb, p, agent,
                              atn, aev,
                              np.random.default_rng([seed, 32, agent, int(p*1000)]),
                              np.random.default_rng([seed, 33, agent]))
                dgs.append(dg)
        ws = np.array(ws); dgs = np.array(dgs)
        print(f"{p:>5.2f} {ws.mean():>9.1f}+/-{ws.std():>4.1f} {wins:>8}/8 "
              f"{dgs.max():>+11.2f} {dgs.mean():>+12.2f}")
