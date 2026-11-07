"""Analysis of the E4 frontier files (e4_frontier_{val,d70,e2}.json, whichever exist).
Writes results/analysis_e4_frontier.json; reports/frontier_structure.md quotes it."""
import json
import pathlib
from collections import Counter

import numpy as np

RES = pathlib.Path(__file__).resolve().parent / "results"
out = {}
for name in ("val", "d70", "e2"):
    f = RES / f"e4_frontier_{name}.json"
    if not f.exists():
        continue
    rows = json.load(open(f))["rows"]
    classes, infosets, checks = Counter(), Counter(), Counter()
    envs = []
    for r in rows:
        Wh = r["hand"]["W"]
        lev = [x for x in r["levels"] if x.get("U_F") is not None]
        G = np.array([x["U_F"] / Wh - 1 for x in lev])
        P = np.array([x["pbar"] for x in lev])
        GR = np.array([x["U_R"] / Wh - 1 for x in lev])
        Ginf = r["U_F_inf"] / Wh - 1
        for x in lev:
            cl = []
            for g in x["F"]["groups"]:
                cl.append("corner" if g["at_relaxed_max"] and g["binds"] else ("free" if g["at_relaxed_max"] else
                          ("interior" if g["binds"] else "slack_interior")))
                if g["binds"]:
                    infosets[str(g["binding"])] += 1
            classes["+".join(sorted(cl))] += 1
            a = x["F"]["achieved"]
            checks["exactly_k"] += a["exactly_k"]
            checks["meets"] += a["meets"]
            checks["n"] += 1
        gap = (GR - G)
        real_bind = P[gap > 1e-6]
        dec = np.diff(G)

        def p_needed(frac):
            ok = np.flatnonzero(G >= frac * Ginf - 1e-12)
            return float(P[ok[0]]) if ok.size else None
        envs.append(dict(N=r["N"], k=r["k"], delta=r["delta"], delta_y=r["delta_y"], pz11=r["pz"][1][1],
                         p_hand=r["hand"]["p"], p_uni=r["uni"]["p"], p_top=r["p_top"], G_inf=Ginf,
                         G_at_hand=float(np.interp(r["hand"]["p"], P, G)),
                         p_for_50pct=p_needed(0.5), p_for_90pct=p_needed(0.9),
                         realizability_binds_from=float(real_bind.min()) if real_bind.size else None,
                         max_rel_gap_R_F=float(gap.max()),
                         U_F_decreases=int((dec < -1e-7).sum()), max_U_F_decrease=float(min(0, dec.min()))))
    out[name] = dict(n_envs=len(rows), n_levels=checks["n"], classes=dict(classes), binding_infosets=dict(infosets),
                     all_exactly_k=checks["exactly_k"] == checks["n"], all_meet=checks["meets"] == checks["n"],
                     envs=envs)
json.dump(out, open(RES / "analysis_e4_frontier.json", "w"), indent=1)
for name, v in out.items():
    print(name, {k: v[k] for k in ("n_envs", "n_levels", "classes", "binding_infosets", "all_exactly_k", "all_meet")})
    for e in v["envs"]:
        print("  N=%d k=%d d=%.2f dy=%.3f  G_inf %.2f%%  p_hand %.3f  p50 %s p90 %s top %.3f  realiz.binds from %s  maxgap %.1e  Udec %d (%.1e)" % (
            e["N"], e["k"], e["delta"], e["delta_y"], 100 * e["G_inf"], e["p_hand"],
            None if e["p_for_50pct"] is None else round(e["p_for_50pct"], 3),
            None if e["p_for_90pct"] is None else round(e["p_for_90pct"], 3), e["p_top"],
            None if e["realizability_binds_from"] is None else round(e["realizability_binds_from"], 3),
            e["max_rel_gap_R_F"], e["U_F_decreases"], e["max_U_F_decrease"]))
