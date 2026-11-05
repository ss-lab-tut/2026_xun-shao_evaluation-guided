"""Experiment A: exact evaluation against Monte Carlo (docs/00_execution_declaration.md Sec. 6).

MC-W   : time average of welfare of the explicit N-DER system under the constructed
         mechanism (Proposition 2 not used), T up to 1e6 periods after 1000 burn-in;
         T in {1e3, 1e4, 1e5} are prefixes of the same run. 30 replications.
MC-p*  : information sets I = (g, x, z, y, rec) are sampled from a stationary path of
         the explicit system (1e4 periods); for each I, R rollouts per action (H = 300,
         common random numbers, all other DERs following the mechanism) estimate
         Q(I, deviate) - Q(I, comply); p_hat = max over observed I. R in {1e2, 1e3, 1e4}
         are prefixes of the same rollouts. 30 replications.
Reference: the reduced single-DER MC (uses Proposition 2) for W only.
Usage: exp_a_mc.py
"""
import hashlib
import json
import pathlib
import sys
import time

import numpy as np

HERE = pathlib.Path(__file__).resolve()
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
import jr_core as J      # noqa: E402
import jr_sim as SIM     # noqa: E402
import design_class as DC  # noqa: E402

BUDGET = 6 * 3600.0
REPS = 30
T_LIST = (1000, 10000, 100000, 1000000)
R_LIST = (100, 1000, 10000)
H_ROLL = 300
G = J.G
sys.path.insert(0, str(HERE.parent))
from exp_b_frontier import hand_design  # noqa: E402


def direct_mech(env, pi):
    """y-independent pi: r_tau(m) = pi_g for every profile (sums to k exactly)."""
    r = {}
    for m, pm, cnt in J.profiles(env):
        for t in range(4):
            if cnt[t] > 0:
                r[(m, t)] = pi[t]
    return J.construct(env, r)


def mech_for(env, pi):
    pi = np.asarray(pi, float)
    if abs(pi[0] - pi[1]) < 1e-15 and abs(pi[2] - pi[3]) < 1e-15:
        return direct_mech(env, pi), 0.0
    t, r = J.realizability_lp(env, pi, return_r=True)
    return J.construct(env, r), t


def rollouts(env, M, X0, Z0, Y0, A0, I_idx, dev, seed):
    """Discounted H-step returns of DER I_idx[r] for every row r, starting from the joint
    configuration (X0, Z0, Y0, A0) (A0: compliant actions at t = 0); the DER deviates at
    t = 0 if dev. Common random numbers: the same seed for both actions."""
    rng = np.random.default_rng(seed)
    R = X0.shape[0]
    x, z, y, a = X0.copy(), Z0.copy(), Y0.copy(), A0.copy()
    rows = np.arange(R)
    if dev:
        a[rows, I_idx] = 1 - a[rows, I_idx]
    ret = np.zeros(R)
    disc = 1.0
    for t in range(H_ROLL):
        ret += disc * SIM.step_rewards(env, x, z, a)[rows, I_idx]
        x = SIM.next_x(x, y, a)
        z = SIM.next_z(env, z, rng)
        y = SIM.draw_y(env, R, rng)
        a = np.zeros_like(a)
        hi = np.where(z == 1)[0]
        if len(hi):
            a[hi] = M.select(y[hi], rng)
        disc *= G
    return ret


def mc_pstar(env, M, rng, Rmax):
    """Returns dict R -> p_hat, binding info set, number of observed info sets."""
    N, nL = env.N, env.nL
    x = np.zeros((1, N), np.int8)
    z = np.zeros(1, np.int8)
    occ = {}
    for t in range(11000):
        y = SIM.draw_y(env, 1, rng)
        a = np.zeros((1, N), np.int8)
        if z[0] == 1:
            a = M.select(y, rng)
        if t >= 1000:
            for i in range(N):
                I = (0 if i < nL else 1, int(x[0, i]), int(z[0]), int(y[0, i]), int(a[0, i]))
                lst = occ.setdefault(I, [])
                if len(lst) < 500:
                    lst.append((x[0].copy(), int(z[0]), y[0].copy(), a[0].copy(), i))
        x = SIM.next_x(x, y, a)
        z = SIM.next_z(env, z, rng)
    keys = sorted(occ)
    X0, Z0, Y0, A0, II, lab = [], [], [], [], [], []
    for j, I in enumerate(keys):
        lst = occ[I]
        for u in rng.integers(len(lst), size=Rmax):
            x0, z0, y0, a0, i = lst[u]
            X0.append(x0); Z0.append(z0); Y0.append(y0); A0.append(a0); II.append(i); lab.append(j)
    X0, Y0, A0 = np.array(X0), np.array(Y0), np.array(A0)
    Z0, II, lab = np.array(Z0, np.int8), np.array(II), np.array(lab)
    seed = int(rng.integers(2**63))
    gains = rollouts(env, M, X0, Z0, Y0, A0, II, True, seed) - \
        rollouts(env, M, X0, Z0, Y0, A0, II, False, seed)
    out = {}
    for R in R_LIST:
        if R > Rmax:
            continue
        d = {}
        for j, I in enumerate(keys):
            d[I] = float(gains[lab == j][:R].mean())
        key = max(d, key=d.get)
        out[R] = dict(p_hat=max(0.0, d[key]), binding=key, n_observed=len(d))
    return out


def reduced_mc_W(env, pi, T, rng):
    """Single-DER MC per group using Proposition 2 (reference only)."""
    tot = 0.0
    for g, n_g in ((0, env.nL), (1, env.nH)):
        p, degr = env.py[g], env.degr[g]
        x, z, acc = 0, 0, 0.0
        u = rng.random((T, 3))
        for t in range(T):
            y = int(u[t, 0] < p)
            rec = int(z == 1 and u[t, 1] < pi[2 * g + y])
            C = env.k if z == 1 else 0
            acc += J._base(rec, x, z, C, env.N, degr) - J._charge(C, env.N)
            x = J._nx(rec, x, y)
            z = int(u[t, 2] < env.pz[z, 1])
        tot += n_g * acc / T
    return tot


def main():
    T0 = time.process_time()
    out_path = ROOT / "results" / "exp_a.json"
    expb = json.load(open(ROOT / "results" / "exp_b_merged.json"))
    capB = {(e["N"], e["k"], round(e["delta"], 3)): e for e in expb["envs"]}
    s4b = {(r["N"], r["k"], round(r["delta"], 3)): r
           for r in json.load(open(pathlib.Path.home() /
                                   "Projects/2026_xun-shao_evaluation-guided/results/results_step4b.json"))}
    plan = []
    for (N, k) in [(10, 4), (10, 6), (14, 5), (14, 9)]:
        for d in (0.03, 0.05):
            plan.append(((N, k, d), ("UNI", "hand", "L1", "Uc_realizable", "diagnosis")))
    plan += [((10, 7, 0.03), ("UNI", "hand", "L1", "Uc_realizable")),
             ((30, 21, 0.03), ("UNI", "hand", "L1", "Uc_realizable"))]
    plan += [((N, N // 2, 0.05), ("UNI", "hand")) for N in (8, 32, 128)]
    res = dict(meta=dict(date=time.strftime("%Y-%m-%d %H:%M:%S"),
                         code_sha=hashlib.sha256(HERE.read_bytes()).hexdigest()[:16],
                         sim_sha=hashlib.sha256((ROOT / "src/jr_sim.py").read_bytes()).hexdigest()[:16],
                         declaration="docs/00_execution_declaration.md Sec. 6"), rows=[], cuts=[])
    Rmax_global = max(R_LIST)
    for (N, k, d), mechs in plan:
        env = J.Env(N, k, d, 0.025)
        pi_h, eh, _ = hand_design(env)
        cap = min(1.02 * eh["p"], eh["p"] + 0.005)
        for name in mechs:
            if time.process_time() - T0 > BUDGET:
                res["cuts"].append(f"budget: {env.name()} {name} not run")
                continue
            if name == "UNI":
                pi = np.full(4, k / N)
            elif name == "hand":
                pi = pi_h
            elif name == "L1":
                (W_, p_, pi, order), _ = DC.best_priority(N, k, env.nL, env.nH,
                                                          [env.degr[0]] * env.nL + [env.degr[1]] * env.nH,
                                                          [env.py[0]] * env.nL + [env.py[1]] * env.nH, env.pz)
            elif name == "Uc_realizable":
                lv = [l for l in capB[(N, k, round(d, 3))]["levels"] if l["level"] == "cap_hand"][0]
                pi = np.array(lv["pi"])
            elif name == "diagnosis":
                pi = np.array(s4b[(N, k, round(d, 3))]["diagnosis"]["pi"])
            t_start = time.process_time()
            mech, t_lp = mech_for(env, pi)
            ipi = J.induced_pi(env, mech)
            ex = J.evaluate(env, ipi)
            te = time.perf_counter()
            for _ in range(100):
                J.evaluate(env, ipi)
            t_exact = (time.perf_counter() - te) / 100
            M = SIM.Mechanism(env, mech)
            rng = np.random.default_rng(hash((N, k, d, name)) % 2**32)
            # MC-W: one run of 1e6 periods per replication, prefixes for smaller T
            tw = time.perf_counter()
            xs = np.zeros((REPS, N), np.int8)
            zs = np.zeros(REPS, np.int8)
            acc = np.zeros(REPS)
            Wk = {}
            bm = np.zeros((REPS, 50))
            tmax = max(T_LIST) if N < 128 else 100000
            if N >= 128:
                res["cuts"].append(f"{env.name()} {name}: MC-W T capped at 1e5 (N = 128 first cut)")
            for t in range(1000 + tmax):
                y = SIM.draw_y(env, REPS, rng)
                a = np.zeros((REPS, N), np.int8)
                hi = np.where(zs == 1)[0]
                if len(hi):
                    a[hi] = M.select(y[hi], rng)
                w = SIM.step_rewards(env, xs, zs, a).sum(axis=1)
                xs = SIM.next_x(xs, y, a)
                zs = SIM.next_z(env, zs, rng)
                if t >= 1000:
                    acc += w
                    T = t - 999
                    if T in T_LIST:
                        Wk[T] = dict(mean=(acc / T).tolist(), time_s=time.perf_counter() - tw)
            mcW = {}
            for T, v in Wk.items():
                arr = np.array(v["mean"])
                err = arr - ex["W"]
                mcW[str(T)] = dict(rel_err_mean=float(np.mean(np.abs(err)) / ex["W"]),
                                   rel_err_p95=float(np.quantile(np.abs(err), 0.95) / ex["W"]),
                                   bias=float(err.mean()), sd=float(arr.std(ddof=1)),
                                   cpu_s_per_rep=v["time_s"] / REPS)
            red = reduced_mc_W(env, ipi, 100000, rng)
            # MC-p*
            # declared cut order: N = 128 first, then R = 1e4 (kept only where the HA3
            # criterion needs it: the near-cap U_c mechanisms of the validation envs)
            if N >= 128:
                Rmax = 100
                res["cuts"].append(f"{env.name()} {name}: MC-p* R = 1e2 only (N = 128 cut)")
            elif name == "Uc_realizable" and (N, k) in [(10, 4), (10, 6), (14, 5), (14, 9)]:
                Rmax = Rmax_global
            else:
                Rmax = 1000
                res["cuts"].append(f"{env.name()} {name}: MC-p* R = 1e4 cut (R <= 1e3)")
            tp = time.perf_counter()
            reps = []
            for rep in range(REPS):
                if time.process_time() - T0 > BUDGET:
                    res["cuts"].append(f"budget: {env.name()} {name} MC-p* stopped at rep {rep}")
                    break
                reps.append(mc_pstar(env, M, rng, Rmax))
            tp = time.perf_counter() - tp
            mcp = {}
            for R in R_LIST:
                vals = [r[R] for r in reps if R in r]
                if not vals:
                    continue
                ph = np.array([v["p_hat"] for v in vals])
                # an MC binding set is correct if its exact gain ties the exact p* (1e-9):
                # e.g. charged + HOLD has the same gain for y = 0 and y = 1
                def exact_gain(I):
                    grp = ex["L"] if I[0] == 0 else ex["H"]
                    return grp["gains"].get(tuple(I[1:]), -np.inf)
                miss_bind = np.mean([exact_gain(v["binding"]) < ex["p"] - 1e-9 for v in vals])
                dec_exact = ex["p"] <= cap + 1e-12
                wrong = np.mean([(v <= cap) != dec_exact for v in ph])
                mcp[str(R)] = dict(bias=float(ph.mean() - ex["p"]), rmse=float(np.sqrt(((ph - ex["p"]) ** 2).mean())),
                                   binding_missed=float(miss_bind), decision_error=float(wrong),
                                   n_observed_min=int(min(v["n_observed"] for v in vals)),
                                   n_reps=len(vals))
            row = dict(env=env.name(), mech=name, pi=ipi.tolist(), lp_distance=t_lp, W_exact=ex["W"],
                       p_exact=ex["p"], binding_exact=ex["binding"], cap=cap,
                       cap_margin=float(cap - ex["p"]), t_exact_s=t_exact, mc_W=mcW,
                       reduced_mc_W_1e5=red, mc_p=mcp, mc_p_cpu_s=tp,
                       n_infosets_exact=len(ex["L"]["gains"]) + len(ex["H"]["gains"]),
                       cpu_s=time.process_time() - t_start)
            res["rows"].append(row)
            print(row["env"], name, f"W={ex['W']:.5f} p={ex['p']:.5f} margin={row['cap_margin']:+.4f}",
                  {T: round(v["rel_err_mean"], 6) for T, v in mcW.items()},
                  {R: (round(v["bias"], 4), v["decision_error"], v["binding_missed"]) for R, v in mcp.items()},
                  f"{row['cpu_s']:.0f}s", flush=True)
            res["cpu_seconds"] = time.process_time() - T0
            json.dump(res, open(out_path, "w"), indent=1, default=float)
    print("cpu", time.process_time() - T0)


if __name__ == "__main__":
    main()
