import sys, numpy as np, time
import three_tier as tt
from min_enforcement import min_enforcement, disc_welfare
rels = [float(x) for x in sys.argv[1:]]
t0=time.time()
for rel in rels:
    p = rel*tt.P_STAR
    mu_e = tt.exact_selector(p)
    W_ex = disc_welfare(tt.tb, mu_e); ps_e,_ = min_enforcement(tt.tb, mu_e)
    DG_ex = max(0.0, ps_e - p)
    W_or, comp, DG_or = [], [], []
    for seed in tt.SEEDS:
        beh, c = tt.oracle_learn(mu_e, p, seed)
        W_or.append(disc_welfare(tt.tb, beh)); comp.append(c)
        DG_or.append(max(tt.learned_audit(mu_e,p,0,seed), tt.learned_audit(mu_e,p,1,seed)))
    W_le, DG_le, need, inst, ok = [], [], [], [], 0
    for seed in tt.SEEDS:
        mu_l, ins = tt.learned_selector(p, seed)
        w = disc_welfare(tt.tb, mu_l); W_le.append(w); inst.append(ins)
        pn,_ = min_enforcement(tt.tb, mu_l); need.append(pn)
        DG_le.append(max(tt.learned_audit(mu_l,p,0,seed), tt.learned_audit(mu_l,p,1,seed)))
        ok += (w > 111.48) and (pn <= p + 1e-9)
    print(f"{rel:>5.2f} {p:>5.2f} | {W_ex:>10.2f} {DG_ex:>6.2f} | "
          f"{np.mean(W_or):>9.2f} {np.mean(comp):>7.2f} {np.mean(DG_or):>+8.2f} | "
          f"{np.mean(W_le):>10.2f} {np.mean(DG_le):>+8.2f} {np.mean(need):>7.2f} "
          f"{np.mean(inst):>7.3f} {ok:>4}/8  maxDGle={max(DG_le):+.2f} maxneed={max(need):.2f} ({time.time()-t0:.0f}s)", flush=True)
