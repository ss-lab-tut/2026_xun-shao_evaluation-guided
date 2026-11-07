"""E3: continuous sweeps of the main factors and the decomposition of the gain
(experiment_protocol.md Sec. 4). Factors chosen from E2: Delta and delta_y (G_cap), P_Z (G_inf).
Usage: e3_sweeps.py [grid|kN|pz|all]"""
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import common as C      # noqa: E402
import enf as E         # noqa: E402

J = C.J


def decomposition(m):
    """Welfare change from hand to the capped optimum, split by group (n_g * dW_g)."""
    env = C.make_env(m["N"], m["k"], m["delta"], m["delta_y"], m["pz"])
    out = {}
    for g, lab in ((0, "L"), (1, "H")):
        Gr = E.Group(env, g)
        h, o = m["hand"]["groups"][g], m["cap"]["groups"][g]
        dW = Gr.n * (float(Gr.W(o["s"], o["a"])) - float(Gr.W(h["s"], h["a"])))
        # split: change of s at the hand a-share, then change of a at the new s
        a_mid = np.clip(h["a"], *E.a_range(Gr.p, o["s"]))
        dW_s = Gr.n * (float(Gr.W(o["s"], a_mid)) - float(Gr.W(h["s"], h["a"])))
        out[lab] = dict(dW=dW, dW_split=dW_s, dW_y=dW - dW_s, da=o["a"] - h["a"], ds=o["s"] - h["s"])
    out["slack_hand"] = abs(m["hand"]["groups"][0]["p"] - m["hand"]["groups"][1]["p"])
    out["binding_group_hand"] = "L" if m["hand"]["groups"][0]["p"] >= m["hand"]["groups"][1]["p"] else "H"
    return out


def run(name, envs):
    rows, t0 = [], time.process_time()
    for e in envs:
        m = C.metrics(C.make_env(*e))
        m["decomp"] = decomposition(m)
        rows.append(m)
        print(name, e[:4], f"G_cap={100*m['G_cap']:+.3f}% G_inf={100*m['G_inf']:+.3f}% "
              f"slack={m['decomp']['slack_hand']:.4f} cpu={m['cpu_s']:.0f}s", flush=True)
    C.dump(dict(rows=rows, cpu_seconds=time.process_time() - t0), f"e3_{name}.json")


which = sys.argv[1] if len(sys.argv) > 1 else "all"
grid = np.round(np.linspace(0.0, 0.15, 7), 3)
if which in ("grid", "all"):
    run("grid", [(20, 14, d, dy, pz) for pz in (C.PZ_DEF, C.PZ_TEST) for d in grid for dy in grid])
if which in ("kN", "all"):
    run("kN", [(20, k, d, dy, pz) for (d, dy, pz) in ((0.03, 0.025, C.PZ_DEF), (0.10, 0.075, C.PZ_TEST),
                                                      (0.10, 0.075, C.PZ_DEF))
               for k in (4, 6, 8, 10, 12, 14, 16, 18)])
if which in ("pz", "all"):
    run("pz", [(20, 14, d, dy, [[1 - p01, p01], [1 - p11, p11]])
               for (d, dy) in ((0.03, 0.025), (0.10, 0.075))
               for p11 in (0.50, 0.60, 0.65, 0.70, 0.80) for p01 in (0.10, 0.20, 0.25, 0.35)])
