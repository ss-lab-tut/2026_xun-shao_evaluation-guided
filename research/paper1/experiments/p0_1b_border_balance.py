"""P0-1b: Border-type conditions vs LP on points sampled so that both feasible and
infeasible cases occur: convex combinations of a feasible priority-rule point and a random
point of R, at mixing weights in [0, 1]."""
import json, pathlib, sys, time
import numpy as np
HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "src"))
import jr_core as J
import design_class as DC
rng = np.random.default_rng(7)
t0 = time.process_time()
envs = [J.Env(N, k, d, 0.025) for (N, k) in [(10, 4), (10, 6), (14, 5), (14, 9), (10, 7), (16, 11)] for d in (0.03, 0.05)] + \
       [J.Env(4, k, 0.05, 0.025) for k in (1, 2, 3)]
stat = dict(n=0, lp_feasible=0, sym_disagree=0, full_disagree=0)
for env in envs:
    pyv = np.array([1 - env.py[0], env.py[0], 1 - env.py[1], env.py[1]])
    ng = np.array([env.nL, env.nL, env.nH, env.nH])
    from itertools import permutations
    orders = list(permutations(DC.TYPES))
    for _ in range(40):
        o = orders[rng.integers(len(orders))]
        base = DC.priority_pi(env.nL, env.nH, env.py[0], env.py[1], env.k, o)
        q = rng.uniform(0, 1, 4); q = np.clip(q * env.k / (ng * pyv * q).sum(), 0, 1)
        if abs((ng * pyv * q).sum() - env.k) > 1e-9:
            continue
        lam = rng.uniform()
        pi = lam * base + (1 - lam) * q
        t, _ = J.realizability_lp(env, pi)
        lp = t <= 1e-7
        stat["n"] += 1; stat["lp_feasible"] += int(lp)
        stat["sym_disagree"] += int((J.border_symmetric(env, pi) <= 1e-9) != lp)
        stat["full_disagree"] += int((J.border_full(env, pi) <= 1e-9) != lp)
stat["cpu_seconds"] = time.process_time() - t0
print(stat)
json.dump(stat, open(HERE.parents[1] / "results" / "p0_1b_border_balance.json", "w"), indent=1)

# near-boundary: bisect lam to the LP feasibility boundary on each segment, test lam* +- 1e-4
nb = dict(n=0, lp_feasible=0, sym_disagree=0, examples=[])
rng = np.random.default_rng(8)
for env in envs:
    pyv = np.array([1 - env.py[0], env.py[0], 1 - env.py[1], env.py[1]])
    ng = np.array([env.nL, env.nL, env.nH, env.nH])
    orders = list(permutations(DC.TYPES))
    for _ in range(8):
        base = DC.priority_pi(env.nL, env.nH, env.py[0], env.py[1], env.k, orders[rng.integers(len(orders))])
        # an infeasible extreme: the relaxed optimum-like point with pi_g1 = 0 where possible
        s = env.k / (ng * pyv).sum()
        q = np.array([min(1, s / pyv[0]), 0, min(1, s / pyv[2]), 0])
        q = q * env.k / (ng * pyv * q).sum()
        if q.max() > 1 or J.realizability_lp(env, q)[0] <= 1e-7:
            continue
        lo, hi = 0.0, 1.0          # lam: pi = lam*base + (1-lam)*q, lam=1 feasible
        for _ in range(30):
            mid = 0.5 * (lo + hi)
            if J.realizability_lp(env, mid * base + (1 - mid) * q)[0] <= 1e-7:
                hi = mid
            else:
                lo = mid
        for lam in (hi + 1e-4, lo - 1e-4):
            pi = lam * base + (1 - lam) * q
            lp = J.realizability_lp(env, pi)[0] <= 1e-7
            sym = J.border_symmetric(env, pi) <= 1e-9
            nb["n"] += 1; nb["lp_feasible"] += int(lp); nb["sym_disagree"] += int(sym != lp)
            if sym != lp and len(nb["examples"]) < 5:
                nb["examples"].append(dict(env=env.name(), pi=pi.tolist()))
print("near boundary", nb)
stat["near_boundary"] = nb
json.dump(stat, open(HERE.parents[1] / "results" / "p0_1b_border_balance.json", "w"), indent=1)
