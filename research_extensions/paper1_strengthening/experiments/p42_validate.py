"""Phase 4.2, Step 2: validation of the Markov evaluator (reports/phase42_evaluator_validation.md).
  1. independent limit (a = b = p): agreement with jr_core.evaluate (W, p*, every gain) for all
     Phase 4 mechanisms and their history refinements;
  2. Monte Carlo in the Markov model (estimated autocorrelation): welfare per day and the one-shot
     deviation gain by information set (x, z, y_prev, y, rec), estimated on simulated paths with the
     realised-coupling estimator of Stage B, against the exact evaluator;
  3. evaluation time.
Writes results/p42_validation.json."""
import json
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import calib as CA      # noqa: E402
import common as C      # noqa: E402
import enf as E         # noqa: E402
import markov_eval as ME  # noqa: E402

J = C.J
AUD = json.load(open(C.RES / "p4_data_audit.json"))
YA = AUD["variants"]["z_main|y_main"]["y"]
RHO = (YA["L"]["P_y1_given_prev1"] - YA["L"]["P_y1_given_prev0"], YA["H"]["P_y1_given_prev1"] - YA["H"]["P_y1_given_prev0"])


def load_mechs(path):
    out = {}
    for key, E_ in json.load(open(path)).items():
        out[key] = (E_, {name: {tuple(m): [(p, np.array(c)) for p, c in lot] for m, lot in mj} for name, mj in E_["mechs"].items()})
    return out


def iid_limit(mechs):
    res = []
    for key, (E_, ms) in mechs.items():
        P = E_["env"]["params"]
        with CA.patched(P["ratio"], P["c_buy"]):
            env = CA.make_env(20, E_["env"]["k"], E_["env"]["delta"], P["pL"], P["pH"], P["PZ"])
            me = ME.MarkovEnv(env, (P["pL"], P["pH"]), (P["pL"], P["pH"]))
            for name, mech in ms.items():
                ref = J.evaluate(env, np.array(J.induced_pi(env, mech)))
                for lab, M in ((name, ME.Lottery4(me, mech)), (name + "+H1", ME.Lottery4History(me, mech, 1)),
                               (name + "+H0", ME.Lottery4History(me, mech, 0))):
                    t0 = time.perf_counter()
                    ev = ME.evaluate(me, M)
                    dt = time.perf_counter() - t0
                    gerr = 0.0
                    for gl in ("L", "H"):
                        for (x, z, yp, y, rec), v in ev[gl]["gains"].items():
                            if v["prob"] > 0 and (x, z, y, rec) in ref[gl]["gains"]:
                                gerr = max(gerr, abs(v["gain"] - ref[gl]["gains"][(x, z, y, rec)]))
                    res.append(dict(env=key, mech=lab, W=ev["W"], W_ref=ref["W"], dW=abs(ev["W"] - ref["W"]),
                                    p=ev["p"], p_ref=ref["p"], dp=abs(ev["p"] - ref["p"]), max_gain_err=gerr, seconds=dt))
    return res


def simulate(me, mech_sim, T, rng, burn=200):
    """Markov y per household (estimated a, b), Markov z. Returns per-day welfare and path data."""
    n = me.N
    gidx = np.array([0] * me.n[0] + [1] * me.n[1])
    a = np.where(gidx == 0, me.a[0], me.a[1])
    b = np.where(gidx == 0, me.b[0], me.b[1])
    P = me.P
    y = (rng.random(n) < np.where(gidx == 0, me.p_stat[0], me.p_stat[1])).astype(int)
    z = int(rng.random() < P[0, 1] / (P[0, 1] + P[1, 0]))
    x = np.zeros(n, int)
    d = np.array([me.env.degr[g] for g in gidx])
    Xs, Zs, YP, Ys, RECs, REW = [], [], [], [], [], []
    for t in range(T + burn):
        yp = y
        y = (rng.random(n) < np.where(yp == 1, a, b)).astype(int)
        rec = ME.allocate(mech_sim, np.stack([gidx, yp, y], 1), me.k, rng) if z == 1 else np.zeros(n, int)
        C_ = me.k if z == 1 else 0
        rew = np.array([J._base(rec[i], x[i], z, C_, n, d[i]) - J._charge(C_, n) for i in range(n)])
        if t >= burn:
            Xs.append(x.copy()); Zs.append(z); YP.append(yp.copy()); Ys.append(y.copy()); RECs.append(rec.copy()); REW.append(rew)
        x = np.where(rec == 1, 0, np.where((x == 1) | (y == 1), 1, 0))
        z = int(rng.random() < P[z, 1])
    return gidx, np.array(Xs), np.array(Zs), np.array(YP), np.array(Ys), np.array(RECs), np.array(REW), d


def empirical_gains(me, gidx, X, Z, YP, Y, REC, d, horizon=150):
    T, n = Y.shape
    G = J.G
    phi = np.zeros((T + 1, n))
    for t in range(T - 1, -1, -1):
        sell = (Z[t] == 1) & (REC[t] == 1)
        merge = (~sell) & (Y[t] == 1)
        phi[t] = np.where(sell, 1.0, np.where(merge, 0.0, G * phi[t + 1]))
    acc = {}
    for t in range(T - horizon):
        for i in range(n):
            x, z, yp, y, rec = X[t, i], Z[t], YP[t, i], Y[t, i], REC[t, i]
            dev = 1 - rec

            def imm(act):
                Cm = ((me.k - 1 if rec == 1 else me.k) if z == 1 else 0) + act
                return J._base(act, x, z, Cm, me.N, d[i]) - J._charge(Cm, me.N)
            nx = lambda act: 0 if act == 1 else (1 if (x == 1 or y == 1) else 0)
            gain = imm(dev) - imm(rec) + G * (E.CB - d[i]) * phi[t + 1, i] * (nx(dev) - nx(rec))
            s = acc.setdefault((int(gidx[i]), x, z, yp, y, rec), [0.0, 0.0, 0])
            s[0] += gain; s[1] += gain * gain; s[2] += 1
    return {k: (v[0] / v[2], np.sqrt(max(0.0, v[1] / v[2] - (v[0] / v[2]) ** 2) / v[2]), v[2]) for k, v in acc.items()}


def monte_carlo(mechs, T=40000):
    key = "kN=0.5"
    E_, ms = mechs[key]
    P = E_["env"]["params"]
    out = []
    with CA.patched(P["ratio"], P["c_buy"]):
        env = CA.make_env(20, E_["env"]["k"], E_["env"]["delta"], P["pL"], P["pH"], P["PZ"])
        a, b = zip(*(ME.markov_params(p, r) for p, r in zip((P["pL"], P["pH"]), RHO)))
        me = ME.MarkovEnv(env, a, b)
        rule = [r for r in ME.lexicographic_rules() if r.label == "yp=1>y=0>g=0"][0]
        cases = [("HAND", ME.Lottery4(me, ms["HAND"]), ME.Lottery4Sim(ms["HAND"])),
                 ("M3", ME.Lottery4(me, ms["M3"]), ME.Lottery4Sim(ms["M3"])),
                 ("M3+H1", ME.Lottery4History(me, ms["M3"], 1), ME.Lottery4Sim(ms["M3"], 1)),
                 ("prio:" + rule.label, rule, rule)]
        for name, M, Msim in cases:
            ev = ME.evaluate(me, M)
            rng = np.random.default_rng(4242)
            gidx, X, Z, YP, Y, REC, REW, d = simulate(me, Msim, T, rng)
            w = REW.sum(1)
            nb = 40
            bm = w[: len(w) // nb * nb].reshape(nb, -1).mean(1)
            emp = empirical_gains(me, gidx, X, Z, YP, Y, REC, d)
            comp = []
            for (g, x, z, yp, y, rec), (mu, se, cnt) in emp.items():
                gl = "LH"[g]
                ex = ev[gl]["gains"].get((x, z, yp, y, rec))
                if ex is not None and cnt >= 2000:
                    comp.append(dict(I=[gl, x, z, yp, y, rec], emp=mu, se=se, n=cnt, exact=ex["gain"], z_score=(mu - ex["gain"]) / max(se, 1e-12)))
            out.append(dict(mech=name, W_exact=ev["W"], W_sim=float(w.mean()), W_sim_se=float(bm.std(ddof=1) / np.sqrt(nb)),
                            p_exact=ev["p"], P_charged_exact=ev["P_charged"], P_charged_sim=float(X.mean()),
                            P_empty_sell_exact=ev["P_empty_given_sell"], P_empty_sell_sim=float(1 - X[REC == 1].mean()),
                            gains=comp, max_abs_z=float(max(abs(c["z_score"]) for c in comp)),
                            max_abs_diff=float(max(abs(c["emp"] - c["exact"]) for c in comp))))
            print(name, "W exact %.4f sim %.4f ± %.4f" % (ev["W"], w.mean(), out[-1]["W_sim_se"]),
                  "charged %.3f/%.3f" % (ev["P_charged"], X.mean()), "empty-sell %.3f/%.3f" % (ev["P_empty_given_sell"], out[-1]["P_empty_sell_sim"]),
                  "gains n=%d max|z| %.2f max|diff| %.4f" % (len(comp), out[-1]["max_abs_z"], out[-1]["max_abs_diff"]), flush=True)
    return out


if __name__ == "__main__":
    t0 = time.process_time()
    mechs = load_mechs(C.RES / "p4_mechs_all.json")
    lim = iid_limit(mechs)
    print("iid limit: max dW %.2e max dp %.2e max gain err %.2e, time median %.2fs" % (
        max(r["dW"] for r in lim), max(r["dp"] for r in lim), max(r["max_gain_err"] for r in lim), np.median([r["seconds"] for r in lim])))
    mc = monte_carlo(mechs)
    C.dump(dict(rho_hat=RHO, iid_limit=lim, monte_carlo=mc, cpu_seconds=time.process_time() - t0), "p42_validation.json")
