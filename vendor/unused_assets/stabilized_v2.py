"""Stabilized re-run of v2 at alpha=2.5 (exact analysis predicts:
   Ind ~ 106.2, Ind+T ~ 106.2, CE ~ 111.0, CE+T ~ 112.5/113.5/114.5 for beta=.25/.5/1
   -> interaction +3.5 ... +8.3, existing and convergent in exact CE-VI).
   Changes vs original trainer are variance-reduction only (not hypothesis-directed):
   - per-(s,a) visit-count learning-rate decay instead of constant 0.15
   - epsilon floor 0.05 (keeps off-recommendation cells estimated)
   - 6000 training episodes
   Everything else (mu cache period, LP, transfer, eval, pairing) identical."""
import numpy as np
import toy_ce_transfer as m

m.ENV = "v2"
N_EP = 6000
EPS0, EPSF = 0.30, 0.05
T_H = m.T_HORIZON; G = m.GAMMA

def eps_at(ep): return max(EPSF, EPS0 + (ep/(0.7*N_EP))*(EPSF-EPS0))
def lr_of(n): return max(0.005, 1.0/(1.0 + n/50.0))

def train_indep(tables, transfer, tn, rng):
    R1,R2,T1,T2,W,P1 = tables
    Q = [np.zeros((2,2)), np.zeros((2,2))]; N = [np.zeros((2,2)), np.zeros((2,2))]
    for ep in range(N_EP):
        s, e = 0, eps_at(ep)
        for t in range(T_H):
            a = [int(rng.integers(2)) if rng.random() < e else int(np.argmax(Q[i][s])) for i in range(2)]
            r = [R1[s,a[0],a[1]] + (T1[s,a[0],a[1]] if transfer else 0.0),
                 R2[s,a[0],a[1]] + (T2[s,a[0],a[1]] if transfer else 0.0)]
            s2 = 1 if tn[ep % tn.shape[0], t] < P1[s,a[0],a[1]] else 0
            done = (t == T_H-1)
            for i in range(2):
                N[i][s,a[i]] += 1
                tgt = r[i] + (0.0 if done else G*np.max(Q[i][s2]))
                Q[i][s,a[i]] += lr_of(N[i][s,a[i]])*(tgt - Q[i][s,a[i]])
            s = s2
    return Q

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
    mu = [m.solve_ce(Q[0][s], Q[1][s]) for s in range(2)]
    return Q, mu

def evaluate(kind, pol, tables, seed):
    R1,R2,T1,T2,W,P1 = tables
    ev = np.random.default_rng([seed, 2]).random((m.N_EVAL_EP, T_H))
    ergn = np.random.default_rng([seed, 3])
    ws = []
    for ep in range(m.N_EVAL_EP):
        s, w = 0, 0.0
        for t in range(T_H):
            if kind == "ind":
                a1, a2 = int(np.argmax(pol[0][s])), int(np.argmax(pol[1][s]))
            else:
                a1, a2 = m.sample_joint(pol[s], ergn.random())
            w += W[s,a1,a2]
            s = 1 if ev[ep,t] < P1[s,a1,a2] else 0
        ws.append(w)
    return float(np.mean(ws))

alpha = 2.5
print(f"v2 stabilized learning, alpha={alpha}, {N_EP} episodes, 8 paired seeds")
print("exact predictions: Ind/Ind+T ~106.2 | CE ~111.0 | CE+T ~112.5/.5b 113.5/1b 114.5")
for beta in (0.5, 1.0):
    rows = []
    for seed in range(1, 9):
        tn = np.random.default_rng([seed, 1]).random((1500, T_H))  # env noise stream reused cyclically
        tb0 = m.build_tables(alpha, 0.0); tbb = m.build_tables(alpha, beta)
        r = {}
        rng = lambda aid: np.random.default_rng([seed, aid, int(alpha*1000), int(beta*1000)])
        q = train_indep(tb0, False, tn, rng(10)); r["ind"]   = evaluate("ind", q, tb0, seed)
        q = train_indep(tbb, True,  tn, rng(11)); r["ind_t"] = evaluate("ind", q, tbb, seed)
        _, mu = train_ce(tb0, False, tn, rng(20)); r["ce"]    = evaluate("ce", mu, tb0, seed)
        _, mu = train_ce(tbb, True,  tn, rng(21)); r["ce_t"]  = evaluate("ce", mu, tbb, seed)
        d = r["ce_t"] - r["ce"]; i = d - (r["ind_t"] - r["ind"])
        rows.append((seed, r["ind"], r["ind_t"], r["ce"], r["ce_t"], d, i))
    print(f"\nbeta={beta}")
    print(f"{'seed':>4} {'Ind':>7} {'Ind+T':>7} {'CE':>7} {'CE+T':>7} {'Delta':>8} {'I':>8}")
    npos = 0
    for (seed, a, b, c, dd, d, i) in rows:
        npos += (d > 0 and i > 0)
        print(f"{seed:>4} {a:>7.1f} {b:>7.1f} {c:>7.1f} {dd:>7.1f} {d:>+8.1f} {i:>+8.1f}")
    arr = np.array([(x[5], x[6]) for x in rows])
    print(f"mean Delta={arr[:,0].mean():+.1f}, mean I={arr[:,1].mean():+.1f}, "
          f"both>0 in {npos}/8 seeds")
