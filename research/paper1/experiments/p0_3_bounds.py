"""P0-3: the four quantities on the validation environments.

  U_R^grid      stored grid maxima (results_step4a W_u, results_step4a2 W_u) -- relaxed
  bar U_R(p)    certified upper bound of sup_R W (p* <= p), interval branch and bound
  bar U_F'(p)   certified upper bound over F' (symmetric Border relaxation, F subset F')
  L_F(p)        best attained point of the F' search, checked by the realizability LP
for p = inf and p = cap_hand. Also re-verifies the compliance values (P0-5) for the hand
design and the diagnosis mediator at N = 14, k = 9, Delta = 0.03.
"""
import hashlib
import json
import pathlib
import sys
import time

import numpy as np

HERE = pathlib.Path(__file__).resolve()
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
import jr_core as J      # noqa: E402
import jr_bounds as B    # noqa: E402
import evaluator as H    # noqa: E402  (vendor copy, for the attribute-weighted hand design)

RES = ROOT.parents[1] / "results"          # frozen results of the original study
OUT = ROOT / "results" / "p0_3_bounds.json"
t0 = time.process_time()
s4a = json.load(open(RES / "results_step4a.json"))
s4a2 = json.load(open(RES / "results_step4a2.json"))
s4b = json.load(open(RES / "results_step4b.json"))
frozen = json.load(open(ROOT.parents[1] / "release/artifacts/frozen_hand_design.json"))


def key(e):
    return (e["N"], e["k"], round(e["delta"], 3))


A = {key(r["env"]): r for r in s4a}
A2 = {key(r["env"]): r for r in s4a2}
B4 = {key(r): r for r in s4b}
rows = []
for kk in A:
    N, k, d = kk
    env = J.Env(N, k, d, 0.025)
    models = [B.GroupModel(env, g) for g in (0, 1)]
    a, a2, b4 = A[kk], A2[kk], B4[kk]
    cap = a2["cap"]
    row = dict(env=env.name(), W_hd=a["W_hd"], p_hd=a["p_hd"], cap=cap,
               U_grid_step4a=a["W_u"], U_grid_step4a2=a2["W_u"], Uc_grid=a2["W_c"], p_c=a2["p_c"],
               W_l1=a["W_l1"], W_diag=b4["diagnosis"]["W"], p_diag=b4["diagnosis"]["p"])
    for label, pbar, border, rtol in (("R_inf", np.inf, False, 2e-6), ("R_cap", cap, False, 2e-5),
                                      ("F_inf", np.inf, True, 2e-5), ("F_cap", cap, True, 2e-5)):
        r = B.bnb(env, models, pbar=pbar, border=border, rtol=rtol, time_limit=120.0)
        if border and r["lb_pi"] is not None:
            t, _ = J.realizability_lp(env, np.array(r["lb_pi"]))
            ev = J.evaluate(env, np.array(r["lb_pi"]))
            evl = J.evaluate(env, np.array(r["lb_pi"]), "limit")
            r.update(lp_distance=t, realizable=t <= 1e-7, W_check=ev["W"], p_exact=ev["p"],
                     p_limit=evl["p"], binding=ev["binding"],
                     on_face=bool(((np.array(r["lb_pi"]) == 0) | (np.array(r["lb_pi"]) == 1)).any()))
        row[label] = r
        print(env.name(), label, {x: (round(y, 6) if isinstance(y, float) else y)
                                  for x, y in r.items() if x not in ("lb_pi",)}, flush=True)
    rows.append(row)

# P0-5: compliance values at N = 14, k = 9, Delta = 0.03
env = J.Env(14, 9, 0.03, 0.025)
degr = np.array([env.degr[0]] * 7 + [env.degr[1]] * 7)
pia = H.pi_attribute_weighted(14, 9, degr, frozen["beta_star"])
pi_hand = np.array([pia[0], pia[0], pia[-1], pia[-1]])
cv = {}
for name, pi in (("hand_attribute_weighted", pi_hand),
                 ("diagnosis", np.array(B4[(14, 9, 0.03)]["diagnosis"]["pi"])),
                 ("U_relaxed_step4a", np.array(A[(14, 9, 0.03)]["pi_u"])),
                 ("Uc_step4a2", np.array(A2[(14, 9, 0.03)]["pi_c"]))):
    ev = J.evaluate(env, pi)
    g = 0 if ev["binding"][0] == "L" else 1
    cv[name] = dict(pi=pi.tolist(), W=ev["W"], p=ev["p"], binding=ev["binding"],
                    lp_distance=J.realizability_lp(env, pi)[0],
                    cv_binding_group=J.compliance_value(env, ev["LH"[g]] if False else ev["L" if g == 0 else "H"], g))
    print(name, {x: y for x, y in cv[name].items() if x != "pi"})

res = dict(meta=dict(date=time.strftime("%Y-%m-%d %H:%M:%S"),
                     code_sha=hashlib.sha256(HERE.read_bytes()).hexdigest()[:16],
                     bounds_sha=hashlib.sha256((ROOT / "src/jr_bounds.py").read_bytes()).hexdigest()[:16],
                     margin=B.MARGIN),
           rows=rows, compliance_value=cv, cpu_seconds=time.process_time() - t0)
json.dump(res, open(OUT, "w"), indent=1, default=float)
print("cpu", res["cpu_seconds"])
