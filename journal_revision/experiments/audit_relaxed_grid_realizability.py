"""Audit (no search, no new experiment): are the relaxed grid maxima realizable?

For each of the 16 Experiment B environments, takes the relaxed grid maximizer at
pbar = inf (exp_b_merged.json, level "inf", U_R_grid_pi) and tests it with the
realizability LP of Proposition 2 (src/jr_core.py). Realizable iff t* <= 1e-7.
Writes results/audit_relaxed_grid_realizability.json (new file).

Also re-tests, with the same LP, the frozen U points of the original study (validation 8 and
test 8; stored in the existing phase05 audit, p1_realizability.json). This is a mathematical
audit of reported values: test parameters enter only the LP (N, k, delta_y), nothing is tuned.

Context: reports/residual_risks_and_open_problems.md (O5) and p0_math_final_report.md say the
relaxed maximizer was unrealizable in "16/16" environments. That count refers to the frozen U
points (validation + test). Experiment B's own grid (validation + D70) is a different set of
16; this audit records both counts. The original reports are not edited.
"""
import json
import pathlib
import sys
import time

import numpy as np

HERE = pathlib.Path(__file__).resolve()
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
import jr_core as J  # noqa: E402

PHASE05 = pathlib.Path.home() / ("Projects/2026_xun-shao_networked-grids/paper2_self_enforcing_ce/"
                                 "audit/phase05/out/p1_realizability.json")

T0 = time.process_time()
rows = []
for e in json.load(open(ROOT / "results" / "exp_b_merged.json"))["envs"]:
    lv = [l for l in e["levels"] if l["level"] == "inf"][0]
    env = J.Env(e["N"], e["k"], e["delta"], 0.025)
    pi = np.array(lv["U_R_grid_pi"])
    t, _ = J.realizability_lp(env, pi)
    achieved = max(lv["L_F_grid"], lv["bnb_F"]["lb"])
    rows.append(dict(env=e["env"], kN=e["kN"], pi=pi.tolist(), lp_distance=float(t),
                     realizable=bool(t <= 1e-7), U_R_grid=lv["U_R_grid"],
                     achieved_realizable=achieved, bnb_R_ub=lv["bnb_R"]["ub"]))
frozen = []
for r in json.load(open(PHASE05))["rows"]:
    if r["kind"] not in ("val_U", "test_U"):
        continue
    env = J.Env(r["N"], r["k"], 0.05, r["delta_y"])     # the LP does not depend on delta
    t, _ = J.realizability_lp(env, np.array(r["pi"]))
    frozen.append(dict(label=r["label"], kind=r["kind"], lp_distance=float(t),
                       realizable=bool(t <= 1e-7), phase05_realisable=r["realisable"],
                       phase05_dist=r["dist"]))
out = dict(frozen_U=dict(n=len(frozen), n_unrealizable=sum(not f["realizable"] for f in frozen),
                         agrees_with_phase05=all(f["realizable"] == f["phase05_realisable"] for f in frozen),
                         rows=frozen),
           expB_grid=dict(n=len(rows), n_unrealizable=sum(not r["realizable"] for r in rows)),
           n=len(rows), n_unrealizable=sum(not r["realizable"] for r in rows),
           realizable_envs=[r["env"] for r in rows if r["realizable"]],
           cpu_seconds=time.process_time() - T0,
           date=time.strftime("%Y-%m-%d %H:%M:%S"), rows=rows)
json.dump(out, open(ROOT / "results" / "audit_relaxed_grid_realizability.json", "w"), indent=1)
print("frozen U points:", {k: v for k, v in out["frozen_U"].items() if k != "rows"})
print("Experiment B grid maxima:", out["expB_grid"], out["realizable_envs"])
for r in rows:
    if r["realizable"]:
        print(r["env"], "U_R_grid", round(r["U_R_grid"], 6), "achieved", round(r["achieved_realizable"], 6),
              "relaxed ub", round(r["bnb_R_ub"], 6))
