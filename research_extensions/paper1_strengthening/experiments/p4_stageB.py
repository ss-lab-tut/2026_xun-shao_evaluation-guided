"""Phase 4, Stage B (phase4_protocol.md Sec. 4): the mechanisms constructed in Stage A, run on the real
daily series (Ausgrid y_it, AEMO z_t) for one year, with compliant households.
Usage: p4_stageB.py [pilot|all]. Reads results/p4_mechs_{which}.json. Writes results/p4_stageB_{which}.json.

Empirical one-shot deviation gain: recommendations do not depend on x, so a single deviation leaves
all future recommendations unchanged and the payoff difference of the two continuation paths
(next-day x = 1 vs 0) is (c_b - d) times the realised discounted indicator that the paths are
separated by a SELL before they merge (Proposition 3). phi_hat is computed backwards on the realised
path; the gain at (i, t) is c_I(i, t) + gamma (c_b - d) phi_hat_{t+1} (x'_dev - x'_rec). Averages by
information set (x, z, y, rec), by group and by season; only sets with >= MIN_COUNT occurrences.

Scenarios (attribution, added after the pilot; phase4_protocol.md change log):
  real       real y_it and real z_t
  iid_check  y iid Bernoulli(p_g), z a Markov chain with the estimated P_Z (should reproduce Stage A)
  z_markov   real y_it, z replaced by a Markov chain with P_Z (removes price-PV dependence, z's
             seasonality and non-Markov structure)
  y_shift    each household's real y series circularly shifted by an independent random offset, real z
             (keeps each household's marginal and autocorrelation, breaks common weather shocks and
             the alignment with z; seasonality is shifted too)
  y_iid      y iid Bernoulli(p_g), real z (removes all PV dependence)"""
import csv
import datetime as dt
import json
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import calib as CA      # noqa: E402
import common as C      # noqa: E402
import enf as E         # noqa: E402

J = C.J
DER = C.EXT / "data_external" / "derived"
AUD = json.load(open(C.RES / "p4_data_audit.json"))
V = AUD["variants"]["z_main|y_main"]
SEED, R = 4040, 40
BURN, START_MAX, MIN_COUNT = 30, 245, 500
SEASON_OF = {m: s for s, ms in dict(winter=(7, 8, 9), spring=(10, 11, 12), summer=(1, 2, 3), autumn=(4, 5, 6)).items() for m in ms}


def load():
    with open(DER / "daily_pv_yield.csv") as f:
        r = csv.reader(f)
        head = next(r)
        days = [dt.date.fromisoformat(d) for d in head[5:]]
        hh = []
        for row in r:
            if row[4] != "1":
                continue
            Y = np.array([float(v) if v != "" else np.nan for v in row[5:]])
            hh.append(dict(customer=int(row[0]), group=row[3], Y=Y))
    with open(DER / "daily_price.csv") as f:
        ev = np.array([float(row["evening_rrp"]) for row in csv.DictReader(f)])
    z = (ev >= V["tau_z"]).astype(int)
    return days, hh, z


def sim(env, mech, yv, z, gidx, rng):
    """yv: days x N binary; gidx: group of each DER (0/1). Returns arrays over days x N."""
    T, n = yv.shape
    d = np.array([env.degr[g] for g in gidx])
    x = np.zeros(n, int)
    X, REC, REW = np.zeros((T, n), int), np.zeros((T, n), int), np.zeros((T, n))
    order = [np.flatnonzero(gidx == 0), np.flatnonzero(gidx == 1)]
    ok_k, missing_profile = True, 0
    for t in range(T):
        X[t] = x
        rec = np.zeros(n, int)
        if z[t] == 1:
            yL, yH = yv[t, order[0]], yv[t, order[1]]
            m = (int(yL.sum()), int(yH.sum()))
            lot = mech.get(m)
            if lot is None:
                missing_profile += 1
                lot = []
            u, acc, cnt = rng.random(), 0.0, None
            for pr, c in lot:
                acc += pr
                if u <= acc:
                    cnt = c
                    break
            if cnt is None and lot:
                cnt = lot[-1][1]
            if cnt is not None:
                pools = [order[0][yL == 0], order[0][yL == 1], order[1][yH == 0], order[1][yH == 1]]
                for tau in range(4):
                    if cnt[tau] > 0:
                        rec[rng.choice(pools[tau], size=cnt[tau], replace=False)] = 1
            ok_k &= int(rec.sum()) == env.k
        C_ = env.k if z[t] == 1 else 0
        for i in range(n):
            REW[t, i] = J._base(rec[i], x[i], z[t], C_, env.N, d[i]) - J._charge(C_, env.N)
        REC[t] = rec
        x = np.where(rec == 1, 0, np.where((x == 1) | (yv[t] == 1), 1, 0))
    return X, REC, REW, ok_k, missing_profile


def gains(env, X, REC, yv, z, gidx, months):
    T, n = yv.shape
    G = J.G
    phi = np.zeros((T + 1, n))
    for t in range(T - 1, -1, -1):
        sell = (z[t] == 1) & (REC[t] == 1)
        merge = (~sell) & (yv[t] == 1)
        phi[t] = np.where(sell, 1.0, np.where(merge, 0.0, G * phi[t + 1]))
    out = {}
    for t in range(BURN, min(START_MAX, T - 1) + 1):
        for i in range(n):
            g, x, y, rec, zz = gidx[i], X[t, i], yv[t, i], REC[t, i], z[t]
            dgr = env.degr[g]
            dev = 1 - rec

            def imm(a):
                Cm = ((env.k - 1 if rec == 1 else env.k) if zz == 1 else 0) + a
                return J._base(a, x, zz, Cm, env.N, dgr) - J._charge(Cm, env.N)
            nx = lambda a: 0 if a == 1 else (1 if (x == 1 or y == 1) else 0)
            gain = imm(dev) - imm(rec) + G * (E.CB - dgr) * phi[t + 1, i] * (nx(dev) - nx(rec))
            for key in ((g, x, zz, y, rec, "all"), (g, x, zz, y, rec, SEASON_OF[months[t]])):
                s = out.setdefault(key, [0.0, 0.0, 0])
                s[0] += gain
                s[1] += gain * gain
                s[2] += 1
    return out


def model_gains(env, mech):
    pi = np.array(J.induced_pi(env, {tuple(m): lot for m, lot in mech.items()}))
    res = {}
    for g in (0, 1):
        ev = J.der_eval(env, g, pi[2 * g], pi[2 * g + 1], mode="exact")
        for I, v in ev["gains"].items():
            res[(g,) + tuple(I)] = float(v)
    return res, pi


def main(which):
    t0 = time.process_time()
    days, hh, z = load()
    months = [d.month for d in days]
    theta = V["y"]["theta_y"]
    pool = {"L": [h for h in hh if h["group"] == "L" and not np.isnan(h["Y"]).any()],
            "H": [h for h in hh if h["group"] == "H" and not np.isnan(h["Y"]).any()]}
    mechs = json.load(open(C.RES / f"p4_mechs_{which}.json"))
    rng = np.random.default_rng(SEED)
    subsets = [(rng.choice(len(pool["L"]), 10, replace=False), rng.choice(len(pool["H"]), 10, replace=False))
               for _ in range(R if which == "all" else 4)]
    out = dict(pool_sizes={g: len(v) for g, v in pool.items()}, n_days=len(days), P_z1=float(z.mean()), envs={})
    for scen in SCENARIOS:
        out["envs"][scen] = run_scenario(scen, which, days, months, pool, mechs, subsets, z, theta)
    out["cpu_seconds"] = time.process_time() - t0
    C.dump(out, f"p4_stageB_{which}.json")


SCENARIOS = ("real", "iid_check", "z_markov", "y_shift", "y_iid")


def scenario_inputs(scen, members, gidx, z_real, theta, P, rng):
    T = len(z_real)
    yv = np.array([(m["Y"] >= theta).astype(int) for m in members]).T
    z = z_real
    if scen in ("iid_check", "z_markov"):
        PZ = np.asarray(P["PZ"])
        z = np.zeros(T, int)
        z[0] = int(rng.random() < PZ[0, 1] / (PZ[0, 1] + PZ[1, 0]))
        for t in range(1, T):
            z[t] = int(rng.random() < PZ[z[t - 1], 1])
    if scen in ("iid_check", "y_iid"):
        p = np.where(gidx == 0, P["pL"], P["pH"])
        yv = (rng.random((T, len(gidx))) < p).astype(int)
    if scen == "y_shift":
        yv = np.stack([np.roll(yv[:, i], int(rng.integers(0, T))) for i in range(len(gidx))], 1)
    return yv, z


def run_scenario(scen, which, days, months, pool, mechs, subsets, z_real, theta):
    res_all = {}
    for key, E_ in mechs.items():
        P = E_["env"]["params"]
        with CA.patched(P["ratio"], P["c_buy"]):
            env = CA.make_env(E_["env"]["N"], E_["env"]["k"], E_["env"]["delta"], P["pL"], P["pH"], P["PZ"])
            res = {}
            for name, mj in E_["mechs"].items():
                mech = {tuple(m): [(p, np.array(c)) for p, c in lot] for m, lot in mj}
                mg, pi_ind = model_gains(env, mech)
                ev = J.evaluate(env, pi_ind)
                acc = {}
                stats = dict(W_day=[], W_day_L=[], W_day_H=[], soc=[], sells_L=[], sells_H=[], sells_empty=[],
                             degr_cost_L=[], degr_cost_H=[], ok_k=True, missing_profiles=0,
                             real_P_sell_given_y=[])
                srng = np.random.default_rng(SEED + 1)
                for sL, sH in subsets:
                    members = [pool["L"][i] for i in sL] + [pool["H"][i] for i in sH]
                    gidx = np.array([0] * 10 + [1] * 10)
                    yv, z = scenario_inputs(scen, members, gidx, z_real, theta, P, srng)
                    X, REC, REW, ok_k, miss = sim(env, mech, yv, z, gidx, srng)
                    sl = slice(BURN, None)
                    stats["W_day"].append(float(REW[sl].sum(1).mean()))
                    stats["W_day_L"].append(float(REW[sl][:, gidx == 0].mean()))
                    stats["W_day_H"].append(float(REW[sl][:, gidx == 1].mean()))
                    stats["soc"].append(float(X[sl].mean()))
                    zz = z[sl] == 1
                    stats["sells_L"].append(float(REC[sl][:, gidx == 0].sum() / 10 * 365 / (len(days) - BURN)))
                    stats["sells_H"].append(float(REC[sl][:, gidx == 1].sum() / 10 * 365 / (len(days) - BURN)))
                    stats["sells_empty"].append(float(((REC[sl] == 1) & (X[sl] == 0)).sum() / max(1, REC[sl].sum())))
                    stats["degr_cost_L"].append(float((REC[sl][:, gidx == 0] * X[sl][:, gidx == 0]).sum() * env.degr[0] / 10))
                    stats["degr_cost_H"].append(float((REC[sl][:, gidx == 1] * X[sl][:, gidx == 1]).sum() * env.degr[1] / 10))
                    ps = []
                    for g in (0, 1):
                        for y in (0, 1):
                            msk = (gidx[None, :] == g) & (yv == y) & (z[:, None] == 1)
                            ps.append(float(REC[msk].mean()) if msk.any() else None)
                    stats["real_P_sell_given_y"].append(ps)
                    stats["ok_k"] &= ok_k
                    stats["missing_profiles"] += miss
                    for kk, s in gains(env, X, REC, yv, z, gidx, months).items():
                        a = acc.setdefault(kk, [0.0, 0.0, 0])
                        a[0] += s[0]; a[1] += s[1]; a[2] += s[2]
                emp = []
                for (g, x, zz, y, rec, season), (s1, s2, n) in acc.items():
                    mu = s1 / n
                    sd = np.sqrt(max(0.0, s2 / n - mu * mu))
                    emp.append(dict(group="LH"[g], x=x, z=zz, y=y, rec=rec, season=season, n=n, mean=mu, sd=sd,
                                    model=mg.get((g, x, zz, y, rec))))
                big = [e for e in emp if e["n"] >= MIN_COUNT]
                allyr = [e for e in big if e["season"] == "all"]
                seas = [e for e in big if e["season"] != "all"]
                summ = {k: float(np.mean(v)) for k, v in stats.items() if isinstance(v, list) and v and not isinstance(v[0], list)}
                summ["real_P_sell_given_y"] = np.nanmean(np.array(stats["real_P_sell_given_y"], dtype=float), 0).tolist()
                res[name] = dict(stageA_W_per_day=ev["W"], stageA_p=ev["p"], design_pi=pi_ind.tolist(),
                                 ok_k=bool(stats["ok_k"]), missing_profiles=stats["missing_profiles"], **summ,
                                 W_day_sd=float(np.std(stats["W_day"])), W_day_reps=stats["W_day"],
                                 emp_p_all=max([e["mean"] for e in allyr], default=None),
                                 emp_p_all_argmax=max(allyr, key=lambda e: e["mean"]) if allyr else None,
                                 emp_p_season=max([e["mean"] for e in seas], default=None),
                                 emp_p_season_argmax=max(seas, key=lambda e: e["mean"]) if seas else None,
                                 model_p=float(max(0.0, max(mg.values()))), pbar=E_["pbar"], empirical=emp)
                print(which, scen, key, name, "W/day %.3f (A %.3f)" % (summ["W_day"], ev["W"]), "soc %.2f" % summ["soc"],
                      "sells L/H %.0f/%.0f" % (summ["sells_L"], summ["sells_H"]), "empty-sell %.2f" % summ["sells_empty"],
                      "p_model %.3f p_emp %.3f p_emp_season %.3f pbar %.3f" % (res[name]["model_p"], res[name]["emp_p_all"] or np.nan,
                                                                           res[name]["emp_p_season"] or np.nan, E_["pbar"]), flush=True)
        res_all[key] = res
    return res_all


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "pilot")
