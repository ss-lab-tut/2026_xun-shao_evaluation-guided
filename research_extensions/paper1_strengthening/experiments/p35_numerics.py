"""Phase 3.5, Secs. 2-3: version-2 designs on the 96 environments of Phase 3 (dev, C, D) and the
scaling environments of p3_timing (N = 10..60) at pbar_tol.

Each rule is designed at pbar - MARGIN_V2 (1e-6) and goes through design35.finish_v2: LP with
residual records, construction, exactly-k check, double-precision and independent high-precision
(hp_eval, 50 digits) evaluation, acceptance only if p*_exact <= pbar in both with no tolerance, and
the fallback chain rule -> repair -> hand. Phase 3 results (design.finish, margin 1e-9) are not
recomputed; they are read from p3_compare_*.json / p3_d_evaluation.json for comparison.
Writes results/p35_numerics.json."""
import json
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common as C      # noqa: E402
import design as D      # noqa: E402
import design35 as D3   # noqa: E402
import enf as E         # noqa: E402
import opt as O         # noqa: E402
from p35_locus_theory import all_envs  # noqa: E402

TIMING = [("timing", (N, int(round(0.7 * N)), 0.05, 0.025, C.PZ_DEF)) for N in (10, 20, 30, 40, 50, 60)]


def run(set_name, e):
    env = C.make_env(*e)
    groups = E.env_groups(env)
    pi_h, eh, which = O.hand_design(env, C.FROZEN)
    pi_h = np.asarray(pi_h, float)
    pbar = C.cap_of(eh["p"])
    pd = pbar - D3.MARGIN_V2
    rec = dict(set=set_name, env=[env.N, env.k, env.delta, env.delta_y, np.asarray(env.pz).tolist()],
               d_L=float(env.degr[0]), pbar=pbar, W_hand=eh["W"], p_hand=eh["p"], branch=which, methods={})
    rules = {"M1": lambda: D.method1(env, pd, pi_h, groups),
             "M2": lambda: D.method2(env, pd, pi_h, groups),
             "M3": lambda: D3.method3(env, pd, pi_h, groups),
             "M3opt": lambda: D3.method3(env, pd, pi_h, groups, variant="opt"),
             "F": lambda: D.solve_f(env, pd)}
    if set_name == "timing":
        rules = {k: rules[k] for k in ("M2", "M3", "F")}
    for name, f in rules.items():
        t0 = time.perf_counter()
        pi, info = f()
        t_rule = time.perf_counter() - t0
        if pi is None:
            rec["methods"][name] = dict(status="no_feasible_point")
            continue
        t1 = time.perf_counter()
        out = D3.finish_v2(env, np.asarray(pi, float), pi_h, pbar)
        out["rule_wall_s"] = t_rule
        out["finish_wall_s"] = time.perf_counter() - t1
        out["info"] = {k: v for k, v in info.items() if k != "groups"}
        out["group_kinds"] = [g["kind"] for g in info.get("groups", [])]
        if out["status"] == "ok":
            out["G_vs_hand"] = out["W"] / eh["W"] - 1
        rec["methods"][name] = out
    WF = rec["methods"]["F"].get("W")
    for m in rec["methods"].values():
        if m.get("status") == "ok" and WF is not None:
            m["capture"] = (m["W"] - eh["W"]) / (WF - eh["W"]) if WF - eh["W"] >= 1e-3 * eh["W"] else None
    return rec


if __name__ == "__main__":
    t0 = time.process_time()
    out = C.RES / "p35_numerics.json"
    rows = []
    for s, e in all_envs() + TIMING:
        r = run(s, e)
        rows.append(r)
        M = r["methods"]
        print(s, r["env"][:4], " ".join("%s:%s/%s%+.3f%%" % (k, m.get("status"), m.get("stage"), 100 * m.get("G_vs_hand", np.nan))
                                        for k, m in M.items()), flush=True)
        C.dump(dict(rows=rows, cpu_seconds=time.process_time() - t0, partial=True), out.name)
    C.dump(dict(rows=rows, cpu_seconds=time.process_time() - t0, partial=False), out.name)
