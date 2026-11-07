"""Phase 3 computation time (phase3_protocol.md Sec. 4): offline design time split into the rule and
the common LP + construction stage, online time of one period of recommendation, and scaling in N.
N in {10, 20, 30, 40, 50, 60}, k = round(0.7 N), Delta = 0.05, delta_y = 0.025, default P_Z.
Wall-clock times with time.perf_counter, single thread. Writes results/p3_timing.json."""
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import common as C      # noqa: E402
import design as D      # noqa: E402
import enf as E         # noqa: E402
import opt as O         # noqa: E402

J = C.J
NS = [10, 20, 30, 40, 50, 60]
F_LIMIT = 1800.0


def timed(f, reps=1):
    t0 = time.perf_counter()
    for _ in range(reps):
        r = f()
    return r, (time.perf_counter() - t0) / reps


rows, skip_F = [], False
cpu0 = time.process_time()
for N in NS:
    k = int(round(0.7 * N))
    env = C.make_env(N, k, 0.05, 0.025, C.PZ_DEF)
    r = dict(N=N, k=k)
    (pi_h, eh, which), r["hand_s"] = timed(lambda: O.hand_design(env, C.FROZEN))
    pbar = C.cap_of(eh["p"])
    groups, r["groups_setup_s"] = timed(lambda: E.env_groups(env), reps=3)
    _, r["M1_rule_s"] = timed(lambda: D.method1(env, pbar, pi_h, groups), reps=20)
    (pi2, _), r["M2_rule_s"] = timed(lambda: D.method2(env, pbar, pi_h, groups), reps=5)
    _, r["R1D_rule_s"] = timed(lambda: D.r1d(env, pbar))
    out, r["finish_s"] = timed(lambda: D.finish(env, pi2, np.asarray(pi_h, float), pbar))
    r["M2_G_vs_hand"] = out["W"] / eh["W"] - 1
    r["M2_meets"] = out["meets"]
    _, r["exact_eval_s"] = timed(lambda: J.evaluate(env, pi2), reps=3)
    _, r["lp_only_s"] = timed(lambda: J.realizability_lp(env, pi2))
    r["n_profiles"] = (env.nL + 1) * (env.nH + 1)
    r["n_outcomes"] = out["n_outcomes"]
    if not skip_F:
        (piF, _), r["F_s"] = timed(lambda: D.solve_f(env, pbar))
        r["F_G_vs_hand"] = J.evaluate(env, piF)["W"] / eh["W"] - 1 if piF is not None else None
        skip_F = r["F_s"] > F_LIMIT
    else:
        r["F_s"] = None
    # online: one period from the constructed mechanism
    mech = out["_mech"]
    profs = J.profiles(env)
    cum = np.cumsum([pm for _, pm, _ in profs])
    rng = np.random.default_rng(1)
    _, r["online_construct_s"] = timed(lambda: D.sample_once(env, mech, profs, cum, rng), reps=2000)
    # online: one period of the saved Deep Sets (score one profile and allocate exactly k)
    ds_pi, ds_note = D.deepsets_pi(N, k, 0.05, 0.025, C.PZ_DEF)
    if ds_pi is not None:
        import deepsets as D4B
        import torch
        denv = D4B.make_env(N, k, 0.05, 0.025, np.asarray(C.PZ_DEF, float))
        cnts = np.array([[env.nL // 2, env.nL - env.nL // 2, env.nH // 2, env.nH - env.nH // 2]], float)

        def one():
            with torch.no_grad():
                h = D._NET.type_h(denv, z=1, w=0)
                s = D._NET.scores_batch(denv, h, torch.tensor(cnts), z=1, w=0)
                return D4B._alloc_hard(s.numpy(), cnts, k)
        _, r["online_deepsets_s"] = timed(one, reps=200)
        r["deepsets_offline_marginals_s"] = ds_note["rule_cpu_s"]
    else:
        r["online_deepsets_s"] = ds_note
    rows.append(r)
    print({kk: (round(v, 5) if isinstance(v, float) else v) for kk, v in r.items()}, flush=True)
C.dump(dict(rows=rows, cpu_seconds=time.process_time() - cpu0), "p3_timing.json")
