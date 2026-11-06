"""P0-1: Proposition 2 (evaluation reduction) and Proposition 3 (attainable marginals).

1. the independent evaluator against release/ (validation envs, many pi);
2. the N = 2 counterexample (pi in R, not in F);
3. full joint-chain verification at N in {4, 6}: explicit mechanisms built by the
   construction of Proposition 3, W and p* from the joint chain against Proposition 2,
   and the deviation gain constant across all joint states sharing an information set;
4. Border-type conditions against the LP on random points.
"""
import hashlib
import json
import pathlib
import sys
import time

import numpy as np

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "src"))
import jr_core as J  # noqa: E402

OUT = HERE.parents[1] / "results" / "p0_1.json"
t0 = time.process_time()
rng = np.random.default_rng(20261104)
res = dict(meta=dict(date=time.strftime("%Y-%m-%d %H:%M:%S"),
                     code_sha=hashlib.sha256(HERE.read_bytes()).hexdigest()[:16],
                     core_sha=hashlib.sha256((HERE.parents[1] / "src" / "jr_core.py")
                                             .read_bytes()).hexdigest()[:16]))

VAL = [J.Env(N, k, d, 0.025) for (N, k) in [(10, 4), (10, 6), (14, 5), (14, 9)]
       for d in (0.03, 0.05)]

# 1. against release/
worst_w = worst_p = 0.0
for env in VAL:
    for _ in range(25):
        p0, p1 = rng.uniform(0.02, 0.98, 2)
        for g in (0, 1):
            ev_r, p_r = J.release_group_eval(env, g, p0, p1)
            mine = J.der_eval(env, g, p0, p1, tol=1e-15)
            worst_w = max(worst_w, abs(ev_r - mine["w"]))
            worst_p = max(worst_p, abs(p_r - mine["p"]))
res["vs_release"] = dict(n=8 * 25 * 2, max_abs_w=worst_w, max_abs_p=worst_p)
print("vs release:", res["vs_release"])

# 2. N = 2 counterexample
e2 = J.Env(2, 1, 0.0, 0.0)        # p_L = p_H = 0.5
pi_bad = np.array([0.0, 1.0, 1.0, 0.0])
EC = e2.nL * (0.5 * pi_bad[0] + 0.5 * pi_bad[1]) + e2.nH * (0.5 * pi_bad[2] + 0.5 * pi_bad[3])
t_bad, _ = J.realizability_lp(e2, pi_bad)
res["counterexample_N2"] = dict(pi=pi_bad.tolist(), E_C=EC, k=1, lp_distance=t_bad,
                                border_sym_violation=J.border_symmetric(e2, pi_bad),
                                border_full_violation=J.border_full(e2, pi_bad))
print("N=2 counterexample:", res["counterexample_N2"])

# 3. joint-chain verification
rows = []
small = [J.Env(4, k, d, 0.025) for k in (1, 2, 3) for d in (0.03, 0.05)] + \
        [J.Env(6, k, 0.05, 0.025) for k in (2, 4)]


def random_feasible_r(env):
    """A random interior point of F: random positive weights, exactly k per profile."""
    r = {}
    for m, pm, cnt in J.profiles(env):
        w = rng.uniform(0.1, 1.0, 4) * (cnt > 0)
        # water-fill to sum k with r <= 1
        lam_lo, lam_hi = 0.0, 1e6
        for _ in range(200):
            lam = 0.5 * (lam_lo + lam_hi)
            rr = np.minimum(1.0, lam * w)
            if (cnt * rr).sum() > env.k:
                lam_hi = lam
            else:
                lam_lo = lam
        rr = np.minimum(1.0, lam_lo * w)
        for t in range(4):
            if cnt[t] > 0:
                r[(m, t)] = float(rr[t])
    return r


def priority_r(env, order):
    r = {}
    for m, pm, cnt in J.profiles(env):
        left = env.k
        for t in order:
            take = min(left, cnt[t])
            if cnt[t] > 0:
                r[(m, t)] = take / cnt[t]
            left -= take
    return r


for env in small:
    cases = [("random", random_feasible_r(env)), ("random2", random_feasible_r(env)),
             ("y0-first-L-first", priority_r(env, [0, 2, 1, 3])),
             ("y1-first", priority_r(env, [1, 3, 0, 2]))]
    for name, r in cases:
        mech = J.construct(env, r)
        ok, bad = J.check_mechanism(env, mech)
        pi = J.induced_pi(env, mech)
        prop2 = J.evaluate(env, pi, mode="exact", tol=1e-13)
        jv = J.joint_verify(env, mech)
        row = dict(env=env.name(), mech=name, pi=pi.tolist(), exactly_k=bool(ok),
                   lp_distance=J.realizability_lp(env, pi)[0],
                   W_prop2=prop2["W"], W_joint=jv["W"], dW=abs(prop2["W"] - jv["W"]),
                   p_prop2=prop2["p"], p_joint=jv["p"], dp=abs(prop2["p"] - jv["p"]),
                   gain_spread_within_infoset=jv["gain_spread"],
                   value_dependence_on_others_x=jv["value_spread"],
                   on_face=bool(((pi < 1e-13) | (pi > 1 - 1e-13)).any()))
        rows.append(row)
        print(f"{row['env']:<16} {name:<18} dW={row['dW']:.1e} dp={row['dp']:.1e} "
              f"spread={row['gain_spread_within_infoset']:.1e} "
              f"vdep={row['value_dependence_on_others_x']:.1e} face={row['on_face']}")
res["joint_chain"] = rows
res["joint_chain_max"] = dict(dW=max(r["dW"] for r in rows), dp=max(r["dp"] for r in rows),
                              spread=max(r["gain_spread_within_infoset"] for r in rows),
                              vdep=max(r["value_dependence_on_others_x"] for r in rows))
print("joint max:", res["joint_chain_max"])

# 4. Border-type conditions vs LP (random points of R, validation envs + small envs)
agree = dict(n=0, sym_vs_lp_disagree=0, full_vs_lp_disagree=0, examples=[])
for env in VAL[::2] + small[:4]:
    for _ in range(60):
        # random point of R: random pi, rescale to E[C] = k when possible
        pi = rng.uniform(0, 1, 4)
        pyv = np.array([1 - env.py[0], env.py[0], 1 - env.py[1], env.py[1]])
        ng = np.array([env.nL, env.nL, env.nH, env.nH])
        EC = (ng * pyv * pi).sum()
        pi = np.clip(pi * env.k / EC, 0, 1)
        if abs((ng * pyv * pi).sum() - env.k) > 1e-9:
            continue
        t, _ = J.realizability_lp(env, pi)
        lp_ok = t <= 1e-7
        sym_ok = J.border_symmetric(env, pi) <= 1e-9
        full_ok = J.border_full(env, pi) <= 1e-9
        agree["n"] += 1
        agree["sym_vs_lp_disagree"] += int(sym_ok != lp_ok)
        agree["full_vs_lp_disagree"] += int(full_ok != lp_ok)
        if (sym_ok != lp_ok or full_ok != lp_ok) and len(agree["examples"]) < 10:
            agree["examples"].append(dict(env=env.name(), pi=pi.tolist(), lp=t,
                                          sym=J.border_symmetric(env, pi),
                                          full=J.border_full(env, pi)))
res["border_vs_lp"] = agree
print("border vs LP:", {k: v for k, v in agree.items() if k != "examples"})

res["cpu_seconds"] = time.process_time() - t0
json.dump(res, open(OUT, "w"), indent=1, default=float)
print("cpu", res["cpu_seconds"])
