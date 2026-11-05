"""Audit (no search): re-evaluate every branch-and-bound incumbent stored in Experiment B.

For each of the 192 (environment, level) points, takes bnb_F.lb_pi and checks, with the
independent core evaluator: W equals bnb_F.lb, p*(exact, positive-probability info sets) <= pbar,
LP realizability, explicit construction (systematic rounding) with exactly k sellers in every
outcome. Writes ../../results/sc_bnb_incumbent_audit.json (new file).
"""
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve()
JR = HERE.parents[2]
sys.path.insert(0, str(JR / "src"))
import jr_core as J  # noqa: E402

eb = json.load(open(JR / "results" / "exp_b_merged.json"))["envs"]
rows = []
for e in eb:
    env = J.Env(e["N"], e["k"], e["delta"], 0.025)
    for l in e["levels"]:
        if l.get("L_F_grid") is None or l["bnb_F"].get("lb_pi") is None:
            continue
        pi = np.array(l["bnb_F"]["lb_pi"])
        ev = J.evaluate(env, pi)
        t, r = J.realizability_lp(env, pi, return_r=True)
        mech = J.construct(env, r)
        ok, _ = J.check_mechanism(env, mech)
        ipi = J.induced_pi(env, mech)
        chk = dict(exactly_k=bool(ok), induced_pi_err=float(np.abs(np.array(ipi) - pi).max()))
        rows.append(dict(env=e["env"], level=l["level"], pbar=l["pbar"],
                         dW=abs(ev["W"] - l["bnb_F"]["lb"]),
                         p=ev["p"], p_ok=bool(ev["p"] <= l["pbar"] + 1e-9),
                         lp=t, chk=chk))
out = dict(n=len(rows), max_dW=max(r["dW"] for r in rows),
           all_p_ok=all(r["p_ok"] for r in rows), max_lp=max(r["lp"] for r in rows), rows=rows)
json.dump(out, open(JR / "results" / "sc_bnb_incumbent_audit.json", "w"), indent=1, default=float)
print({k: v for k, v in out.items() if k != "rows"})
print(rows[0]["chk"])
