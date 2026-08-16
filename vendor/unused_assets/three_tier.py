"""Three-tier analysis of enforcement strength p, relative to exact p* = 2.0
(v2 chicken, alpha=2.5, gamma=0.95, everything discounted infinite-horizon).

Tier 1  exact:            penalty-slackened utilitarian CE-VI -> mu_exact(p)
                          W_exact(p) = exact discounted raw welfare
                          DevGain_exact(p) = max(0, p*(mu_exact) - p)
Tier 2  oracle mediator:  mu fixed to mu_exact(p); BOTH agents learn
                          Q_i(s, rec_i, a_i) under r_i + penalty
                          -> compliance rate, W of induced play (exact eval)
                          plus one-sided learned BR audit -> DevGain_oracle
Tier 3  learned mediator: CE policy iteration -> mu_learned(p)
                          W_learned(p) (exact eval of learned mu)
                          DevGain via learned BR audit
                          p*_needed(mu_learned): true minimal enforcement the
                          learned distribution requires -> is it IC at this p?

Reported gaps:
  implementability gap = W_exact(p) - W_learned(p)
  incentive gap        = DevGain_learned(p) - DevGain_exact(p)
"""
import numpy as np, time
import toy_ce_transfer as m
from compliance_toy import solve_ce_p
from min_enforcement import policy_eval, min_enforcement, disc_welfare

m.ENV = "v2"
ALPHA = 2.5; G = 0.95; T_H = m.T_HORIZON
P_STAR = 2.0
REL = [0.5, 0.75, 0.9, 1.0, 1.1, 1.5, 2.0]
SEEDS = list(range(1, 9))
tb = m.build_tables(ALPHA, 0.0)
R1, R2, _, _, W, P1 = tb

# ---------------- Tier 1: exact ----------------
def exact_selector(p, sweeps=400):
    Q1 = np.zeros((2,2,2)); Q2 = np.zeros((2,2,2))
    for _ in range(sweeps):
        mu = [solve_ce_p(Q1[s], Q2[s], p) for s in range(2)]
        V1 = np.array([float(np.sum(mu[s]*Q1[s])) for s in range(2)])
        V2 = np.array([float(np.sum(mu[s]*Q2[s])) for s in range(2)])
        for s in range(2):
            for a1 in range(2):
                for a2 in range(2):
                    ev1 = P1[s,a1,a2]*V1[1] + (1-P1[s,a1,a2])*V1[0]
                    ev2 = P1[s,a1,a2]*V2[1] + (1-P1[s,a1,a2])*V2[0]
                    Q1[s,a1,a2] = R1[s,a1,a2] + G*ev1
                    Q2[s,a1,a2] = R2[s,a1,a2] + G*ev2
    return [solve_ce_p(Q1[s], Q2[s], p) for s in range(2)]

# ---------------- Tier 2: oracle mediator, both agents learn ----------------
def oracle_learn(mu, p, seed, n_ep=4000, eps0=0.25, epsf=0.03):
    """Both agents learn Q_i(s, rec_i, a_i) under r_i + penalty; mediator broadcasts mu."""
    rng = np.random.default_rng([seed, 71, int(p*1000)])
    tn = np.random.default_rng([seed, 1]).random((1500, T_H))
    Q = [np.zeros((2,2,2)), np.zeros((2,2,2))]   # (s, rec_i, a_i)
    N = [np.zeros((2,2,2)), np.zeros((2,2,2))]
    marg = [[mu[s].sum(axis=1-i) for s in range(2)] for i in (0,1)]
    for ep in range(n_ep):
        e = max(epsf, eps0 + (ep/(0.7*n_ep))*(epsf-eps0))
        s = 0
        for t in range(T_H):
            j1, j2 = m.sample_joint(mu[s], rng.random())
            rec = (j1, j2)
            a = []
            for i in (0,1):
                a.append(int(rng.integers(2)) if rng.random() < e
                         else int(np.argmax(Q[i][s, rec[i]])))
            a1, a2 = a
            s2 = 1 if tn[ep % 1500, t] < P1[s,a1,a2] else 0
            for i in (0,1):
                r_raw = (R1, R2)[i][s,a1,a2]
                pen = 0.0 if a[i] == rec[i] else -p
                N[i][s, rec[i], a[i]] += 1
                lr = max(0.005, 1.0/(1.0 + N[i][s, rec[i], a[i]]/50.0))
                # continuation: expectation over next recommendation
                v = float(sum(marg[i][s2][rp]*np.max(Q[i][s2, rp]) for rp in range(2)))
                tgt = r_raw + pen + G*v
                Q[i][s, rec[i], a[i]] += lr*(tgt - Q[i][s, rec[i], a[i]])
            s = s2
    # induced behavior: deterministic a_i = argmax Q_i(s, rec_i)
    beh = []
    comply = 0.0
    for s in range(2):
        M = np.zeros((2,2))
        for r1 in range(2):
            for r2 in range(2):
                pr = mu[s][r1, r2]
                if pr < 1e-15: continue
                b1 = int(np.argmax(Q[0][s, r1])); b2 = int(np.argmax(Q[1][s, r2]))
                M[b1, b2] += pr
                if b1 == r1 and b2 == r2: comply += pr
        beh.append(M)
    return beh, comply/2.0   # comply averaged over the two states (uniform weight)

# ---------------- Tier 3: learned mediator (CE policy iteration) ----------------
def learned_selector(p, seed, rounds=3, epr=4000, eps=0.15):
    tn = np.random.default_rng([seed,1]).random((1500, T_H))
    rng = np.random.default_rng([seed, 81, int(p*1000)])
    mu = [np.full((2,2),0.25)]*2
    mus = []
    for rd in range(rounds):
        Q = [np.zeros((2,2,2)), np.zeros((2,2,2))]; N = np.zeros((2,2,2))
        for ep in range(epr):
            s = 0
            for t in range(T_H):
                if rng.random() < eps:
                    a1, a2 = int(rng.integers(2)), int(rng.integers(2))
                else:
                    a1, a2 = m.sample_joint(mu[s], rng.random())
                s2 = 1 if tn[ep % 1500, t] < P1[s,a1,a2] else 0
                N[s,a1,a2] += 1; lr = max(0.005, 1.0/(1.0 + N[s,a1,a2]/50.0))
                v1 = float(np.sum(mu[s2]*Q[0][s2])); v2 = float(np.sum(mu[s2]*Q[1][s2]))
                Q[0][s,a1,a2] += lr*((R1[s,a1,a2] + G*v1) - Q[0][s,a1,a2])
                Q[1][s,a1,a2] += lr*((R2[s,a1,a2] + G*v2) - Q[1][s,a1,a2])
                s = s2
        mu = [solve_ce_p(Q[0][s], Q[1][s], p) for s in range(2)]
        mus.append([x.copy() for x in mu])
    # selector instability: mean L1 change of mu across the last two rounds
    inst = float(np.mean([np.abs(mus[-1][s]-mus[-2][s]).sum() for s in range(2)])) if rounds >= 2 else 0.0
    return mu, inst

# ---------------- learned one-sided BR audit (penalty-aware) ----------------
def learned_audit(mu, p, agent, seed, n_ep=3000):
    rng = np.random.default_rng([seed, 91, agent, int(p*1000)])
    tn = np.random.default_rng([seed+5000, 1]).random((1500, T_H))
    R = (R1, R2)[agent]
    Q = np.zeros((2,2,2)); N = np.zeros((2,2,2))
    marg = [mu[s].sum(axis=1-agent) for s in range(2)]
    for ep in range(n_ep):
        e = max(0.03, 0.25 - ep/n_ep*0.22)
        s = 0
        for t in range(T_H):
            j1, j2 = m.sample_joint(mu[s], rng.random())
            rec = (j1, j2)[agent]; a_opp = (j1, j2)[1-agent]
            a_me = int(rng.integers(2)) if rng.random() < e else int(np.argmax(Q[s, rec]))
            a1, a2 = (a_me, a_opp) if agent == 0 else (a_opp, a_me)
            s2 = 1 if tn[ep % 1500, t] < P1[s,a1,a2] else 0
            N[s,rec,a_me] += 1; lr = max(0.005, 1.0/(1.0 + N[s,rec,a_me]/50.0))
            v = float(sum(marg[s2][rp]*np.max(Q[s2,rp]) for rp in range(2)))
            Q[s,rec,a_me] += lr*((R[s,a1,a2] + (0.0 if a_me==rec else -p) + G*v) - Q[s,rec,a_me])
            s = s2
    # exact discounted value of (learned deviator vs complying opponent) minus complying value
    def value_of(dev):
        A = np.eye(2); b = np.zeros(2)
        for s in range(2):
            for r1 in range(2):
                for r2 in range(2):
                    pr = mu[s][r1,r2]
                    if pr < 1e-15: continue
                    rec = (r1,r2)[agent]; a_opp = (r1,r2)[1-agent]
                    a_me = int(np.argmax(Q[s,rec])) if dev else rec
                    a1, a2 = (a_me, a_opp) if agent == 0 else (a_opp, a_me)
                    b[s] += pr*(R[s,a1,a2] + (0.0 if a_me == rec else -p))
                    A[s,1] -= pr*G*P1[s,a1,a2]
                    A[s,0] -= pr*G*(1-P1[s,a1,a2])
        return float(np.linalg.solve(A, b)[0])
    return value_of(True) - value_of(False)

if __name__ == "__main__":
    t0 = time.time()
    print(f"=== three-tier enforcement analysis, p* = {P_STAR} (exact), v2 chicken alpha={ALPHA} ===")
    print("all welfare = exact discounted raw welfare of the realized distribution\n")
    print(f"{'p/p*':>5} {'p':>5} | {'T1 W_exact':>10} {'DG_ex':>6} | "
          f"{'T2 W_orac':>9} {'comply':>7} {'DG_orac':>8} | "
          f"{'T3 W_learn':>10} {'DG_learn':>8} {'p*need':>7} {'instab':>7} {'ok/8':>5}")
    for rel in REL:
        p = rel*P_STAR
        mu_e = exact_selector(p)
        W_ex = disc_welfare(tb, mu_e)
        pstar_e, _ = min_enforcement(tb, mu_e)
        DG_ex = max(0.0, pstar_e - p)

        # Tier 2
        W_or, comp, DG_or = [], [], []
        for seed in SEEDS:
            beh, c = oracle_learn(mu_e, p, seed)
            W_or.append(disc_welfare(tb, beh)); comp.append(c)
            DG_or.append(max(learned_audit(mu_e, p, 0, seed),
                             learned_audit(mu_e, p, 1, seed)))
        # Tier 3
        W_le, DG_le, need, inst, ok = [], [], [], [], 0
        for seed in SEEDS:
            mu_l, ins = learned_selector(p, seed)
            w = disc_welfare(tb, mu_l); W_le.append(w); inst.append(ins)
            pn, _ = min_enforcement(tb, mu_l); need.append(pn)
            DG_le.append(max(learned_audit(mu_l, p, 0, seed),
                             learned_audit(mu_l, p, 1, seed)))
            ok += (w > 110.98 + 0.5) and (pn <= p + 1e-9)   # welfare above unenforced CE AND IC at this p
        print(f"{rel:>5.2f} {p:>5.2f} | {W_ex:>10.2f} {DG_ex:>6.2f} | "
              f"{np.mean(W_or):>9.2f} {np.mean(comp):>7.2f} {np.mean(DG_or):>+8.2f} | "
              f"{np.mean(W_le):>10.2f} {np.mean(DG_le):>+8.2f} {np.mean(need):>7.2f} "
              f"{np.mean(inst):>7.3f} {ok:>4}/8   ({time.time()-t0:.0f}s)")

    print("\nreference: unenforced CE W=110.98 | pure Nash W=106.20 | exact optimum W=116.20")
    print("ok/8 criterion (fixed): W(mu_learned) > 111.48 AND p*_needed(mu_learned) <= p")
