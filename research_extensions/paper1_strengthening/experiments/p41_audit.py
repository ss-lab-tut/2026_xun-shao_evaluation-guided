"""Phase 4.1: audit of the Phase 4 real-data evaluation (reports/phase41_data_model_audit.md).
Phase 4 result files are not modified; everything here is written to new files.

  A. price / cost: price-ratio definitions, the constants that decide (C1'), (C2'), and the price
     ratio at which they would hold with the other frozen constants;
  B. time series: own-lag dependence of y after conditioning on month, z and the common daily state
     (leave-one-out share of households with y = 1); share of the cross-household correlation
     explained by the common daily state; how well y predicts the *simulated* state of charge
     (there is no measured SoC);
  C. fairness and robustness: Stage B re-run with identical inputs under three price / cost
     settings (Phase 4 original; c_b at the wholesale midday ratio; the frozen model prices
     pi = (1, 2.6), c_b = 1.4 with the estimated P_Z), scenarios real, y_iid, y_shift.
Writes results/p41_audit.json."""
import json
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import calib as CA      # noqa: E402
import common as C      # noqa: E402
import enf as E         # noqa: E402
import locus as LC      # noqa: E402
import p4_stageA as PA  # noqa: E402
import p4_stageB as PB  # noqa: E402

J = C.J
S = E.S
AUD = PA.AUD
V = AUD["variants"]["z_main|y_main"]


# ---------------------------------------------------------------- A. price and cost
def price_audit():
    with open(C.EXT / "data_external" / "derived" / "daily_price.csv") as f:
        import csv
        rows = list(csv.DictReader(f))
    ev = np.array([float(r["evening_rrp"]) for r in rows])
    md = np.array([float(r["midday_rrp"]) for r in rows])
    dl = np.array([float(r["daily_rrp"]) for r in rows])
    z = (ev >= V["tau_z"]).astype(int)
    out = dict(unit="A$/MWh (AEMO RRP, 30-minute trading intervals)",
               evening_ratio_hi_lo=float(ev[z == 1].mean() / ev[z == 0].mean()),
               evening_ratio_median_hi_lo=float(np.median(ev[z == 1]) / np.median(ev[z == 0])),
               daily_ratio_on_same_z=float(dl[z == 1].mean() / dl[z == 0].mean()),
               evening_over_midday_mean=float(ev.mean() / md.mean()),
               evening_p90_over_p10=float(np.quantile(ev, 0.9) / np.quantile(ev, 0.1)),
               frozen=dict(PI=list(S.PI), C_BUY=S.C_BUY, V_HOLD=S.V_HOLD, KAPPA=S.KAPPA, GAMMA_N=S.GAMMA_N, DEGR=S.DEGR))
    # which constants decide (C1'), (C2'): slack decomposition at the main calibration
    P = PA.calib_params("main")
    dec = {}
    for kN in (0.3, 0.5, 0.7):
        k = int(round(kN * 20))
        need = dict(C1p=None, C2p=None)
        for ratio in np.round(np.arange(1.0, 4.01, 0.02), 2):
            with CA.patched(ratio):
                env = CA.make_env(20, k, 0.03, P["pL"], P["pH"], P["PZ"])
                cs = [LC.conditions(Gr) for Gr in E.env_groups(env)]
            for key in ("C1p", "C2p"):
                if need[key] is None and all(c[key] >= 0 for c in cs):
                    need[key] = float(ratio)
        with CA.patched(P["ratio"]):
            env = CA.make_env(20, k, 0.03, P["pL"], P["pH"], P["PZ"])
            Gr = E.env_groups(env)[0]
            idx = LC.IDX
            terms = dict(c11H=float(Gr.c[idx[(1, 1, 0, 0)]]), c10H=float(Gr.c[idx[(1, 0, 0, 0)]]),
                         c011S=float(Gr.c[idx[(0, 1, 1, 1)]]), gamma_cb_minus_d=float(E.G * (E.CB - Gr.d)))
        dec[str(kN)] = dict(min_ratio_for=need, terms_at_real_ratio=terms)
    out["conditions_vs_price_ratio"] = dec
    return out


# ---------------------------------------------------------------- B. time series
def series_audit():
    days, hh, z = PB.load()
    months = np.array([d.month for d in days])
    theta = V["y"]["theta_y"]
    out = {}
    for g in ("L", "H"):
        Y = np.array([h["Y"] for h in hh if h["group"] == g])
        y = np.where(np.isnan(Y), np.nan, (Y >= theta).astype(float))
        n = y.shape[0]
        tot = np.nansum(y, 0)
        cnt = np.sum(~np.isnan(y), 0)
        loo = (tot[None, :] - np.nan_to_num(y)) / (cnt[None, :] - (~np.isnan(y)))     # leave-one-out share
        hbin = np.digitize(loo, [1 / 3, 2 / 3])                                          # common daily state, 3 bins
        prev, cur = y[:, :-1], y[:, 1:]
        mo, zz, hb = np.broadcast_to(months[1:], cur.shape), np.broadcast_to(z[1:], cur.shape), hbin[:, 1:]
        ok = ~np.isnan(prev) & ~np.isnan(cur)

        def lag_effect(keys):
            """weighted mean over cells of P(y=1 | prev=1, cell) - P(y=1 | prev=0, cell)."""
            eff, wsum = 0.0, 0.0
            cells = {}
            K = np.stack([k[ok] for k in keys], 1) if keys else np.zeros((ok.sum(), 0))
            p, c = prev[ok], cur[ok]
            for key in map(tuple, np.unique(K, axis=0)):
                m = np.all(K == np.array(key), 1)
                a, b = c[m & (p == 1)], c[m & (p == 0)]
                if len(a) >= 30 and len(b) >= 30:
                    w = m.sum()
                    eff += w * (a.mean() - b.mean())
                    wsum += w
                    cells[str(key)] = float(a.mean() - b.mean())
            return dict(effect=float(eff / wsum) if wsum else None, coverage=float(wsum / ok.sum()), n_cells=len(cells))
        res = dict(none=lag_effect([]), month=lag_effect([mo]), z=lag_effect([zz]), common=lag_effect([hb]),
                   month_common=lag_effect([mo, hb]), month_z_common=lag_effect([mo, zz, hb]))
        # cross-household: share of variance explained by the day, residual pairwise correlation
        mu = np.nanmean(y, 0)
        resid = y - mu[None, :]
        tot_var = np.nanvar(y)
        r = np.nan_to_num(resid)
        cc = np.corrcoef(r)
        iu = np.triu_indices(n, 1)
        cc0 = np.corrcoef(np.nan_to_num(y, nan=np.nanmean(y)))
        res.update(share_var_day=float(np.nanvar(mu) / tot_var), pairwise_corr_raw=float(np.nanmean(cc0[iu])),
                   pairwise_corr_after_day=float(np.nanmean(cc[iu])))
        out[g] = res
    return out


def soc_audit(mechs, n_sub=10):
    """Simulated SoC only (no measured SoC exists): P(x=1 | y_t), P(x=1 | y_{t-1}) under the real
    series and under iid y, for the hand design and Method 3 at k/N = 0.5."""
    days, hh, z = PB.load()
    theta = V["y"]["theta_y"]
    pool = {g: [h for h in hh if h["group"] == g and not np.isnan(h["Y"]).any()] for g in ("L", "H")}
    rng = np.random.default_rng(41)
    E_ = mechs["kN=0.5"]
    P = E_["env"]["params"]
    out = {}
    with CA.patched(P["ratio"], P["c_buy"]):
        env = CA.make_env(20, E_["env"]["k"], E_["env"]["delta"], P["pL"], P["pH"], P["PZ"])
        for name in ("HAND", "M3"):
            mech = {tuple(m): [(p, np.array(c)) for p, c in lot] for m, lot in E_["mechs"][name]}
            for scen in ("real", "y_iid"):
                acc = []
                srng = np.random.default_rng(42)
                for _ in range(n_sub):
                    sL = rng.choice(len(pool["L"]), 10, replace=False)
                    sH = rng.choice(len(pool["H"]), 10, replace=False)
                    members = [pool["L"][i] for i in sL] + [pool["H"][i] for i in sH]
                    gidx = np.array([0] * 10 + [1] * 10)
                    yv, zz = PB.scenario_inputs(scen, members, gidx, z, theta, P, srng)
                    X, REC, REW, ok, miss = PB.sim(env, mech, yv, zz, gidx, srng)
                    acc.append((X[31:], yv[31:], yv[30:-1], zz[31:], REC[31:]))
                X = np.concatenate([a[0] for a in acc]); Yc = np.concatenate([a[1] for a in acc])
                Yp = np.concatenate([a[2] for a in acc]); Z = np.concatenate([a[3] for a in acc])
                R = np.concatenate([a[4] for a in acc])
                out[f"{name}|{scen}"] = dict(
                    P_x1_given_y1=float(X[Yc == 1].mean()), P_x1_given_y0=float(X[Yc == 0].mean()),
                    P_x1_given_yprev1=float(X[Yp == 1].mean()), P_x1_given_yprev0=float(X[Yp == 0].mean()),
                    P_x1_given_y0_z1=float(X[(Yc == 0) & (Z[:, None] == 1)].mean()),
                    P_empty_given_SELL=float(1 - X[R == 1].mean()),
                    P_empty_given_SELL_y0=float(1 - X[(R == 1) & (Yc == 0)].mean()) if ((R == 1) & (Yc == 0)).any() else None)
    return out


# ---------------------------------------------------------------- C. robustness of Stage B to prices / costs
SETTINGS = {"phase4": dict(ratio=None, c_buy=None, PZ=None),
            "cb_wholesale": dict(ratio=None, c_buy="midday", PZ=None),
            "model_prices": dict(ratio=2.6, c_buy=None, PZ=None)}


def robustness():
    out = {}
    base = PA.calib_params("main")
    for name, sset in SETTINGS.items():
        P = dict(base)
        if sset["ratio"] is not None:
            P["ratio"] = sset["ratio"]
        if sset["c_buy"] == "midday":
            P["c_buy"] = V["midday_over_low"]
        orig = PA.calib_params
        PA.calib_params = lambda variant, season=None, P=P: dict(P)
        try:
            mechs = {}
            stA = {}
            for kN in PA.KN:
                r = PA.run("main", None, 0.03, kN, keep_mech=True)
                mechs[f"kN={kN}"] = dict(env=dict(N=PA.N, k=r["k"], delta=0.03, params=r["params"]), mechs=r.pop("mechs"),
                                         pbar=r["pbar"])
                stA[f"kN={kN}"] = dict(B_nonempty=r["B_nonempty"], conditions=r["conditions"], hand_binding=r["hand_binding"],
                                       G={m: r["methods"][m].get("G_vs_hand") for m in r["methods"]},
                                       stage={m: r["methods"][m].get("stage") for m in r["methods"]})
        finally:
            PA.calib_params = orig
        days, hh, z = PB.load()
        months = [d.month for d in days]
        theta = V["y"]["theta_y"]
        pool = {g: [h for h in hh if h["group"] == g and not np.isnan(h["Y"]).any()] for g in ("L", "H")}
        rng = np.random.default_rng(PB.SEED)
        subsets = [(rng.choice(len(pool["L"]), 10, replace=False), rng.choice(len(pool["H"]), 10, replace=False))
                   for _ in range(PB.R)]
        stB = {}
        for scen in ("real", "y_iid", "y_shift"):
            res = PB.run_scenario(scen, "all", days, months, pool, mechs, subsets, z, theta)
            stB[scen] = {}
            for key, rr in res.items():
                hr = np.array(rr["HAND"]["W_day_reps"])
                stB[scen][key] = {m: dict(W_day=x["W_day"], stageA_W=x["stageA_W_per_day"],
                                          diff_vs_hand_per_DER=[float(((np.array(x["W_day_reps"]) - hr) / 20).mean()),
                                                                float(((np.array(x["W_day_reps"]) - hr) / 20).std(ddof=1) / np.sqrt(len(hr)))],
                                          sells_empty=x["sells_empty"], emp_p_all=x["emp_p_all"], emp_p_season=x["emp_p_season"],
                                          model_p=x["model_p"], pbar=x["pbar"])
                                  for m, x in rr.items()}
        out[name] = dict(params=P, stageA=stA, stageB=stB)
        C.dump(mechs, f"p41_mechs_{name}.json")
    return out


if __name__ == "__main__":
    t0 = time.process_time()
    res = dict(price=price_audit(), series=series_audit())
    res["soc_simulated"] = soc_audit(json.load(open(C.RES / "p4_mechs_all.json")))
    res["robustness"] = robustness()
    res["cpu_seconds"] = time.process_time() - t0
    C.dump(res, "p41_audit.json")
    print(json.dumps(res["price"], indent=1)[:2500])
    print(json.dumps(res["series"], indent=1))
    print(json.dumps(res["soc_simulated"], indent=1))
    for name, o in res["robustness"].items():
        print(name, {k: (v["B_nonempty"], v["conditions"]["C1p"], v["conditions"]["C2p"], v["hand_binding"]) for k, v in o["stageA"].items()})
        for scen, d in o["stageB"].items():
            print("  ", scen, {k: {m: "%+.4f±%.4f" % tuple(x["diff_vs_hand_per_DER"]) for m, x in v.items() if m in ("M2", "M3", "F")} for k, v in d.items()})
    print("cpu", res["cpu_seconds"])
