"""Why do learned deviation audits miss exact IC violations?

Two candidate explanations, which have opposite implications:
  (H1) SIGNAL-LIMITED: the return-level exploitability of the violation is itself
       negligible, so no auditor with any finite budget could find it. The audit is
       not broken; the quantity it measures is nearly zero even though the
       CONSTRAINT is violated.
  (H2) AUDITOR-LIMITED: the return-level exploitability is substantial but the
       learned best responder fails to find it (budget, exploration, visitation).

These are separable exactly. Define, under enforcement p and recommendation mu:
  delta      = max_i,s,a_i [conditional one-step deviation gain] - p   (LOCAL constraint)
  E_exact    = max_i [ J_i(best deviator) - J_i(comply) ]              (RETURN level)
E_exact is computed by exact value iteration on the deviator's MDP with augmented
state (s, rec_i): the opponent complies with its own recommendation component, the
deviator sees its own recommendation, and the penalty -p applies whenever it
departs from it. Discounted, gamma=0.95, matching all other accounting.

Also recorded: the discounted occupancy of the (s, rec) pair where the constraint
binds, which is the mechanism linking a local violation to a return-level signal.
"""
import csv, numpy as np, sys, time
import toy_ce_transfer as m_env
import three_tier as tt
from safety_margin import learned_selector_margin
from min_enforcement import policy_eval, min_enforcement, disc_welfare

m_env.ENV = "v2"
G = 0.95
tb = tt.tb
R1, R2, _, _, WT, P1 = tb
NS, NA = 2, 2
R = (R1, R2)

def marg(mu, s, i):
    return mu[s].sum(axis=1-i)

def exact_exploitability(mu, p, agent, iters=4000, tol=1e-12):
    """Exact discounted value of the best deviator vs a complying opponent, minus
       the complying value. Augmented state (s, rec_agent). Value iteration."""
    Vb = np.zeros((NS, NA)); Vf = np.zeros((NS, NA))
    m_ = [marg(mu, s, agent) for s in range(NS)]
    for _ in range(iters):
        nb = np.zeros((NS, NA)); nf = np.zeros((NS, NA))
        for s in range(NS):
            for rec in range(NA):
                if m_[s][rec] < 1e-15:
                    continue
                # conditional distribution of the opponent's action given (s, rec)
                popp = np.array([(mu[s][rec, o] if agent == 0 else mu[s][o, rec])
                                 for o in range(NA)]) / m_[s][rec]
                best = -1e18
                for a_me in range(NA):
                    val = 0.0
                    for o in range(NA):
                        if popp[o] < 1e-15: continue
                        a1, a2 = (a_me, o) if agent == 0 else (o, a_me)
                        pen = 0.0 if a_me == rec else -p
                        p1 = P1[s, a1, a2]
                        cont = 0.0
                        for s2, ps in ((0, 1-p1), (1, p1)):
                            if ps < 1e-15: continue
                            cont += ps*sum(m_[s2][r2]*Vb[s2, r2] for r2 in range(NA))
                        val += popp[o]*(R[agent][s, a1, a2] + pen + G*cont)
                    best = max(best, val)
                nb[s, rec] = best
                # complying value
                vf = 0.0
                for o in range(NA):
                    if popp[o] < 1e-15: continue
                    a1, a2 = (rec, o) if agent == 0 else (o, rec)
                    p1 = P1[s, a1, a2]
                    cont = 0.0
                    for s2, ps in ((0, 1-p1), (1, p1)):
                        if ps < 1e-15: continue
                        cont += ps*sum(m_[s2][r2]*Vf[s2, r2] for r2 in range(NA))
                    vf += popp[o]*(R[agent][s, a1, a2] + G*cont)
                nf[s, rec] = vf
        if max(np.abs(nb-Vb).max(), np.abs(nf-Vf).max()) < tol:
            Vb, Vf = nb, nf; break
        Vb, Vf = nb, nf
    s0 = 0
    return float(sum(m_[s0][r]*(Vb[s0, r] - Vf[s0, r]) for r in range(NA)))

def occupancy(mu, s0=0):
    """Discounted state occupancy (unnormalised) under mu."""
    T = np.zeros((NS, NS))
    for s in range(NS):
        for a1 in range(NA):
            for a2 in range(NA):
                pr = mu[s][a1, a2]
                if pr < 1e-15: continue
                T[s, 1] += pr*P1[s, a1, a2]; T[s, 0] += pr*(1-P1[s, a1, a2])
    e = np.zeros(NS); e[s0] = 1.0
    return np.linalg.solve(np.eye(NS) - G*T.T, e)

def binding_info(mu, p):
    """Locate the binding constraint and report its occupancy-weighted mass."""
    Q, _ = policy_eval(tb, mu, False)
    occ = occupancy(mu)
    worst = (-1e18, None)
    for i in (0, 1):
        for s in range(NS):
            mg = marg(mu, s, i)
            for a_i in range(NA):
                if mg[a_i] < 1e-12: continue
                for a_ip in range(NA):
                    if a_ip == a_i: continue
                    g = 0.0
                    for o in range(NA):
                        pr = (mu[s][a_i, o] if i == 0 else mu[s][o, a_i]) / mg[a_i]
                        if pr < 1e-15: continue
                        d = (a_ip, o) if i == 0 else (o, a_ip)
                        c = (a_i, o) if i == 0 else (o, a_i)
                        g += pr*(Q[i][s, d[0], d[1]] - Q[i][s, c[0], c[1]])
                    if g > worst[0]:
                        worst = (g, (i, s, a_i, a_ip))
    g, wh = worst
    i, s, a_i, _ = wh
    mass = occ[s]*marg(mu, s, i)[a_i]
    return g - p, wh, float(mass), float(occ[s])

if __name__ == "__main__":
    ps = [float(x) for x in sys.argv[1:2]] or [1.0]
    ms = [float(x) for x in sys.argv[2:]] or [0.0]
    out = "/home/claude/false_negative_decomp.csv"
    import os
    new = not os.path.exists(out)
    f = open(out, "a", newline=""); w = csv.writer(f)
    if new:
        w.writerow(["p","m","seed","delta","E_exact","binding","occ_mass","occ_state",
                    "DG_learned","detected"])
    grid = {(float(r["p"]), float(r["m"]), int(r["seed"])): r
            for r in csv.DictReader(open("/home/claude/margin_grid.csv"))}
    t0 = time.time()
    for p in ps:
        for mg_ in ms:
            print(f"\n--- p={p}, m={mg_} ---")
            print(f"{'seed':>4} {'delta':>9} {'E_exact':>10} {'binding(i,s,a,a\')':>18} "
                  f"{'occ_mass':>9} {'DG_learn':>9} {'det':>4}")
            for seed in tt.SEEDS:
                mu = learned_selector_margin(p, mg_, seed)
                d, wh, mass, occs = binding_info(mu, p)
                E = max(exact_exploitability(mu, p, 0), exact_exploitability(mu, p, 1))
                rec = grid.get((p, mg_, seed))
                DG = float(rec["DG_max"]) if rec else float("nan")
                det = DG > 1e-6
                w.writerow([p, mg_, seed, f"{d:.6f}", f"{E:.6f}", str(wh),
                            f"{mass:.4f}", f"{occs:.4f}", f"{DG:.4f}", int(det)])
                print(f"{seed:>4} {d:>+9.5f} {E:>+10.5f} {str(wh):>18} "
                      f"{mass:>9.4f} {DG:>+9.4f} {str(det):>4}")
            f.flush()
    f.close()
    print(f"\n({time.time()-t0:.0f}s)")
