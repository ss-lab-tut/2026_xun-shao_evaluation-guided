"""Post-hoc analysis of e4_frontier_e2.json: does Delta / delta_y move the frontier, or only the
hand design's position on it?  (Observation only; no new computation.)
For each (N, k, P_Z) the four (Delta, delta_y) environments are compared on the normalized frontier
Phi(pbar) = U_F(pbar) / U_F(inf).  p_eq is the enforcement level at which the pooled frontier reaches
W_hand / U_F(inf), i.e. the level at which an optimal design matches the hand design's welfare.
Writes results/analysis_e4_frontier_shift.json."""
import json
import pathlib
from collections import defaultdict

import numpy as np

RES = pathlib.Path(__file__).resolve().parent / "results"
rows = json.load(open(RES / "e4_frontier_e2.json"))["rows"]
e2 = {(r["N"], r["k"], r["delta"], r["delta_y"], r["pz"][1][1]): r for r in json.load(open(RES / "e2_screening.json"))["rows"]}

grp = defaultdict(list)
for r in rows:
    lev = [x for x in r["levels"] if x.get("U_F") is not None]
    P = np.array([x["pbar"] for x in lev])
    Phi = np.array([x["U_F"] for x in lev]) / r["U_F_inf"]
    grp[(r["N"], r["k"], r["pz"][1][1])].append(dict(r=r, P=P, Phi=Phi))

out, envs = {}, []
for key, v in sorted(grp.items()):
    lo, hi = max(x["P"][0] for x in v), min(x["P"][-1] for x in v)
    grid = np.linspace(lo, hi, 200)
    curves = np.array([np.interp(grid, x["P"], x["Phi"]) for x in v])
    # pooled frontier: at each pbar take the mean of the curves that cover it
    allP = np.unique(np.concatenate([x["P"] for x in v]))
    pooled = np.array([np.mean([np.interp(p, x["P"], x["Phi"]) for x in v if x["P"][0] <= p <= x["P"][-1]]) for p in allP])
    pooled = np.maximum.accumulate(pooled)
    for x in v:
        r = x["r"]
        h = r["hand"]["W"] / r["U_F_inf"]
        p_eq = float(np.interp(h, pooled, allP)) if pooled[0] <= h else None
        rec = e2[(r["N"], r["k"], r["delta"], r["delta_y"], r["pz"][1][1])]
        gp = [g["p"] for g in rec["hand"]["groups"]]
        # G_cap predicted from the pooled frontier and the hand design's own (p_hand, W_hand)
        cap = min(1.02 * r["hand"]["p"], r["hand"]["p"] + 0.005)
        G_pooled = float(np.interp(cap, allP, pooled)) / h - 1
        envs.append(dict(N=r["N"], k=r["k"], pz11=r["pz"][1][1], delta=r["delta"], delta_y=r["delta_y"], G_cap_pooled=G_pooled,
                         p_hand=r["hand"]["p"], p_eq=p_eq, waste=None if p_eq is None else r["hand"]["p"] - p_eq,
                         slack=gp[0] - gp[1], W_hand_over_Uinf=h, G_cap=rec["G_cap"], G_inf=rec["G_inf"]))
    out[str(key)] = dict(overlap=[float(lo), float(hi)], max_spread_Phi_on_overlap=float((curves.max(0) - curves.min(0)).max()),
                         spread_W_hand_over_Uinf=float(np.ptp([x["r"]["hand"]["W"] / x["r"]["U_F_inf"] for x in v])))

ok = [e for e in envs if e["waste"] is not None]
w, s, g = (np.array([e[k] for e in ok]) for k in ("waste", "slack", "G_cap"))
fit = lambda x, y: (np.polyfit(x, y, 1).tolist(), float(np.corrcoef(x, y)[0, 1] ** 2))
summary = dict(n_envs=len(envs), n_with_p_eq=len(ok),
               max_spread_Phi=max(o["max_spread_Phi_on_overlap"] for o in out.values()),
               max_spread_W_hand_over_Uinf=max(o["spread_W_hand_over_Uinf"] for o in out.values()),
               waste_range=[float(w.min()), float(w.max())],
               waste_vs_slack=fit(s, w),
               max_abs_G_cap_pooled_minus_G_cap=float(max(abs(e["G_cap_pooled"] - e["G_cap"]) for e in envs)), G_cap_vs_waste=fit(w, g), G_cap_vs_slack=fit(s, g))
json.dump(dict(summary=summary, groups=out, envs=envs), open(RES / "analysis_e4_frontier_shift.json", "w"), indent=1)
print(json.dumps(summary, indent=1))
for k, o in out.items():
    print(k, o)
for e in envs:
    print("N=%d k=%d pz11=%.2f d=%.2f dy=%.3f p_hand %.3f p_eq %s waste %s slack %.4f G_cap %.2f%%" % (
        e["N"], e["k"], e["pz11"], e["delta"], e["delta_y"], e["p_hand"],
        None if e["p_eq"] is None else round(e["p_eq"], 4), None if e["waste"] is None else round(e["waste"], 4),
        e["slack"], 100 * e["G_cap"]))
