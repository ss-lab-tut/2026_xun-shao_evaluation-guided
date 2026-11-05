"""Phase 3 comparison (phase3_protocol.md Secs. 1-5): all mechanisms at pbar_tol on the development
environments and (post hoc, already opened) the confirmation set C; the sensitivity levels
pbar = p_hand + {0.01, 0.02, 0.03, 0.04} on D70, E2 (N = 20) and C.
Usage: p3_compare.py [dev|c|sens|all]. Writes results/p3_compare_{set}.json."""
import pathlib
import sys
import time
from itertools import product

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common as C      # noqa: E402
import design as D      # noqa: E402
import enf as E         # noqa: E402
import opt as O         # noqa: E402
from confirm_c import C_ENVS  # noqa: E402

J = C.J
DEF, TEST = C.PZ_DEF, C.PZ_TEST
SETS = {
    "val": [(N, k, d, 0.025, DEF) for (N, k) in [(10, 4), (10, 6), (14, 5), (14, 9)] for d in (0.03, 0.05)],
    "d70": [(N, k, d, 0.025, DEF) for (N, k) in [(10, 7), (14, 10), (16, 11), (30, 21)] for d in (0.03, 0.05)],
    "e2": [(N, k, d, dy, pz) for (N, k), d, dy, pz in product([(14, 10), (16, 11), (20, 14), (24, 17), (30, 21)],
                                                             (0.03, 0.10), (0.025, 0.075), (DEF, TEST))],
    "e3kN": [(20, k, d, dy, pz) for (d, dy, pz) in [(0.03, 0.025, DEF), (0.10, 0.075, TEST), (0.10, 0.075, DEF)]
             for k in (4, 6, 8, 10, 12, 14, 16, 18)],
    "c": [(N, k, d, dy, pz) for _, N, k, d, dy, pz in C_ENVS],
}
CONSTRUCTIVE = ("M1", "M2", "R1D", "ATTR", "YONLY", "F")


def run_env(e, levels=("cap",), with_baselines=True):
    env = C.make_env(*e)
    t0 = time.process_time()
    groups = E.env_groups(env)
    R = O.Realizer(env)
    pi_h, eh, which = O.hand_design(env, C.FROZEN)
    cap = C.cap_of(eh["p"])
    rec = dict(N=env.N, k=env.k, kN=env.k / env.N, delta=env.delta, delta_y=env.delta_y,
               pz=np.asarray(env.pz).tolist(), hand_branch=which, p_hand=eh["p"], W_hand=eh["W"], cap=cap, levels={})
    uni = np.full(4, env.k / env.N)
    for lev in levels:
        pbar = cap if lev == "cap" else eh["p"] + float(lev)
        L = dict(pbar=pbar, methods={})
        rules = {"M1": lambda: D.method1(env, pbar, pi_h, groups),
                 "M2": lambda: D.method2(env, pbar, pi_h, groups),
                 "R1D": lambda: D.r1d(env, pbar),
                 "ATTR": lambda: D.attr_only(env, pbar, groups),
                 "YONLY": lambda: D.y_only(env, pbar, groups),
                 "F": lambda: D.solve_f(env, pbar, R=R)}
        if with_baselines and lev == "cap":
            rules = {"UNI": lambda: (uni, dict(rule_cpu_s=0.0)),
                     "HAND": lambda: (np.asarray(pi_h, float), dict(rule_cpu_s=0.0)), **rules}
            ds_pi, ds_info = D.deepsets_pi(env.N, env.k, env.delta, env.delta_y, rec["pz"])
            if ds_pi is not None:
                rules["DEEPSETS"] = lambda: (ds_pi, ds_info)
            else:
                L["methods"]["DEEPSETS"] = dict(status=ds_info)
        for name, f in rules.items():
            pi, info = f()
            if pi is None:
                L["methods"][name] = dict(status="no_feasible_point", info=info)
                continue
            out = D.finish(env, np.asarray(pi, float), np.asarray(pi_h, float), pbar)
            out.pop("_mech", None)
            out["info"] = info
            out["status"] = "ok"
            out["G_vs_hand"] = out["W"] / eh["W"] - 1
            L["methods"][name] = out
        Wu = L["methods"].get("UNI", {}).get("W")
        WF = L["methods"]["F"].get("W") if L["methods"]["F"]["status"] == "ok" else None
        for name, m in L["methods"].items():
            if m.get("status") != "ok":
                continue
            if Wu is not None:
                m["G_vs_uni"] = m["W"] / Wu - 1
            if WF is not None:
                m["gap_to_F"] = (WF - m["W"]) / eh["W"]
                m["capture"] = (m["W"] - eh["W"]) / (WF - eh["W"]) if WF - eh["W"] >= 1e-3 * eh["W"] else None
        rec["levels"][str(lev)] = L
    rec["cpu_s"] = time.process_time() - t0
    return rec


def main(which):
    plan = []
    if which in ("dev", "all"):
        plan += [(n, ("cap",)) for n in ("val", "d70", "e2", "e3kN")]
    if which in ("c", "all"):
        plan += [("c", ("cap",))]
    if which in ("sens", "all"):
        plan += [("sens", (0.01, 0.02, 0.03, 0.04))]
    for name, levels in plan:
        envs = SETS[name] if name != "sens" else (SETS["d70"] + [e for e in SETS["e2"] if e[0] == 20] + SETS["c"])
        rows, t0 = [], time.process_time()
        for e in envs:
            r = run_env(e, levels, with_baselines=(name != "sens"))
            rows.append(r)
            lv = r["levels"][str(levels[0])]["methods"]
            print(name, e[:4], "M1 %+.3f%% M2 %+.3f%% F %+.3f%%" % tuple(
                100 * lv[m]["G_vs_hand"] if lv[m].get("status") == "ok" else float("nan") for m in ("M1", "M2", "F")),
                f"cpu={r['cpu_s']:.0f}s", flush=True)
        C.dump(dict(rows=rows, cpu_seconds=time.process_time() - t0), f"p3_compare_{name}.json")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "all")
