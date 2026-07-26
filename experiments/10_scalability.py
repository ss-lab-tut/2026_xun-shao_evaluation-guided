"""§Scalability — 二領域の厳密な分離（実測のみ）

厳密認証領域: 厳密な (W, p*)・U/U_c・first-best がすべて回る規模
スケーラビリティ領域: 一部が回らなくなる規模。計算時間と実行可能性のみを報告し、
                      「大規模でも厳密に正しい」とは書かない

test 領域の値（N=20,24）は使わない。N は test 領域外のみ。
異質性は validation の値（Δ=0.05, δy=0.025）に固定する。
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import json
import time
import traceback

import paths
import numpy as np
import torch

import environments as ES
import first_best as FB
import evaluator as H
import deepsets as D4B
import synthesis as S
from design_class import welfare_from_pi
from frontier import group_table, solve_with_cap

NS = [8, 16, 28, 32, 48, 64, 96, 128]
DELTA, DELTA_Y = 0.05, 0.025
FB_MEM_GUARD = 3.0e7        # 実測 N=24 (1.0e7 要素) で 18.5 秒。これを超える規模は計算予算外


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

        # 1. 手設計代表（厳密 W, p*）
        t0 = time.time()
        pia = H.pi_attribute_weighted(N, k, degr, 1.0)
        r["W_hd"], r["p_hd"] = H.eval_sizek(N, k, pia, degr, py)
        r["t_hd"] = time.time() - t0
        print(f"  手設計代表      W={r['W_hd']:.4f} p*={r['p_hd']:.4f}  ({r['t_hd']:.2f}s)")

        # 2. diagnosis-informed DL（厳密適用: 型実現数を全列挙）
        t0 = time.time()
        env = D4B.make_env(N, k, DELTA, DELTA_Y)
        pi = D4B.policy_pi(net, env, hard=True)
        r["W_dl"], r["p_dl"] = welfare_from_pi(N, k, nL, nH, degr, py, pi)
        r["t_dl"] = time.time() - t0
        print(f"  diagnosis DL    W={r['W_dl']:.4f} p*={r['p_dl']:.4f}  ({r['t_dl']:.2f}s)")

        # 3. U / U_c（クラス上限）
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

        # 4. first-best（群単位縮約 DP）— 事前計算量で実行可否を判定
        cost = fb_cost(nL, nH)
        r["fb_cost"] = cost
        if cost > FB_MEM_GUARD:
            r["fb"] = None
            r["t_fb"] = None
            print(f"  first-best      実行せず（事前計算配列 {cost:.2e} 要素 > "
                  f"ガード {FB_MEM_GUARD:.0e}）→ 厳密認証領域の外")
        else:
            try:
                t0 = time.time()
                r["fb"] = FB.solve_two_group(nL, nH, degr[0], degr[-1], py[0], py[-1])
                r["t_fb"] = time.time() - t0
                print(f"  first-best      {r['fb']:.4f}  ({r['t_fb']:.1f}s)")
            except Exception:
                r["fb"], r["t_fb"] = None, None
                print("  first-best      失敗:\n" + traceback.format_exc(limit=1))
        r["certified"] = r["fb"] is not None
        rows.append(r)

    print("\n" + "=" * 100)
    print("二領域の分離")
    print("=" * 100)
    cert = [r["N"] for r in rows if r["certified"]]
    scal = [r["N"] for r in rows if not r["certified"]]
    print(f"  厳密認証領域（W, p*, U, U_c, first-best がすべて厳密に得られる）: N = {cert}")
    print(f"  スケーラビリティ領域（first-best が本実装では回らない）        : N = {scal}")
    print(f"\n  {'N':>4}{'手設計W':>10}{'p*':>8}{'DL W':>10}{'p*':>8}{'U_c':>10}{'U':>10}"
          f"{'FB':>10} | {'t_hd':>7}{'t_DL':>7}{'t_上限':>8}{'t_FB':>9}")
    for r in rows:
        fb = f"{r['fb']:.4f}" if r["fb"] is not None else "—"
        tfb = f"{r['t_fb']:.1f}s" if r["t_fb"] is not None else "—"
        print(f"  {r['N']:>4}{r['W_hd']:>10.4f}{r['p_hd']:>8.4f}{r['W_dl']:>10.4f}"
              f"{r['p_dl']:>8.4f}{r['W_c']:>10.4f}{r['W_u']:>10.4f}{fb:>10} | "
              f"{r['t_hd']:>6.2f}s{r['t_dl']:>6.2f}s{r['t_ceil']:>7.1f}s{tfb:>9}")

    print(f"\n  認証領域内での相対位置（手設計代表を基準）")
    for r in rows:
        print(f"    N={r['N']:>3}: DL {(r['W_dl']/r['W_hd']-1)*100:+.3f}%  "
              f"U_c {(r['W_c']/r['W_hd']-1)*100:+.3f}%  U {(r['W_u']/r['W_hd']-1)*100:+.3f}%"
              f"  DL の p* は cap {'以内' if r['p_dl'] <= r['cap'] + 1e-12 else '超過'}"
              + (f"  FB 回収率 {r['W_hd']/r['fb']*100:.1f}%" if r["fb"] else ""))

    json.dump(rows, open(paths.RESULTS / "10_scalability.json", "w"), indent=1, default=float)
    print("\n-> 10_scalability.json")


if __name__ == "__main__":
    main()
