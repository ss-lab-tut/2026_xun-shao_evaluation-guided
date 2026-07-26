"""Scalability, keeping the two regimes strictly apart.

In the exactly certified regime, W, p*, U, U_c and first-best are all obtainable exactly.
Beyond it, only running time and feasibility are reported: nothing here should be read as a
claim that the mechanisms are exactly correct at arbitrary scale.

Population sizes in the test region (N = 20, 24) are avoided. The heterogeneity is fixed at
the validation values, delta = 0.05 and delta_y = 0.025.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import json
import time
import traceback

import numpy as np
import torch

import deepsets as D4B
import environments as ES
import evaluator as H
import first_best as FB
import paths
from design_class import welfare_from_pi
from frontier import group_table, solve_with_cap

NS = [8, 16, 28, 32, 48, 64, 96, 128]
DELTA, DELTA_Y = 0.05, 0.025
FB_MEM_GUARD = 3.0e7        # measured: 1.0e7 elements takes 18.5 s; beyond this is out
                            # of our compute budget


def fb_cost(nL, nH):
    tot = 0
    for mL in range(nL + 1):
        for mH in range(nH + 1):
            uL, uH = nL - mL, nH - mH
            na = (mL + 1) * (uL + 1) * (mH + 1) * (uH + 1)
            tot += (uL + 1) * (uH + 1) * na
    return tot


def main():
    net = D4B.DeepSets("diagnosis")
    net.load_state_dict(torch.load(paths.ARTIFACTS / "model_diagnosis_seed10.pt"))
    net.eval()
    rows = []
    for N in NS:
        k = N // 2
        nL, nH = N // 2, N - N // 2
        degr, py, group = ES.attributes(N, DELTA, DELTA_Y)
        r = dict(N=N, k=k)
        print(f"\n--- N={N} k={k} ---")

        # 1. hand-designed representative, exact W and p*
        t0 = time.time()
        pia = H.pi_attribute_weighted(N, k, degr, 1.0)
        r["W_hd"], r["p_hd"] = H.eval_sizek(N, k, pia, degr, py)
        r["t_hd"] = time.time() - t0
        print(f"  hand design     W={r['W_hd']:.4f} p*={r['p_hd']:.4f}  ({r['t_hd']:.2f}s)")

        # 2. the diagnosis-informed mediator, applied exactly by full enumeration
        t0 = time.time()
        env = D4B.make_env(N, k, DELTA, DELTA_Y)
        pi = D4B.policy_pi(net, env, hard=True)
        r["W_dl"], r["p_dl"] = welfare_from_pi(N, k, nL, nH, degr, py, pi)
        r["t_dl"] = time.time() - t0
        print(f"  diagnosis DL    W={r['W_dl']:.4f} p*={r['p_dl']:.4f}  ({r['t_dl']:.2f}s)")

        # 3. the class ceilings U and U_c
        t0 = time.time()
        ts = np.linspace(max(0.0, k - nH), min(float(k), float(nL)), 241)
        WL, PL, PIL = group_table(N, k, nL, degr[0], py[0], ts, n_s=241)
        WH, PH, PIH = group_table(N, k, nH, degr[-1], py[-1], k - ts, n_s=241)
        cap = min(r["p_hd"] * 1.02, r["p_hd"] + 0.005)
        ru = solve_with_cap(WL, PL, PIL, WH, PH, PIH, np.inf)
        rc = solve_with_cap(WL, PL, PIL, WH, PH, PIH, cap)
        r["W_u"], r["p_u"] = welfare_from_pi(N, k, nL, nH, degr, py, ru["pi"])
        r["W_c"], r["p_c"] = welfare_from_pi(N, k, nL, nH, degr, py, rc["pi"])
        r["cap"] = cap
        r["t_ceil"] = time.time() - t0
        print(f"  U={r['W_u']:.4f}  U_c={r['W_c']:.4f}  ({r['t_ceil']:.1f}s)")

        # 4. first-best by the group-reduced DP, gated on the precomputation size
        cost = fb_cost(nL, nH)
        r["fb_cost"] = cost
        if cost > FB_MEM_GUARD:
            r["fb"] = None
            r["t_fb"] = None
            print(f"  first-best      not run: precomputation is {cost:.2e} elements, "
                  f"over the guard of {FB_MEM_GUARD:.0e}")
        else:
            try:
                t0 = time.time()
                r["fb"] = FB.solve_two_group(nL, nH, degr[0], degr[-1], py[0], py[-1])
                r["t_fb"] = time.time() - t0
                print(f"  first-best      {r['fb']:.4f}  ({r['t_fb']:.1f}s)")
            except Exception:
                r["fb"], r["t_fb"] = None, None
                print("  first-best      failed:\n" + traceback.format_exc(limit=1))
        r["certified"] = r["fb"] is not None
        rows.append(r)

    print("\n" + "=" * 100)
    print("The two regimes")
    print("=" * 100)
    cert = [r["N"] for r in rows if r["certified"]]
    scal = [r["N"] for r in rows if not r["certified"]]
    print(f"  exactly certified (W, p*, U, U_c and first-best all exact): N = {cert}")
    print(f"  scalability only (first-best out of budget)                : N = {scal}")
    print(f"\n  {'N':>4}{'hand W':>10}{'p*':>8}{'DL W':>10}{'p*':>8}{'U_c':>10}{'U':>10}"
          f"{'FB':>10} | {'t_hand':>7}{'t_DL':>7}{'t_ceil':>8}{'t_FB':>9}")
    for r in rows:
        fb = f"{r['fb']:.4f}" if r["fb"] is not None else "—"
        tfb = f"{r['t_fb']:.1f}s" if r["t_fb"] is not None else "—"
        print(f"  {r['N']:>4}{r['W_hd']:>10.4f}{r['p_hd']:>8.4f}{r['W_dl']:>10.4f}"
              f"{r['p_dl']:>8.4f}{r['W_c']:>10.4f}{r['W_u']:>10.4f}{fb:>10} | "
              f"{r['t_hd']:>6.2f}s{r['t_dl']:>6.2f}s{r['t_ceil']:>7.1f}s{tfb:>9}")

    print("\n  Position relative to the hand-designed representative")
    for r in rows:
        print(f"    N={r['N']:>3}: DL {(r['W_dl']/r['W_hd']-1)*100:+.3f}%  "
              f"U_c {(r['W_c']/r['W_hd']-1)*100:+.3f}%  U {(r['W_u']/r['W_hd']-1)*100:+.3f}%"
              f"  DL p* {'within' if r['p_dl'] <= r['cap'] + 1e-12 else 'over'} the cap"
              + (f"  first-best recovery {r['W_hd']/r['fb']*100:.1f}%" if r["fb"] else ""))

    json.dump(rows, open(paths.RESULTS / "10_scalability.json", "w"), indent=1, default=float)
    print("\n-> 10_scalability.json")


if __name__ == "__main__":
    main()
