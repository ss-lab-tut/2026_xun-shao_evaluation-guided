"""Experiment C: minimal ablation (docs/00_execution_declaration.md Sec. 5).

All conditions in the same class (memoryless, public, exactly k at z = 1), evaluated by
the same evaluator, realizability checked by LP, W and p* reported as a pair:
  UNI; attribute only (pi_g0 = pi_g1); y only (pi_L,y = pi_H,y); attribute + y (from
  Experiment B: p = inf and cap_hand); generic and diagnosis Deep Sets (saved seed-10
  weights, hard top-k, full enumeration; no training).
Attribute-only and y-only: 1-D grids of 2001 points, best by W subject to p* <= p, the
best candidates checked by LP in order (up to 200).
"""
import hashlib
import json
import pathlib
import sys
import time

import numpy as np
import torch

HERE = pathlib.Path(__file__).resolve()
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE.parent))
import jr_core as J      # noqa: E402
import jr_bounds as B    # noqa: E402
import deepsets as D4B   # noqa: E402
from exp_b_frontier import hand_design, VAL, D70  # noqa: E402

N_GRID = 2001


def best_on_line(env, cands, pbar, rows):
    """cands: array (n, 4) of pi; returns best realizable by W with p* <= pbar."""
    evs = [J.evaluate(env, pi) for pi in cands]
    order = np.argsort([-e["W"] for e in evs])
    tried = 0
    for j in order:
        e = evs[j]
        if e["p"] > pbar + 1e-12:
            continue
        pi = cands[j]
        if any(not (lo - 1e-9 <= coef @ pi <= hi + 1e-9) for coef, lo, hi in rows):
            continue
        tried += 1
        t, _ = J.realizability_lp(env, pi)
        if t <= 1e-7:
            return dict(pi=pi.tolist(), W=e["W"], p=e["p"], binding=e["binding"], lp_distance=t,
                        cv=J.compliance_value(env, e["L" if e["binding"][0] == "L" else "H"],
                                              0 if e["binding"][0] == "L" else 1), lp_tried=tried)
        if tried >= 200:
            break
    return None


def main():
    T0 = time.process_time()
    expb = {(e["N"], e["k"], round(e["delta"], 3)): e
            for e in json.load(open(ROOT / "results" / "exp_b_merged.json"))["envs"]}
    nets = {}
    for v in ("generic", "diagnosis"):
        net = D4B.DeepSets(v)
        net.load_state_dict(torch.load(ROOT.parents[1] / "release/artifacts" / f"model_{v}_seed10.pt"))
        net.eval()
        nets[v] = net
    out = dict(meta=dict(date=time.strftime("%Y-%m-%d %H:%M:%S"),
                         code_sha=hashlib.sha256(HERE.read_bytes()).hexdigest()[:16]), rows=[])
    for (N, k, d) in VAL + D70:
        env = J.Env(N, k, d, 0.025)
        rows = B.border_rows(env)
        pi_h, eh, which = hand_design(env)
        cap = min(1.02 * eh["p"], eh["p"] + 0.005)
        pyL, pyH = env.py
        nL, nH = env.nL, env.nH
        r = dict(env=env.name(), kN=k / N, cap=cap, hand=dict(W=eh["W"], p=eh["p"], which=which))
        uni = J.evaluate(env, np.full(4, k / N))
        r["UNI"] = dict(W=uni["W"], p=uni["p"], binding=uni["binding"])
        # attribute only: pi_L = q, pi_H = (k - nL q)/nH
        q = np.linspace(max(0, (k - nH) / nL), min(1, k / nL), N_GRID)
        qh = (k - nL * q) / nH
        ok = (qh >= -1e-12) & (qh <= 1 + 1e-12)
        attr = np.stack([q, q, np.clip(qh, 0, 1), np.clip(qh, 0, 1)], axis=1)[ok]
        # y only: pi_.0 = u, pi_.1 = v, sum_g n_g[(1-p_g) u + p_g v] = k
        v = np.linspace(0, 1, N_GRID)
        a0 = nL * (1 - pyL) + nH * (1 - pyH)
        a1 = nL * pyL + nH * pyH
        u = (k - a1 * v) / a0
        ok = (u >= -1e-12) & (u <= 1 + 1e-12)
        yonly = np.stack([np.clip(u, 0, 1), v, np.clip(u, 0, 1), v], axis=1)[ok]
        for lab, cands in (("attr_only", attr), ("y_only", yonly)):
            r[lab] = dict(inf=best_on_line(env, cands, np.inf, rows),
                          cap=best_on_line(env, cands, cap, rows))
        eb = expb.get((N, k, round(d, 3)))
        if eb:
            lv = {x["level"]: x for x in eb["levels"]}
            r["attr_y"] = {key: (None if lv.get(name) is None or lv[name].get("L_F_grid") is None else
                                 dict(W=lv[name]["L_F_grid"], p=lv[name]["p_exact"], pi=lv[name]["pi"],
                                      binding=lv[name]["binding"]))
                           for key, name in (("inf", "inf"), ("cap", "cap_hand"))}
        envd = D4B.make_env(N, k, d, 0.025, None)
        for vname, net in nets.items():
            with torch.no_grad():
                pi = D4B.policy_pi(net, envd, hard=True)
            e = J.evaluate(env, pi)
            t, _ = J.realizability_lp(env, pi)
            r[vname] = dict(pi=pi.tolist(), W=e["W"], p=e["p"], binding=e["binding"], lp_distance=t,
                            within_cap=bool(e["p"] <= cap + 1e-12),
                            cv=J.compliance_value(env, e["L" if e["binding"][0] == "L" else "H"],
                                                  0 if e["binding"][0] == "L" else 1))
        out["rows"].append(r)
        ai, yi = r["attr_only"]["inf"], r["y_only"]["inf"]
        print(env.name(), f"UNI {uni['W']:.5f}/{uni['p']:.4f}",
              f"attr {ai['W']:.5f}/{ai['p']:.4f}", f"y {yi['W']:.5f}/{yi['p']:.4f}",
              f"attr+y {r.get('attr_y', {}).get('inf', {}) and r['attr_y']['inf']['W']}",
              f"gen {r['generic']['W']:.5f}/{r['generic']['p']:.4f}",
              f"diag {r['diagnosis']['W']:.5f}/{r['diagnosis']['p']:.4f}", flush=True)
    out["cpu_seconds"] = time.process_time() - T0
    json.dump(out, open(ROOT / "results" / "exp_c.json", "w"), indent=1, default=float)
    print("cpu", out["cpu_seconds"])


if __name__ == "__main__":
    main()
