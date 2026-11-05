"""Re-verify the explicit construction for every Experiment B point with the corrected
construct() (2026-11-05: snapping of near-integer cumulative sums). Records exactly-k,
the induced-pi error and the exact W/p* of the induced pi."""
import json, pathlib, sys, time, hashlib
import numpy as np
HERE = pathlib.Path(__file__).resolve(); ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src")); import jr_core as J
t0 = time.process_time()
d = json.load(open(ROOT / "results/exp_b_merged.json"))
rows = []
for e in d["envs"]:
    env = J.Env(e["N"], e["k"], e["delta"], 0.025)
    for l in e["levels"]:
        if l.get("pi") is None:
            continue
        t, r = J.realizability_lp(env, np.array(l["pi"]), return_r=True)
        mech = J.construct(env, r)
        ok, bad = J.check_mechanism(env, mech)
        ipi = J.induced_pi(env, mech)
        ev = J.evaluate(env, ipi)
        rows.append(dict(env=e["env"], level=l["level"], exactly_k=bool(ok), induced_pi_err=float(np.abs(ipi - np.array(l["pi"])).max()),
                         dW=float(abs(ev["W"] - l["L_F_grid"])), dp=float(abs(ev["p"] - l["p_exact"])), old_check=l["exactly_k"]))
out = dict(meta=dict(date=time.strftime("%Y-%m-%d %H:%M:%S"),
                     core_sha=hashlib.sha256((ROOT / "src/jr_core.py").read_bytes()).hexdigest()[:16]),
           n=len(rows), exactly_k=sum(r["exactly_k"] for r in rows),
           max_induced_pi_err=max(r["induced_pi_err"] for r in rows), max_dW=max(r["dW"] for r in rows),
           max_dp=max(r["dp"] for r in rows), rows=rows, cpu_seconds=time.process_time() - t0)
json.dump(out, open(ROOT / "results/exp_b_constructions_verified.json", "w"), indent=1)
print({k: v for k, v in out.items() if k not in ("rows", "meta")})
