"""P0-2b: sweep every face of the per-group (pi0, pi1) square on a 241-point grid in the
validation and D70 environments; record where p*_limit > p*_exact (a genuine jump).
P0-5: re-verify the compliance-value numbers 0.6460 / 0.5732 / 0.5517 with the independent
evaluator, at N = 14, k = 9, Delta = 0.03 (validation), from stored pi.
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

OUT = HERE.parents[1] / "results" / "p0_2b_p0_5.json"
AUD = pathlib.Path.home() / "Projects/2026_xun-shao_networked-grids/paper2_self_enforcing_ce/audit"
t0 = time.process_time()

VAL = [J.Env(N, k, d, 0.025) for (N, k) in [(10, 4), (10, 6), (14, 5), (14, 9)] for d in (0.03, 0.05)]
D70 = [J.Env(N, k, d, 0.025) for (N, k) in [(10, 7), (14, 10), (16, 11), (30, 21)] for d in (0.03, 0.05)]
grid = np.linspace(0, 1, 241)
sweep = []
for env in VAL + D70:
    for g in (0, 1):
        jumps = []
        for face, mk in (("pi1=0", lambda u: (u, 0.0)), ("pi1=1", lambda u: (u, 1.0)),
                         ("pi0=0", lambda u: (0.0, u)), ("pi0=1", lambda u: (1.0, u))):
            for u in grid:
                a, b = mk(u)
                ex = J.der_eval(env, g, a, b, "exact")
                li = J.der_eval(env, g, a, b, "limit")
                if li["p"] - ex["p"] > 1e-12:
                    jumps.append(dict(face=face, pi0=a, pi1=b, p_exact=ex["p"], p_limit=li["p"],
                                      bind_exact=ex["binding"], bind_limit=li["binding"]))
        sweep.append(dict(env=env.name(), group="LH"[g], n_face_points=4 * len(grid),
                          n_jump=len(jumps), max_jump=max([j["p_limit"] - j["p_exact"]
                                                           for j in jumps], default=0.0),
                          faces_with_jump=sorted(set(j["face"] for j in jumps)),
                          examples=jumps[:3]))
        print(sweep[-1]["env"], sweep[-1]["group"], sweep[-1]["n_jump"],
              round(sweep[-1]["max_jump"], 6), sweep[-1]["faces_with_jump"])

# P0-5: compliance values
rows = json.load(open(AUD / "phase05/out/p1_realizability.json"))["rows"]
env = J.Env(14, 9, 0.03, 0.025)
cv = {}
for kind in ("val_U", "val_Uc", "val_L1"):
    r = [x for x in rows if x["kind"] == kind and x["N"] == 14 and x["k"] == 9 and "d=0.03" in x["label"]][0]
    ev = J.evaluate(env, r["pi"])
    cv[kind] = dict(pi=r["pi"], realisable=r["realisable"], p=ev["p"], binding=ev["binding"],
                    cv_L=J.compliance_value(env, ev["L"], 0), cv_H=J.compliance_value(env, ev["H"], 1))
b7 = json.load(open(AUD / "phase07/out/binding_points.json"))
cv["phase07_binding_points_N14k9d0.03"] = [x for x in b7 if x["env"] == "N=14 k=9 d=0.03"]
res = dict(meta=dict(date=time.strftime("%Y-%m-%d %H:%M:%S"),
                     code_sha=hashlib.sha256(HERE.read_bytes()).hexdigest()[:16]),
           face_sweep=sweep, compliance_value=cv, cpu_seconds=time.process_time() - t0)
json.dump(res, open(OUT, "w"), indent=1, default=float)
for k, v in cv.items():
    if k.startswith("val"):
        print(k, v["realisable"], round(v["p"], 4), v["binding"], round(v["cv_L"], 5), round(v["cv_H"], 5))
print(cv["phase07_binding_points_N14k9d0.03"])
print("cpu", res["cpu_seconds"])
