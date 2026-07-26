"""step4a-2 — 認証制約つきの厳密上限と (W, p*) フロンティア

step4a で分かったこと: 公開情報クラスの厚生上限 U は手設計代表を平均 +2.59%
（最大 +3.49%）上回るが、**その π での p* は δ_p（相対2% かつ 絶対0.005）を
全環境で大きく超えて悪化する**（絶対 +0.039〜+0.081）。

spec §3 の勝利条件は W と p* の**両方**を要求する（#1 厚生 δ_W 超 かつ
#2 p* 悪化が δ_p 以内）。また honest null 条件には
「welfare 向上と引き換えに認証指標が δ_p を超えて悪化する」が明示されている。
したがって決定的な量は **制約なしの U ではなく、δ_p を満たす制約下での上限 U_c** である。

厳密に解ける理由: p*(π) = max(p_L(π_L), p_H(π_H)) なので、
制約 p* <= P は「p_L <= P かつ p_H <= P」と同値で、群ごとに分離する。
よって step4a と同じ t 分解（期待選択台数の配分）がそのまま使える。

出力:
  U            : 制約なし上限（= step4a の U）
  U_c          : p* <= min(p_hd*1.02, p_hd+0.005) の下での厳密上限
  フロンティア : P を掃引した (W, p*) の厳密パレート境界

test は触らない。validation 環境のみ。
"""
import json

import numpy as np

import environments as ES
import evaluator as H
import first_best as FB
import paths
import synthesis as S
from design_class import group_eval, welfare_from_pi

N_T, N_S = 241, 241


def group_table(N, k, n_g, degr_g, py_g, ts, n_s=N_S, pz=None):
    """t（この群からの期待選択台数）ごとに、制約線上の (π0,π1) を掃引した
       (W_g, p_g) の表を返す。W は群全体（n_g 台分）。"""
    grid = np.linspace(0.0, 1.0, n_s)
    W = np.full((len(ts), n_s), -np.inf)
    P = np.full((len(ts), n_s), np.inf)
    PI = np.zeros((len(ts), n_s, 2))
    for i, t in enumerate(ts):
        if t < -1e-12 or t > n_g + 1e-12:
            continue
        for j, p0 in enumerate(grid):
            p1 = (t / n_g - (1 - py_g) * p0) / py_g
            if p1 < -1e-12 or p1 > 1 + 1e-12:
                continue
            p1 = min(1.0, max(0.0, p1))
            ev, pp = group_eval(N, k, degr_g, py_g, p0, p1, pz)
            W[i, j] = n_g * ev
            P[i, j] = pp
            PI[i, j] = (p0, p1)
    return W, P, PI


def solve_with_cap(WL, PL, PIL, WH, PH, PIH, cap):
    """p* <= cap の下での最良。群ごとに独立にマスクして t ごとに最大化。"""
    ml = np.where(PL <= cap, WL, -np.inf)
    mh = np.where(PH <= cap, WH, -np.inf)
    jl = ml.argmax(axis=1)
    jh = mh.argmax(axis=1)
    vl = ml[np.arange(len(jl)), jl]
    vh = mh[np.arange(len(jh)), jh]
    tot = vl + vh
    if not np.isfinite(tot).any():
        return None
    i = int(np.nanargmax(np.where(np.isfinite(tot), tot, -np.inf)))
    return dict(W=float(tot[i]), i=i,
                pi=(float(PIL[i, jl[i]][0]), float(PIL[i, jl[i]][1]),
                    float(PIH[i, jh[i]][0]), float(PIH[i, jh[i]][1])))


def main():
    frozen = json.load(open(paths.ARTIFACTS / "frozen_hand_design.json"))
    beta_star, rho_star = frozen["beta_star"], frozen["rho_star"]
    envs = ES.validation_envs()
    print("=" * 100)
    print("step4a-2 — 認証制約つき厳密上限 U_c と (W, p*) フロンティア（validation のみ）")
    print("  δ_W = 3%,  δ_p = 相対2% かつ 絶対0.005（厳しい方を適用）")
    print("=" * 100)

    out = []
    for e in envs:
        N, k, d, dy = e["N"], e["k"], e["delta"], e["delta_y"]
        degr, py, group = ES.attributes(N, d, dy)
        nL, nH = N // 2, N - N // 2
        pz = S.PZ if e["pz"] is None else e["pz"]

        # 手設計代表（step3 凍結）
        pia = H.pi_attribute_weighted(N, k, degr, beta_star)
        Wa, pa = H.eval_sizek(N, k, pia, degr, py, pz)
        kL = int(np.clip(int(round(rho_star * k)), max(0, k - nH), min(k, nL)))
        pig = H.pi_group_concentration(N, group, kL, k - kL)
        Wg, pg = H.eval_sizek(N, k, pig, degr, py, pz)
        W_hd, p_hd = (Wa, pa) if Wa >= Wg else (Wg, pg)
        W_uni, p_uni = welfare_from_pi(N, k, nL, nH, degr, py, np.full(4, k / N), pz)
        fb = FB.solve_two_group(nL, nH, degr[0], degr[-1], py[0], py[-1])

        lo_t, hi_t = max(0.0, k - nH), min(float(k), float(nL))
        ts = np.linspace(lo_t, hi_t, N_T)
        WL, PL, PIL = group_table(N, k, nL, degr[0], py[0], ts, pz=pz)
        WH, PH, PIH = group_table(N, k, nH, degr[-1], py[-1], k - ts, pz=pz)

        cap = min(p_hd * 1.02, p_hd + 0.005)
        r_unc = solve_with_cap(WL, PL, PIL, WH, PH, PIH, np.inf)
        r_con = solve_with_cap(WL, PL, PIL, WH, PH, PIH, cap)

        # フロンティア
        caps = sorted(set(np.round(np.concatenate([
            np.linspace(min(PL.min(), PH.min()), max(np.nanmax(PL[np.isfinite(PL)]),
                                                     np.nanmax(PH[np.isfinite(PH)])), 25),
            [cap, p_hd]]), 6)))
        front = []
        for c in caps:
            r = solve_with_cap(WL, PL, PIL, WH, PH, PIH, c)
            if r:
                Wr, pr = welfare_from_pi(N, k, nL, nH, degr, py, r["pi"], pz)
                front.append((float(c), Wr, pr))

        Wc, pc = (welfare_from_pi(N, k, nL, nH, degr, py, r_con["pi"], pz)
                  if r_con else (float("nan"), float("nan")))
        Wu, pu = welfare_from_pi(N, k, nL, nH, degr, py, r_unc["pi"], pz)

        out.append(dict(env=e, W_uni=W_uni, W_hd=W_hd, p_hd=p_hd, cap=cap,
                        W_u=Wu, p_u=pu, W_c=Wc, p_c=pc, fb=fb,
                        pi_c=r_con["pi"] if r_con else None,
                        pi_u=r_unc["pi"], front=front))

        print(f"\n  N={N} k={k} Δ={d:.2f}  (k/N={k/N:.3f})")
        print(f"    UNI          W={W_uni:.4f}  p*={p_uni:.4f}")
        print(f"    手設計代表   W={W_hd:.4f}  p*={p_hd:.4f}   → p* 上限 cap={cap:.4f}")
        print(f"    U  (無制約)  W={Wu:.4f}  p*={pu:.4f}   "
              f"ΔW={(Wu/W_hd-1)*100:+.3f}%  Δp*={(pu-p_hd):+.5f} (相対 {(pu/p_hd-1)*100:+.2f}%)")
        if r_con:
            print(f"    U_c(δ_p 内)  W={Wc:.4f}  p*={pc:.4f}   "
                  f"dW={(Wc/W_hd-1)*100:+.3f}%  dp*={(pc-p_hd):+.5f} "
                  f"(rel {(pc/p_hd-1)*100:+.2f}%)")
            print(f"      π_c = (π_L0={r_con['pi'][0]:.4f}, π_L1={r_con['pi'][1]:.4f}, "
                  f"π_H0={r_con['pi'][2]:.4f}, π_H1={r_con['pi'][3]:.4f})")
        print(f"    first-best   {fb:.4f}   (U_c の回収率 {Wc/fb*100:.1f}%)")

    print("\n" + "=" * 100)
    print("判定")
    print("=" * 100)
    gu = [(r["W_u"] / r["W_hd"] - 1) * 100 for r in out]
    gc = [(r["W_c"] / r["W_hd"] - 1) * 100 for r in out]
    n_over = sum(1 for g in gu if g >= 3)
    print(f"  U   vs hand design: mean {np.mean(gu):+.4f}%  max {np.max(gu):+.4f}%  "
          f"-> above delta_W=3% in {n_over}/{len(gu)} environments")
    print(f"    ただし U の p* は δ_p を全環境で超過（絶対 "
          f"{min(r['p_u'] - r['p_hd'] for r in out):+.5f} to "
          f"{max(r['p_u'] - r['p_hd'] for r in out):+.5f}, "
          f"閾値 0.005）→ spec §3 勝利条件 #2 を満たさない")
    n_over_c = sum(1 for g in gc if g >= 3)
    print(f"  U_c vs hand design: mean {np.mean(gc):+.4f}%  max {np.max(gc):+.4f}%  "
          f"-> above delta_W=3% in {n_over_c}/{len(gc)} environments")
    if max(gc) < 3.0:
        print(f"\n  ★ δ_p を満たす限り、いかなる公開情報機構も手設計代表を "
              f"δ_W=3% 超えられない（最大 {max(gc):+.4f}%）")
        print("    → spec §3 の honest null（認証指標との交換）が exact evaluator で確定")
    else:
        print(f"\n  ★ δ_p を満たしたまま δ_W=3% 超が可能な環境が "
              f"{sum(1 for g in gc if g >= 3)}/{len(gc)} 件 → step4b で DL を実装する余地あり")

    with open(paths.RESULTS / "04_certified_ceiling.json", "w") as f:
        json.dump(out, f, indent=1, default=str)
    print("\n-> 04_certified_ceiling.json")


if __name__ == "__main__":
    main()
