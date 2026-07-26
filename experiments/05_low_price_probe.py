"""step4a 補遺 — first-best との差の帰属先を分解する

first-best の最適方策を直接調べると、四腕/手設計クラスとの違いは 3 つある:
  (a) 充電済み DER を狙って売る（k_c = min(m, C)）  ← 私的情報 x が必要。公開情報では不可
  (b) 低価格 z=0 でも売る（充電済みを 1〜2 台）      ← **公開情報で可能**。frozen class が
                                                       k_by_z=[0,k] としているため除外されている
  (c) 売却台数 C を状態 (m, e1) に応じて変える       ← Var(C)=0 の制約で除外されている

したがって「first-best までの残差はすべて情報レント」とは言えない。本補遺は (b) を
定量化する: クラスを「z=0 で k0 台、z=1 で k 台」に拡張し（各 z で Var(C)=0 は維持）、
k0 を掃引して厚生と p* がどう動くかを厳密に測る。

test は触らない。validation 環境のみ。
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import json

import paths
import numpy as np

import environments as ES
import first_best as FB
import evaluator as H
import synthesis as S


def eval_two_level(N, k0, k1, pi_z0, pi_z1, degr, py, nL, nH, pz=None):
    """z=0 で C≡k0、z=1 で C≡k1。pi_zX = (piL0, piL1, piH0, piH1) は自分の y 条件つき。"""
    pz = S.PZ if pz is None else pz

    def cm_for(k):
        d = {}
        for r in (H.HOLD, H.SELL):
            a = np.zeros(N + 1)
            a[max(0, k - 1) if r == H.SELL else k] = 1.0
            d[r] = a
        return d

    c0, c1 = cm_for(k0), cm_for(k1)
    cm = {(0, H.HOLD): c0[H.HOLD], (0, H.SELL): c0[H.SELL],
          (1, H.HOLD): c1[H.HOLD], (1, H.SELL): c1[H.SELL]}
    W = 0.0
    worst = 0.0
    for gi, (n_g, dg, pg) in enumerate([(nL, degr[0], py[0]), (nH, degr[-1], py[-1])]):
        rec = np.array([[pi_z0[2 * gi], pi_z0[2 * gi + 1]],
                        [pi_z1[2 * gi], pi_z1[2 * gi + 1]]])
        ev, w = H._der_eval(N, dg, pg, rec, cm, pz)
        W += n_g * ev
        worst = max(worst, w)
    return W, worst


def main():
    frozen = json.load(open(paths.ARTIFACTS / "frozen_hand_design.json"))
    beta_star = frozen["beta_star"]
    print("=" * 92)
    print("step4a 補遺 — 低価格 z=0 での売却を許すとどうなるか（公開情報で実行可能な拡張）")
    print("=" * 92)

    for e in ES.validation_envs():
        N, k, d, dy = e["N"], e["k"], e["delta"], e["delta_y"]
        degr, py, group = ES.attributes(N, d, dy)
        nL, nH = N // 2, N - N // 2
        pz = S.PZ if e["pz"] is None else e["pz"]

        pia = H.pi_attribute_weighted(N, k, degr, beta_star)
        pi1 = np.array([pia[0], pia[0], pia[-1], pia[-1]])   # 手設計代表（y 非依存）
        fb = FB.solve_two_group(nL, nH, degr[0], degr[-1], py[0], py[-1])
        base_W, base_p = eval_two_level(N, 0, k, np.zeros(4), pi1, degr, py, nL, nH, pz)

        best = (base_W, 0, base_p)
        rows = []
        for k0 in range(0, N + 1):
            p0 = np.full(4, k0 / N)
            W, p = eval_two_level(N, k0, k, p0, pi1, degr, py, nL, nH, pz)
            rows.append((k0, W, p))
            if W > best[0]:
                best = (W, k0, p)

        print(f"\n  N={N} k={k} Δ={d:.2f}   手設計代表(z=0非売却) W={base_W:.4f} "
              f"p*={base_p:.4f}   first-best={fb:.4f}")
        print(f"    {'k0':>3} {'W':>9} {'p*':>8} {'手設計比':>9} {'FB比':>7}")
        for k0, W, p in rows:
            mark = " <-最良" if k0 == best[1] else ""
            print(f"    {k0:>3} {W:>9.4f} {p:>8.4f} {(W/base_W-1)*100:>8.3f}% "
                  f"{W/fb*100:>6.1f}%{mark}")
        print(f"    → 最良 k0={best[1]}: W={best[0]:.4f} "
              f"(手設計比 {(best[0]/base_W-1)*100:+.3f}%, p* {base_p:.4f}→{best[2]:.4f}, "
              f"FB 回収率 {base_W/fb*100:.1f}%→{best[0]/fb*100:.1f}%)")


if __name__ == "__main__":
    main()
