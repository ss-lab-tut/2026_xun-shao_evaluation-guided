"""Analysis of E2 and E3 (experiment_protocol.md Secs. 3-4). Reads the saved result files only,
writes results/analysis_e2_e3.json. Every number in reports/factor_analysis.md comes from there.

Ratios G_cap / G_inf are used only where G_inf >= 0.5 % (no near-zero denominators)."""
import json
import pathlib
from itertools import permutations, product

import numpy as np

RES = pathlib.Path(__file__).resolve().parent / "results"
MIN_GINF = 0.005
out = {}


def load(name):
    return json.load(open(RES / name))["rows"]


def pct(x):
    return 100.0 * x


# ---------------- E2: factorial effects and Shapley attribution D70-like -> test-like -------------
e2 = load("e2_screening.json")
sizes = sorted({(r["N"], r["k"]) for r in e2})


def lvl(r):
    return (int(r["delta"] > 0.05), int(r["delta_y"] > 0.05), int(r["pz_name"] == "test"))


eff = {}
for key in ("G_cap", "G_inf", "slack"):
    def val(r):
        if key == "slack":
            return abs(r["hand"]["groups"][0]["p"] - r["hand"]["groups"][1]["p"])
        return pct(r[key])
    X = np.array([lvl(r) for r in e2]) * 2 - 1
    y = np.array([val(r) for r in e2])
    D, Y, P = X.T
    e = lambda c: float(y[c > 0].mean() - y[c < 0].mean())
    eff[key] = dict(mean=float(y.mean()), Delta=e(D), delta_y=e(Y), P_Z=e(P), Delta_x_delta_y=e(D * Y),
                    Delta_x_P_Z=e(D * P), delta_y_x_P_Z=e(Y * P), three_way=e(D * Y * P))
    # share of variance explained by main effects (orthogonal design)
    ss_tot = float(((y - y.mean()) ** 2).sum())
    ss_main = sum(len(y) * (eff[key][f] / 2) ** 2 for f in ("Delta", "delta_y", "P_Z"))
    ss_size = 0.0
    for s in sizes:
        m = np.array([(r["N"], r["k"]) == s for r in e2])
        ss_size += m.sum() * (y[m].mean() - y.mean()) ** 2
    eff[key]["share_main_effects"] = ss_main / ss_tot
    eff[key]["share_size"] = ss_size / ss_tot
out["e2_effects_pp"] = eff

# retention only where G_inf is not small
ret = [r["G_cap"] / r["G_inf"] for r in e2 if r["G_inf"] >= MIN_GINF]
out["e2_retention_range"] = [min(ret), max(ret)]

# Shapley attribution of G_cap(test-like) - G_cap(D70-like) per size
shap = []
for s in sizes:
    tab = {lvl(r): pct(r["G_cap"]) for r in e2 if (r["N"], r["k"]) == s}
    tabi = {lvl(r): pct(r["G_inf"]) for r in e2 if (r["N"], r["k"]) == s}
    res = {}
    for name, T in (("G_cap", tab), ("G_inf", tabi)):
        phi = np.zeros(3)
        for perm in permutations(range(3)):
            cur = [0, 0, 0]
            for f in perm:
                before = T[tuple(cur)]
                cur[f] = 1
                phi[f] += T[tuple(cur)] - before
        phi /= 6
        res[name] = dict(total=T[(1, 1, 1)] - T[(0, 0, 0)], Delta=phi[0], delta_y=phi[1], P_Z=phi[2],
                         d70_like=T[(0, 0, 0)], test_like=T[(1, 1, 1)])
    shap.append(dict(N=s[0], k=s[1], **res))
out["e2_shapley_pp"] = shap

# hand design: which group / information set binds
out["e2_hand_binding"] = sorted({("L" if r["hand"]["groups"][0]["p"] >= r["hand"]["groups"][1]["p"] else "H")
                                 + str(r["hand"]["groups"][0 if r["hand"]["groups"][0]["p"] >= r["hand"]["groups"][1]["p"] else 1]["binding"])
                                 for r in e2})

# ---------------- E3 grid: additivity in (Delta, delta_y), relation to slack ----------------
grid = load("e3_grid.json")
g_out = {}
for pzname in ("def", "test"):
    rows = [r for r in grid if (r["pz"][1][1] > 0.675) == (pzname == "test")]
    Ds = sorted({r["delta"] for r in rows})
    Ys = sorted({r["delta_y"] for r in rows})
    M = {key: np.array([[next(pct(r[key]) for r in rows if r["delta"] == d and r["delta_y"] == y)
                         for y in Ys] for d in Ds]) for key in ("G_cap", "G_inf")}
    S = np.array([[next(r["decomp"]["slack_hand"] for r in rows if r["delta"] == d and r["delta_y"] == y)
                   for y in Ys] for d in Ds])
    two = {}
    for key, A in list(M.items()) + [("slack", S)]:
        mu = A.mean()
        row = A.mean(axis=1, keepdims=True) - mu
        col = A.mean(axis=0, keepdims=True) - mu
        inter = A - mu - row - col
        ss = ((A - mu) ** 2).sum()
        two[key] = dict(share_additive=float(1 - (inter ** 2).sum() / ss), max_abs_interaction=float(np.abs(inter).max()),
                        range=[float(A.min()), float(A.max())])
    # G_cap against slack: linear fit and residual
    x, y = S.ravel(), M["G_cap"].ravel()
    b = np.polyfit(x, y, 1)
    resid = y - np.polyval(b, x)
    # counterexamples to "larger slack -> larger G_cap": pairs with slack larger but G_cap smaller
    order = np.argsort(x)
    viol = [(float(x[i]), float(y[i]), float(x[j]), float(y[j])) for a_, i in enumerate(order) for j in order[a_ + 1:]
            if x[j] > x[i] + 1e-3 and y[j] < y[i] - 0.05]
    # who gains: share of the welfare change by group (H = the group with slack at the hand design)
    shares = []
    for r in rows:
        dL, dH = r["decomp"]["L"]["dW"], r["decomp"]["H"]["dW"]
        tot = dL + dH
        if abs(tot) > 1e-9:
            shares.append(dict(delta=r["delta"], delta_y=r["delta_y"], share_H=dH / tot,
                               binding=r["decomp"]["binding_group_hand"], dW_split=r["decomp"]["L"]["dW_split"] + r["decomp"]["H"]["dW_split"],
                               dW_y=r["decomp"]["L"]["dW_y"] + r["decomp"]["H"]["dW_y"]))
    g_out[pzname] = dict(Delta=Ds, delta_y=Ys, G_cap=M["G_cap"].tolist(), G_inf=M["G_inf"].tolist(),
                         slack=S.tolist(), two_way=two, fit_Gcap_on_slack=dict(slope=float(b[0]), intercept=float(b[1]),
                         r2=float(1 - (resid ** 2).sum() / ((y - y.mean()) ** 2).sum()), max_abs_resid=float(np.abs(resid).max())),
                         slack_order_violations=viol[:10], n_slack_order_violations=len(viol),
                         binding_groups=sorted({s_["binding"] for s_ in shares}),
                         share_H=dict(min=min(s_["share_H"] for s_ in shares), max=max(s_["share_H"] for s_ in shares)),
                         zero_slack_cell=dict(G_cap=float(M["G_cap"][0, 0]), G_inf=float(M["G_inf"][0, 0]),
                                              slack=float(S[0, 0])))
out["e3_grid"] = g_out

# ---------------- E3 k/N ----------------
kn = load("e3_kN.json")
out["e3_kN"] = [dict(N=r["N"], k=r["k"], kN=r["kN"], delta=r["delta"], delta_y=r["delta_y"],
                     pz11=r["pz"][1][1], G_cap=pct(r["G_cap"]), G_inf=pct(r["G_inf"]),
                     retention=(r["G_cap"] / r["G_inf"]) if r["G_inf"] >= MIN_GINF else None,
                     slack=r["decomp"]["slack_hand"], binding=r["decomp"]["binding_group_hand"])
                for r in kn]

# ---------------- E3 P_Z ----------------
pz = load("e3_pz.json")
pzr = []
for r in pz:
    P = np.array(r["pz"])
    stat1 = P[0, 1] / (P[0, 1] + P[1, 0])
    pzr.append(dict(delta=r["delta"], delta_y=r["delta_y"], p01=float(P[0, 1]), p11=float(P[1, 1]),
                    stationary_high=float(stat1), G_cap=pct(r["G_cap"]), G_inf=pct(r["G_inf"]),
                    retention=(r["G_cap"] / r["G_inf"]) if r["G_inf"] >= MIN_GINF else None,
                    slack=r["decomp"]["slack_hand"], p_hand=r["hand"]["p"]))
out["e3_pz"] = pzr
for d in (0.03, 0.10):
    rr = [x for x in pzr if abs(x["delta"] - d) < 1e-9]
    X = np.array([[1, x["stationary_high"], x["p11"]] for x in rr])
    for key in ("G_inf", "G_cap"):
        y = np.array([x[key] for x in rr])
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        r2 = 1 - ((y - X @ coef) ** 2).sum() / ((y - y.mean()) ** 2).sum()
        out.setdefault("e3_pz_fit", {})[f"{key}_delta{d}"] = dict(coef_const_stathigh_p11=coef.tolist(), r2=float(r2))

json.dump(out, open(RES / "analysis_e2_e3.json", "w"), indent=1)
print(json.dumps({k: out[k] for k in ("e2_effects_pp", "e2_retention_range", "e2_hand_binding")}, indent=1))
for s in shap:
    print("Shapley", s["N"], s["k"], {k: round(v, 3) for k, v in s["G_cap"].items()})
for k_, v in g_out.items():
    print(k_, json.dumps(v["two_way"]), v["fit_Gcap_on_slack"], "violations", v["n_slack_order_violations"],
          v["share_H"], v["binding_groups"], v["zero_slack_cell"])
for x in out["e3_kN"]:
    print("kN", x["k"], x["delta"], x["delta_y"], x["pz11"], round(x["G_cap"], 3), round(x["G_inf"], 3),
          None if x["retention"] is None else round(x["retention"], 3), round(x["slack"], 4), x["binding"])
print(json.dumps(out["e3_pz_fit"], indent=1))

# ---------------- piecewise description: G_cap linear in slack below saturation ----------------
pw = {}
for pzname, v in g_out.items():
    Gc, Gi, S = np.array(v["G_cap"]), np.array(v["G_inf"]), np.array(v["slack"])
    rho = Gc / Gi
    m = rho < 0.85
    b = np.polyfit(S[m], Gc[m], 1)
    res = Gc[m] - np.polyval(b, S[m])
    order = np.argsort(S[m])
    xs, ys = S[m][order], Gc[m][order]
    viol = sum(1 for i in range(len(xs)) for j in range(i + 1, len(xs)) if xs[j] > xs[i] + 1e-3 and ys[j] < ys[i] - 0.05)
    pw[pzname] = dict(n_unsaturated=int(m.sum()), slope_pp_per_unit_slack=float(b[0]), intercept_pp=float(b[1]),
                      r2=float(1 - (res ** 2).sum() / ((Gc[m] - Gc[m].mean()) ** 2).sum()),
                      max_abs_resid_pp=float(np.abs(res).max()), order_violations_unsaturated=viol,
                      retention_max=float(rho.max()), n_saturated=int((~m).sum()),
                      slack_coef_Delta=float(np.polyfit(v["Delta"], S[:, 0], 1)[0]),
                      slack_coef_delta_y=float(np.polyfit(v["delta_y"], S[0, :], 1)[0]))
out["e3_grid_piecewise"] = pw
json.dump(out, open(RES / "analysis_e2_e3.json", "w"), indent=1)
print(json.dumps(pw, indent=1))
