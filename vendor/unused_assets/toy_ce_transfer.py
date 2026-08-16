"""
Toy experiment (frozen spec):
  Tabular 2-agent congestion Markov game.
  Arms: Independent, Independent+T, CE, CE+T, Centralized (reference).
  utilitarian CE selector (LP, scipy linprog).
  Transfer: recommendation-independent marginal contribution
      tau_i = beta * [ W(s,a) - W(s, a_{-i}, null_i) ],
      null_i = counterfactual-only (agent i absent: no utility, no congestion load).
  alpha: 3 levels calibrated from coarse grid (W_ind/W_cent ~ 0.8/0.5/0.2 targets).
  beta: {0.25, 0.5, 1.0}.
  Paired seeds: identical env transition noise stream across arms per seed.
  Learning on effective reward r~ = r + tau (for +T arms); LP on Q^ learned from r~.
  Two ledgers: r and tau logged separately (W_raw, D, T_gross computable).
  Eval: final policy frozen, common procedure for all runs (incl. unstable ones).
  Audit (CE-type): best responder observes (s, rec_i), opponent follows its
  recommendation component; BR optimizes r~ including transfer rule.
  Toy judgment: sign consistency of Delta_k = W_CET - W_CE and
  I_k = Delta_k - (W_IndT - W_Ind) at mid-conflict alpha.

Environment:
  2 agents, actions {0: resource A, 1: resource B}
  u_A = 4 (s=0, healthy) / 2 (s=1, degraded), u_B = 1
  congestion: both on A -> each pays alpha; both on B -> each pays 0.2
  transition: P(s'=1) = 0.8 if both on A else 0.1
  episode horizon T=20, start s=0, gamma=0.95
"""

import numpy as np
from scipy.optimize import linprog
import csv, sys, time

T_HORIZON = 20
GAMMA = 0.95
N_TRAIN_EP = 1500
N_EVAL_EP = 300
LR = 0.15
EPS_START, EPS_END = 0.30, 0.02
EPS_FRAC = 0.7          # fraction of training over which eps decays
MU_RECOMPUTE_EVERY = 10 # episodes (frozen cache period)
TAIL_WINDOW = 200       # episodes for training-stability variance

U_A = (4.0, 2.0)  # by state s
U_B = 1.0
C_B = 0.2

ENV = "v1"  # "v1": resource congestion; "v2": chicken family (optimum requires correlation)

def build_tables_v2(alpha, beta):
    """Chicken family. Actions {0: D dare, 1: C yield}. Stage payoffs (s=0):
       (C,C)=(3,3) sum 6 [optimum, NOT Nash]; (D,C)=(5,0.5) sum 5.5; (D,D)=(-alpha,-alpha).
       s=1 'aftermath' state: all payoffs -1. P(s'=1)=0.8 iff (D,D), else 0.1.
       Same transfer family: tau_i = beta*(W - solo(a_j)); solo: D alone=5, C alone=3.
       For beta<=1, (C,C) never becomes Nash of the modified game (needs beta>=4),
       but crash taxation relaxes CE incentive constraints -> correlated support of
       (C,C) expands with beta. Precondition 'optimum strictly correlated' holds."""
    pay = {  # (a1,a2) with 0=D,1=C -> (r1, r2) at s=0
        (0,0): (-alpha, -alpha),
        (0,1): (5.0, 0.5),
        (1,0): (0.5, 5.0),
        (1,1): (3.0, 3.0),
    }
    solo = {0: 5.0, 1: 3.0}
    R1 = np.zeros((2,2,2)); R2 = np.zeros((2,2,2))
    W  = np.zeros((2,2,2)); T1 = np.zeros((2,2,2)); T2 = np.zeros((2,2,2))
    P1 = np.zeros((2,2,2))
    for s in range(2):
        off = 0.0 if s == 0 else -1.0
        for a1 in range(2):
            for a2 in range(2):
                r1 = pay[(a1,a2)][0] + off; r2 = pay[(a1,a2)][1] + off
                R1[s,a1,a2], R2[s,a1,a2] = r1, r2
                W[s,a1,a2] = r1 + r2
                T1[s,a1,a2] = beta * (W[s,a1,a2] - (solo[a2] + off))
                T2[s,a1,a2] = beta * (W[s,a1,a2] - (solo[a1] + off))
                P1[s,a1,a2] = 0.8 if (a1 == 0 and a2 == 0) else 0.1
    return R1, R2, T1, T2, W, P1

def build_tables(alpha, beta):
    """R1,R2 raw rewards; T1,T2 transfers; W raw welfare; P1 prob(s'=1). Shape (2,2,2)=(s,a1,a2)."""
    if ENV == "v2":
        return build_tables_v2(alpha, beta)
    R1 = np.zeros((2,2,2)); R2 = np.zeros((2,2,2))
    W  = np.zeros((2,2,2)); T1 = np.zeros((2,2,2)); T2 = np.zeros((2,2,2))
    P1 = np.zeros((2,2,2))
    for s in range(2):
        def util(ai, aj):
            if ai == 0:
                return U_A[s] - (alpha if aj == 0 else 0.0)
            return U_B - (C_B if aj == 1 else 0.0)
        def solo(a):  # welfare with only one agent present (no congestion)
            return U_A[s] if a == 0 else U_B
        for a1 in range(2):
            for a2 in range(2):
                r1, r2 = util(a1, a2), util(a2, a1)
                R1[s,a1,a2], R2[s,a1,a2] = r1, r2
                W[s,a1,a2] = r1 + r2
                T1[s,a1,a2] = beta * (W[s,a1,a2] - solo(a2))
                T2[s,a1,a2] = beta * (W[s,a1,a2] - solo(a1))
                P1[s,a1,a2] = 0.8 if (a1 == 0 and a2 == 0) else 0.1
    return R1, R2, T1, T2, W, P1

# ---------------- utilitarian CE via LP ----------------
LP_FALLBACKS = 0
def solve_ce(Q1s, Q2s):
    """Q1s,Q2s: (2,2) payoff matrices at one state. Returns mu (2,2), utilitarian CE."""
    global LP_FALLBACKS
    c = -(Q1s + Q2s).flatten()  # maximize sum
    A_ub = []
    for a1 in range(2):         # player 1 incentive constraints
        a1p = 1 - a1
        row = np.zeros(4)
        for a2 in range(2):
            row[a1*2 + a2] = Q1s[a1,a2] - Q1s[a1p,a2]
        A_ub.append(-row)       # want row·mu >= 0
    for a2 in range(2):         # player 2
        a2p = 1 - a2
        row = np.zeros(4)
        for a1 in range(2):
            row[a1*2 + a2] = Q2s[a1,a2] - Q2s[a1,a2p]
        A_ub.append(-row)
    res = linprog(c, A_ub=np.array(A_ub), b_ub=np.zeros(4),
                  A_eq=np.ones((1,4)), b_eq=np.array([1.0]),
                  bounds=[(0,1)]*4, method="highs")
    if res.success:
        mu = np.clip(res.x, 0, None); mu = mu / mu.sum()
        return mu.reshape(2,2)
    LP_FALLBACKS += 1
    return np.full((2,2), 0.25)

def sample_joint(mu, u):
    """Sample joint action from mu (2,2) using uniform u."""
    flat = mu.flatten(); cs = np.cumsum(flat)
    idx = int(np.searchsorted(cs, u * cs[-1], side="right"))
    idx = min(idx, 3)
    return idx // 2, idx % 2

def eps_at(ep):
    frac = min(1.0, ep / (EPS_FRAC * N_TRAIN_EP))
    return EPS_START + frac * (EPS_END - EPS_START)

# ---------------- training loops ----------------
def train_independent(tables, transfer, train_noise, rng):
    R1,R2,T1,T2,W,P1 = tables
    Q1 = np.zeros((2,2)); Q2 = np.zeros((2,2))
    tail = []
    for ep in range(N_TRAIN_EP):
        s = 0; eps = eps_at(ep); ep_w = 0.0
        for t in range(T_HORIZON):
            a1 = rng.integers(2) if rng.random() < eps else int(np.argmax(Q1[s]))
            a2 = rng.integers(2) if rng.random() < eps else int(np.argmax(Q2[s]))
            r1 = R1[s,a1,a2] + (T1[s,a1,a2] if transfer else 0.0)
            r2 = R2[s,a1,a2] + (T2[s,a1,a2] if transfer else 0.0)
            ep_w += W[s,a1,a2]
            s2 = 1 if train_noise[ep,t] < P1[s,a1,a2] else 0
            done = (t == T_HORIZON-1)
            tgt1 = r1 + (0.0 if done else GAMMA*np.max(Q1[s2]))
            tgt2 = r2 + (0.0 if done else GAMMA*np.max(Q2[s2]))
            Q1[s,a1] += LR*(tgt1 - Q1[s,a1]); Q2[s,a2] += LR*(tgt2 - Q2[s,a2])
            s = s2
        if ep >= N_TRAIN_EP - TAIL_WINDOW: tail.append(ep_w)
    return (Q1, Q2), float(np.var(tail))

def train_ce(tables, transfer, train_noise, rng):
    R1,R2,T1,T2,W,P1 = tables
    Q1 = np.zeros((2,2,2)); Q2 = np.zeros((2,2,2))
    mu = [np.full((2,2),0.25), np.full((2,2),0.25)]
    tail = []
    for ep in range(N_TRAIN_EP):
        if ep % MU_RECOMPUTE_EVERY == 0:
            mu = [solve_ce(Q1[s], Q2[s]) for s in range(2)]
        s = 0; eps = eps_at(ep); ep_w = 0.0
        for t in range(T_HORIZON):
            if rng.random() < eps:
                a1, a2 = int(rng.integers(2)), int(rng.integers(2))
            else:
                a1, a2 = sample_joint(mu[s], rng.random())
            r1 = R1[s,a1,a2] + (T1[s,a1,a2] if transfer else 0.0)
            r2 = R2[s,a1,a2] + (T2[s,a1,a2] if transfer else 0.0)
            ep_w += W[s,a1,a2]
            s2 = 1 if train_noise[ep,t] < P1[s,a1,a2] else 0
            done = (t == T_HORIZON-1)
            v1 = float(np.sum(mu[s2]*Q1[s2])); v2 = float(np.sum(mu[s2]*Q2[s2]))
            tgt1 = r1 + (0.0 if done else GAMMA*v1)
            tgt2 = r2 + (0.0 if done else GAMMA*v2)
            Q1[s,a1,a2] += LR*(tgt1 - Q1[s,a1,a2]); Q2[s,a1,a2] += LR*(tgt2 - Q2[s,a1,a2])
            s = s2
        if ep >= N_TRAIN_EP - TAIL_WINDOW: tail.append(ep_w)
    mu = [solve_ce(Q1[s], Q2[s]) for s in range(2)]  # final recompute before freeze
    return (Q1, Q2, mu), float(np.var(tail))

def train_centralized(tables, train_noise, rng):
    R1,R2,T1,T2,W,P1 = tables
    Qc = np.zeros((2,2,2))
    tail = []
    for ep in range(N_TRAIN_EP):
        s = 0; eps = eps_at(ep); ep_w = 0.0
        for t in range(T_HORIZON):
            if rng.random() < eps:
                a1, a2 = int(rng.integers(2)), int(rng.integers(2))
            else:
                flat = int(np.argmax(Qc[s])); a1, a2 = flat//2, flat%2
            ep_w += W[s,a1,a2]
            s2 = 1 if train_noise[ep,t] < P1[s,a1,a2] else 0
            done = (t == T_HORIZON-1)
            tgt = W[s,a1,a2] + (0.0 if done else GAMMA*np.max(Qc[s2]))
            Qc[s,a1,a2] += LR*(tgt - Qc[s,a1,a2])
            s = s2
        if ep >= N_TRAIN_EP - TAIL_WINDOW: tail.append(ep_w)
    return Qc, float(np.var(tail))

# ---------------- common evaluation ----------------
def evaluate(policy_kind, policy, tables, eval_noise, eval_rng):
    """Common frozen-policy evaluation for all arms. Returns per-episode means of
    W_raw, D=sum tau, T_gross=sum|tau|, and per-agent raw and effective returns."""
    R1,R2,T1,T2,W,P1 = tables
    w_raws, Ds, Tgs = [], [], []
    for ep in range(N_EVAL_EP):
        s = 0; w = 0.0; d = 0.0; tg = 0.0
        for t in range(T_HORIZON):
            if policy_kind == "indep":
                Q1, Q2 = policy
                a1, a2 = int(np.argmax(Q1[s])), int(np.argmax(Q2[s]))
            elif policy_kind == "ce":
                mu = policy[2]
                a1, a2 = sample_joint(mu[s], eval_rng.random())
            else:  # centralized
                flat = int(np.argmax(policy[s])); a1, a2 = flat//2, flat%2
            w  += W[s,a1,a2]
            d  += T1[s,a1,a2] + T2[s,a1,a2]
            tg += abs(T1[s,a1,a2]) + abs(T2[s,a1,a2])
            s = 1 if eval_noise[ep,t] < P1[s,a1,a2] else 0
        w_raws.append(w); Ds.append(d); Tgs.append(tg)
    return float(np.mean(w_raws)), float(np.mean(Ds)), float(np.mean(Tgs))

# ---------------- CE-type deviation audit ----------------
def audit_ce(mu, tables, agent, train_noise, eval_noise, rng, eval_rng):
    """Best responder for `agent` observes (s, rec_i); opponent follows its own
    recommendation component. BR optimizes effective reward r~ (transfer rule
    applied to actually played actions). Returns DevGain (per-episode, r~ basis)."""
    R1,R2,T1,T2,W,P1 = tables
    R  = (R1, R2)[agent];  TAU = (T1, T2)[agent]
    Qbr = np.zeros((2,2,2))   # (s, rec_i, own action)
    marg = [mu[s].sum(axis=1-agent) for s in range(2)]  # P(rec_i | s)
    for ep in range(N_TRAIN_EP):
        s = 0; eps = eps_at(ep)
        for t in range(T_HORIZON):
            j1, j2 = sample_joint(mu[s], rng.random())
            rec = (j1, j2)[agent]; a_opp = (j1, j2)[1-agent]
            a_me = int(rng.integers(2)) if rng.random() < eps else int(np.argmax(Qbr[s,rec]))
            a1, a2 = (a_me, a_opp) if agent == 0 else (a_opp, a_me)
            r_eff = R[s,a1,a2] + TAU[s,a1,a2]
            s2 = 1 if train_noise[ep,t] < P1[s,a1,a2] else 0
            done = (t == T_HORIZON-1)
            v2 = float(sum(marg[s2][rp]*np.max(Qbr[s2,rp]) for rp in range(2)))
            tgt = r_eff + (0.0 if done else GAMMA*v2)
            Qbr[s,rec,a_me] += LR*(tgt - Qbr[s,rec,a_me])
            s = s2
    def rollout(use_br):
        rets = []
        for ep in range(N_EVAL_EP):
            s = 0; g = 0.0
            for t in range(T_HORIZON):
                j1, j2 = sample_joint(mu[s], eval_rng.random())
                rec = (j1, j2)[agent]; a_opp = (j1, j2)[1-agent]
                a_me = int(np.argmax(Qbr[s,rec])) if use_br else rec
                a1, a2 = (a_me, a_opp) if agent == 0 else (a_opp, a_me)
                g += R[s,a1,a2] + TAU[s,a1,a2]
                s = 1 if eval_noise[ep,t] < P1[s,a1,a2] else 0
            rets.append(g)
        return float(np.mean(rets))
    return rollout(True) - rollout(False)

# ---------------- run orchestration ----------------
def noise_streams(seed):
    tr = np.random.default_rng([seed, 1]).random((N_TRAIN_EP, T_HORIZON))
    ev = np.random.default_rng([seed, 2]).random((N_EVAL_EP, T_HORIZON))
    return tr, ev

def run_arm(arm, alpha, beta, seed):
    tables = build_tables(alpha, beta)
    tr_noise, ev_noise = noise_streams(seed)
    ARM_IDS = {"ind": 10, "ind_t": 11, "ce": 20, "ce_t": 21, "cent": 30}
    rng  = np.random.default_rng([seed, ARM_IDS[arm], int(alpha*1000), int(beta*1000)])
    ergn = np.random.default_rng([seed, 3])
    if arm in ("ind", "ind_t"):
        pol, tail_var = train_independent(tables, arm == "ind_t", tr_noise, rng)
        w, D, Tg = evaluate("indep", pol, tables, ev_noise, ergn)
        return dict(W=w, D=D, Tg=Tg, tail_var=tail_var, pol=pol, tables=tables)
    if arm in ("ce", "ce_t"):
        pol, tail_var = train_ce(tables, arm == "ce_t", tr_noise, rng)
        w, D, Tg = evaluate("ce", pol, tables, ev_noise, ergn)
        return dict(W=w, D=D, Tg=Tg, tail_var=tail_var, pol=pol, tables=tables)
    pol, tail_var = train_centralized(tables, tr_noise, rng)
    w, D, Tg = evaluate("cent", pol, tables, ev_noise, ergn)
    return dict(W=w, D=D, Tg=Tg, tail_var=tail_var, pol=pol, tables=tables)

def calibrate(alphas, seeds):
    print("=== alpha calibration (coarse grid; data NOT reused in main analysis) ===")
    print(f"{'alpha':>6} {'W_ind':>8} {'W_cent':>8} {'ratio':>7}")
    rows = []
    for a in alphas:
        wi = np.mean([run_arm("ind",  a, 0.0, s)["W"] for s in seeds])
        wc = np.mean([run_arm("cent", a, 0.0, s)["W"] for s in seeds])
        ratio = wi/wc if abs(wc) > 1e-9 else float("nan")
        rows.append((a, wi, wc, ratio))
        print(f"{a:>6.2f} {wi:>8.1f} {wc:>8.1f} {ratio:>7.3f}")
    picks = {}
    for label, tgt in (("low", 0.8), ("mid", 0.5), ("high", 0.2)):
        picks[label] = min(rows, key=lambda r: abs(r[3]-tgt))
    return rows, picks

def main():
    global ENV
    if len(sys.argv) > 1: ENV = sys.argv[1]
    print(f"### environment: {ENV} ###")
    t0 = time.time()
    CAL_SEEDS  = [101, 102, 103]           # calibration only, excluded from main
    MAIN_SEEDS = list(range(1, 9))          # 8 paired seeds
    BETAS = [0.25, 0.5, 1.0]

    grid = [0.5,1.0,1.5,2.0,2.5,3.0,3.5,4.0,4.5,5.0] if ENV=="v1" else [0.5,1.0,1.5,2.0,2.5,3.0,4.0,5.0,6.0,8.0]
    cal_rows, picks = calibrate(grid, CAL_SEEDS)
    a_low, a_mid, a_high = picks["low"][0], picks["mid"][0], picks["high"][0]
    print(f"\npicked alpha: low={a_low} (ratio {picks['low'][3]:.2f}), "
          f"mid={a_mid} (ratio {picks['mid'][3]:.2f}), "
          f"high={a_high} (ratio {picks['high'][3]:.2f})\n")

    results = []   # rows: alpha_label, alpha, beta, arm, seed, W, D, Tg, tail_var
    audits  = []   # rows: alpha_label, beta, seed, agent, devgain, J_follow_scale
    for label, alpha in (("low",a_low), ("mid",a_mid), ("high",a_high)):
        for seed in MAIN_SEEDS:
            for arm in ("ind", "ce", "cent"):
                r = run_arm(arm, alpha, 0.0, seed)
                results.append((label, alpha, 0.0, arm, seed, r["W"], r["D"], r["Tg"], r["tail_var"]))
            for beta in BETAS:
                for arm in ("ind_t", "ce_t"):
                    r = run_arm(arm, alpha, beta, seed)
                    results.append((label, alpha, beta, arm, seed, r["W"], r["D"], r["Tg"], r["tail_var"]))
                    if arm == "ce_t" and label == "mid":
                        mu = r["pol"][2]
                        tr_noise, ev_noise = noise_streams(seed + 5000)  # fresh audit streams
                        for agent in (0, 1):
                            argn = np.random.default_rng([seed, 4, agent, int(beta*1000)])
                            ergn = np.random.default_rng([seed, 5, agent])
                            dg = audit_ce(mu, r["tables"], agent, tr_noise, ev_noise, argn, ergn)
                            audits.append((label, beta, seed, agent, dg))
        print(f"[{label} alpha={alpha}] done  ({time.time()-t0:.0f}s)")

    with open("/home/claude/results_main_" + ENV + ".csv", "w", newline="") as f:
        wcsv = csv.writer(f)
        wcsv.writerow(["alpha_label","alpha","beta","arm","seed","W_raw","D","T_gross","tail_var"])
        wcsv.writerows(results)
    with open("/home/claude/results_audit_" + ENV + ".csv", "w", newline="") as f:
        wcsv = csv.writer(f)
        wcsv.writerow(["alpha_label","beta","seed","agent","devgain"])
        wcsv.writerows(audits)

    # ---------- report ----------
    import collections
    R = collections.defaultdict(dict)
    for (label, alpha, beta, arm, seed, W, D, Tg, tv) in results:
        R[(label, beta, arm)].setdefault("W", {})[seed] = W
        R[(label, beta, arm)].setdefault("D", {})[seed] = D
        R[(label, beta, arm)].setdefault("Tg", {})[seed] = Tg
        R[(label, beta, arm)].setdefault("tv", {})[seed] = tv

    def mstd(d): 
        v = np.array(list(d.values())); return v.mean(), v.std()

    print("\n=== main results: per-episode raw welfare (mean +/- sd over 8 seeds) ===")
    for label in ("low","mid","high"):
        wi, si = mstd(R[(label,0.0,"ind")]["W"])
        wce, sce = mstd(R[(label,0.0,"ce")]["W"])
        wc, sc = mstd(R[(label,0.0,"cent")]["W"])
        print(f"\n[{label}] Ind {wi:.1f}+/-{si:.1f} | CE {wce:.1f}+/-{sce:.1f} | Cent {wc:.1f}+/-{sc:.1f}")
        print(f"{'beta':>5} {'Ind+T':>14} {'CE+T':>14} {'D(CE+T)':>9} {'Tg(CE+T)':>9}")
        for beta in (0.25,0.5,1.0):
            wit, sit = mstd(R[(label,beta,"ind_t")]["W"])
            wct, sct = mstd(R[(label,beta,"ce_t")]["W"])
            dct, _ = mstd(R[(label,beta,"ce_t")]["D"])
            tgt, _ = mstd(R[(label,beta,"ce_t")]["Tg"])
            print(f"{beta:>5.2f} {wit:>7.1f}+/-{sit:>4.1f} {wct:>7.1f}+/-{sct:>4.1f} {dct:>9.1f} {tgt:>9.1f}")

    print("\n=== sign consistency at mid-conflict (toy judgment) ===")
    for beta in (0.25,0.5,1.0):
        wins_d, wins_i, rows = 0, 0, []
        for seed in range(1,9):
            d_k = R[("mid",beta,"ce_t")]["W"][seed] - R[("mid",0.0,"ce")]["W"][seed]
            i_k = d_k - (R[("mid",beta,"ind_t")]["W"][seed] - R[("mid",0.0,"ind")]["W"][seed])
            wins_d += d_k > 0; wins_i += (d_k > 0 and i_k > 0)
            rows.append((seed, d_k, i_k))
        print(f"\nbeta={beta}:  Delta_k>0 in {wins_d}/8 seeds,  both Delta_k>0 & I_k>0 in {wins_i}/8 seeds")
        for seed, d_k, i_k in rows:
            print(f"  seed {seed}: Delta={d_k:+7.1f}  I={i_k:+7.1f}")

    print("\n=== CE-type deviation audit at mid-conflict (r~ basis, per-episode) ===")
    A = collections.defaultdict(list)
    for (label, beta, seed, agent, dg) in audits:
        A[beta].append(dg)
    for beta in (0.25,0.5,1.0):
        v = np.array(A[beta])
        # scale reference: per-episode effective return of CE+T at mid
        print(f"beta={beta}: max DevGain={v.max():+.2f}, mean={v.mean():+.2f} "
              f"(over 8 seeds x 2 agents; fixed audit budget {N_TRAIN_EP} ep Q-learning)")

    print(f"\nLP fallbacks (numerical): {LP_FALLBACKS}")
    print(f"total time {time.time()-t0:.0f}s")

if __name__ == "__main__":
    main()
