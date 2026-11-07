"""E4 (part 8): is the relaxed optimum at the hand design's level realizable? For every E2/E3
environment where the saved U_R(cap) exceeds U_F(cap) by more than 1e-6 (relative), test the saved
R point with the LP of Proposition 2. Separates realizability from search shortfall of solve_F."""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import common as C      # noqa: E402
import enf as E         # noqa: E402

J = C.J
rows = []
for f in ("e2_screening.json", "e3_grid.json", "e3_kN.json", "e3_pz.json"):
    for r in json.load(open(C.RES / f))["rows"]:
        gap = (r["cap"]["U_R"] - r["cap"]["U_F"]) / r["hand"]["W"]
        if gap <= 1e-6:
            continue
        env = C.make_env(r["N"], r["k"], r["delta"], r["delta_y"], r["pz"])
        rp = r["cap"]["R_point"]
        sL, sH = rp["t"] / env.nL, (env.k - rp["t"]) / env.nH
        pi = np.clip(np.array([*E.pi_of(env.py[0], sL, rp["aL"]), *E.pi_of(env.py[1], sH, rp["aH"])]), 0, 1)
        t_lp, _ = J.realizability_lp(env, pi)
        rows.append(dict(src=f, N=r["N"], k=r["k"], delta=r["delta"], delta_y=r["delta_y"], pz=r["pz"],
                         rel_gap=gap, R_point_lp_distance=t_lp, R_point_realizable=bool(t_lp <= 1e-7)))
out = dict(n=len(rows), n_R_point_realizable=sum(x["R_point_realizable"] for x in rows), rows=rows)
C.dump(out, "e4h_realizability_at_cap.json")
print({k: v for k, v in out.items() if k != "rows"})
for x in rows:
    if not x["R_point_realizable"]:
        print(x["src"], x["N"], x["k"], x["delta"], x["delta_y"], "gap %.2e lp %.2e" % (x["rel_gap"], x["R_point_lp_distance"]))
