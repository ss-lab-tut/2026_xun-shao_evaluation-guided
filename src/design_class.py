"""step4a — 診断の定量化（exact evaluator のみ、DL なし）

問い: 公開情報（公開属性 + y_i + 共有信号 w）を使ういかなる実装可能機構の
厳密上限は、UNI／手設計代表を δ_W = 3% 超えられるか。

--------------------------------------------------------------------------
クラスの厳密な縮約（この 3 点が step4a を厳密に解ける理由）
--------------------------------------------------------------------------
(1) C ≡ k（サイズ k 固定、Var(C)=0）なので、DER i の報酬は自分の (a_i, x_i, z) と
    決定的な C にしか依存しない。よって W = Σ_i E[private_i] は DER 単位に厳密分解でき、
    各 DER の寄与は**自分の選択周辺確率だけ**の関数になる。p* も同様
    （C_{-i}|rec が決定的なので rec から C について学ぶことがない）。

(2) 共有信号 w は無効。w は i.i.d. かつ他の全てと独立なので、w 依存の選択確率
    π(w) は、その平均 π̄ を使う規則と厳密に同一の (W, p*) を与える。
    → 実際に数値でも確認する（本スクリプトの [w-check]）。

(3) y_t は i.i.d. で x_t と独立（x_t は t-1 までの履歴で決まる）。よって y は
    「今どれが充電済みか」を一切識別しない。y が効きうるのは将来の充電機会の
    保存を通じてのみ（y=1 の DER を売らせると充電機会を潰す）。

以上より、置換同変・記憶なし・公開情報・サイズ k のいかなる機構も、
その厚生と p* は 4 個の数
    π_{g,y} = P(rec=SELL | 群 g, 自分の y, z=1)      g∈{L,H}, y∈{0,1}
だけで決まる。制約は E[C] = k、すなわち
    n_L[(1-p_L)π_{L0} + p_L π_{L1}] + n_H[(1-p_H)π_{H0} + p_H π_{H1}] = k。

--------------------------------------------------------------------------
報告する 3 つの量
--------------------------------------------------------------------------
  U    : 上記 4 次元問題の最適値。**全ての公開情報機構（乱択・集約依存を含む）の
         厳密な上限**。これを超える実装可能機構は存在しない。
  L1   : 固定優先順位の masked top-k 規則の最良（4 型の順列 24 通りを全列挙）。
         Deep Sets + hard top-k が置換同変性から生成できる決定的規則そのもの。
  現状 : UNI と手設計代表（step3 で凍結、β*=1.0 / ρ*=0.55）。

test は触らない。validation 環境のみ。
"""
import json
from itertools import permutations

import numpy as np
from scipy.stats import binom

import environments as ES
import evaluator as H
import first_best as FB
import paths
import seal
import synthesis as S

TYPES = [("L", 0), ("L", 1), ("H", 0), ("H", 1)]


# ============================================================
# 群 1 台あたりの厳密評価（y 条件つき）
# ============================================================
def group_eval(N, k, degr_g, py_g, pi0, pi1, pz=None):
    """群 g の DER 1 台の期待私的報酬と一段逸脱利得。
       選択確率は z=1 のとき自分の y に応じて (pi0, pi1)、z=0 では 0。"""
    seal.check('step4a.group_eval', N=N, degr=degr_g, py=py_g, pz=pz)
    pz = S.PZ if pz is None else pz
    rec = np.array([[0.0, 0.0], [pi0, pi1]])       # rec[z][y]
    cm = {}
    for z in range(2):
        for r in (H.HOLD, H.SELL):
            d0 = np.zeros(N + 1)
            d0[(k - 1 if r == H.SELL else k) if z == 1 else 0] = 1.0
            cm[(z, r)] = d0
    return H._der_eval(N, degr_g, py_g, rec, cm, pz)


def welfare_from_pi(N, k, nL, nH, degr, py, pi, pz=None):
    """pi = (piL0, piL1, piH0, piH1) から厳密な W と p* を返す。"""
    evL, pL = group_eval(N, k, degr[0], py[0], pi[0], pi[1], pz)
    evH, pH = group_eval(N, k, degr[-1], py[-1], pi[2], pi[3], pz)
    return nL * evL + nH * evH, max(pL, pH)


def expected_C(nL, nH, pyL, pyH, pi):
    return (nL * ((1 - pyL) * pi[0] + pyL * pi[1])
            + nH * ((1 - pyH) * pi[2] + pyH * pi[3]))


# ============================================================
# U: 4 次元問題の最適値（全公開情報機構の厳密上限）
# ============================================================
def ceiling_U(N, k, nL, nH, degr, py, pz=None, n_t=241, n_s=241, refine=3):
    """群ごとの寄与が分離するので、期待選択台数 t_L を分けて 1 次元 x 1 次元で解く。"""
    pyL, pyH = py[0], py[-1]

    def group_best(n_g, py_g, degr_g, t, grid):
        """n_g[(1-py)π0 + py π1] = t を満たす (π0,π1) 上での最良。"""
        best = (-np.inf, None)
        for p0 in grid:
            p1 = (t / n_g - (1 - py_g) * p0) / py_g
            if p1 < -1e-12 or p1 > 1 + 1e-12:
                continue
            p1 = min(1.0, max(0.0, p1))
            ev, _ = group_eval(N, k, degr_g, py_g, p0, p1, pz)
            if ev * n_g > best[0]:
                best = (ev * n_g, (p0, p1))
        return best

    lo_t, hi_t = max(0.0, k - nH), min(float(k), float(nL))
    ts = np.linspace(lo_t, hi_t, n_t)
    grid = np.linspace(0.0, 1.0, n_s)
    best = (-np.inf, None)
    for t in ts:
        wl, al = group_best(nL, pyL, degr[0], t, grid)
        wh, ah = group_best(nH, pyH, degr[-1], k - t, grid)
        if al is None or ah is None:
            continue
        if wl + wh > best[0]:
            best = (wl + wh, (al[0], al[1], ah[0], ah[1]), t)

    # 局所細分化
    for _ in range(refine):
        t0 = best[2]
        dt = (hi_t - lo_t) / (n_t - 1)
        ts = np.linspace(max(lo_t, t0 - dt), min(hi_t, t0 + dt), 41)
        pi = best[1]
        g0 = np.linspace(max(0, pi[0] - 2 / (n_s - 1)), min(1, pi[0] + 2 / (n_s - 1)), 41)
        g2 = np.linspace(max(0, pi[2] - 2 / (n_s - 1)), min(1, pi[2] + 2 / (n_s - 1)), 41)
        for t in ts:
            wl, al = group_best(nL, pyL, degr[0], t, g0)
            wh, ah = group_best(nH, pyH, degr[-1], k - t, g2)
            if al is None or ah is None:
                continue
            if wl + wh > best[0]:
                best = (wl + wh, (al[0], al[1], ah[0], ah[1]), t)
        n_t, n_s = 41, 41

    pi = np.array(best[1])
    W, p = welfare_from_pi(N, k, nL, nH, degr, py, pi, pz)
    return W, p, pi


# ============================================================
# L1: 固定優先順位 masked top-k の全列挙（24 通り）
# ============================================================
def priority_pi(nL, nH, pyL, pyH, k, order):
    """優先順位 order（4 型の並び）で k 枠を埋める規則の、型別選択確率 π_{g,y}。

    型の実現数は n_{L1}~Bin(nL,pyL), n_{H1}~Bin(nH,pyH) で決まる。
    自分が型 τ である条件のもとで、他者の実現を厳密に列挙して
    π_τ = E[c_τ / n_τ] を計算する。
    """
    pi = {}
    for (g, y) in TYPES:
        n_own = nL if g == "L" else nH
        py_own = pyL if g == "L" else pyH
        n_oth = nH if g == "L" else nL
        py_oth = pyH if g == "L" else pyL
        acc = 0.0
        # 自群の他者 (n_own-1 台) のうち y=1 の数、他群 (n_oth 台) のうち y=1 の数
        for a in range(n_own):
            pa = binom.pmf(a, n_own - 1, py_own)
            if pa < 1e-18:
                continue
            for b in range(n_oth + 1):
                pb = binom.pmf(b, n_oth, py_oth)
                if pb < 1e-18:
                    continue
                own1 = a + (1 if y == 1 else 0)
                own0 = n_own - own1
                cnt = {}
                if g == "L":
                    cnt[("L", 1)], cnt[("L", 0)] = own1, own0
                    cnt[("H", 1)], cnt[("H", 0)] = b, n_oth - b
                else:
                    cnt[("H", 1)], cnt[("H", 0)] = own1, own0
                    cnt[("L", 1)], cnt[("L", 0)] = b, n_oth - b
                rem = k
                c_mine = 0
                for t in order:
                    take = min(cnt[t], rem)
                    rem -= take
                    if t == (g, y):
                        c_mine = take
                    if rem == 0:
                        break
                acc += pa * pb * (c_mine / cnt[(g, y)])
        pi[(g, y)] = acc
    return np.array([pi[("L", 0)], pi[("L", 1)], pi[("H", 0)], pi[("H", 1)]])


def best_priority(N, k, nL, nH, degr, py, pz=None):
    best = (-np.inf, None, None, None)
    rows = []
    for order in permutations(TYPES):
        pi = priority_pi(nL, nH, py[0], py[-1], k, order)
        ec = expected_C(nL, nH, py[0], py[-1], pi)
        assert abs(ec - k) < 1e-9, f"E[C]={ec} != k={k}"
        W, p = welfare_from_pi(N, k, nL, nH, degr, py, pi, pz)
        rows.append((order, W, p, pi))
        if W > best[0]:
            best = (W, p, pi, order)
    return best, rows


# ============================================================
# [w-check] 共有信号 w が無効であることの数値確認
# ============================================================
def w_irrelevance_check():
    """共有信号 w が (W, p*) に影響しないことの数値確認。

    解析的には: w は i.i.d. かつ (x,z,y) と独立なので、rec_i ~ Bern(π(w)) を w について
    周辺化すると Bern(π̄) と同一の連鎖になる。また C ≡ k なので rec から C について
    学ぶことがなく、p* も w に依存しない。

    数値確認には ROT（arm_D）を使う。ROT は **w を明示的に使うサイズ k 規則** であり、
    核心3ファイル側（structured.rule(rotate=True) + synthesis.exact_welfare +
    structured.p_needed_local）が w を陽に扱って評価している。これに対し本モジュールは
    ROT の**周辺確率だけ**を使って評価する。両者が全 k で一致すれば、w は周辺確率を
    通じてしか効かないことの直接証拠になる。
    """
    import four_arm as F
    worst = 0.0
    for N in (8, 16):
        degr = np.full(N, S.DEGR)
        py = np.full(N, S.PY)
        for k in range(1, N):
            Wd, pd = F.arm_D(N, k)                                   # w を陽に扱う核心実装
            Wm, pm = H.eval_sizek(N, k, H.pi_rotation(N, k), degr, py)   # 周辺確率のみ
            worst = max(worst, abs(Wd - Wm), abs(pd - pm))
    return worst


def main():
    envs = ES.validation_envs()
    frozen = json.load(open(paths.ARTIFACTS / "frozen_hand_design.json"))
    beta_star, rho_star = frozen["beta_star"], frozen["rho_star"]
    print("=" * 96)
    print("step4a — 公開情報クラスの厳密上限（validation のみ、test 封緘）")
    print(f"  凍結手設計: β*={beta_star}, ρ*={rho_star}")
    print("=" * 96)

    wchk = w_irrelevance_check()
    print(f"\n[w-check] 共有信号 w は周辺確率を通じてしか効かない: "
          f"w を陽に扱う核心実装(arm_D) vs 周辺確率のみの評価、"
          f"N∈{{8,16}} 全 k で最大差 = {wchk:.2e} "
          f"[{'OK' if wchk < 1e-11 else 'FAIL'}]")
    print("  → 公開情報クラスは (π_L0, π_L1, π_H0, π_H1) の 4 次元に厳密縮約される\n")

    hdr = (f"{'環境':<20}{'UNI':>8}{'手設計':>8}{'L1(top-k)':>10}"
           f"{'U(上限)':>9}{'FB':>8} | {'U/手設計':>9}{'L1/手設計':>10}{'U/FB':>7}")
    print(hdr)
    out = []
    for e in envs:
        N, k, d, dy = e["N"], e["k"], e["delta"], e["delta_y"]
        degr, py, group = ES.attributes(N, d, dy)
        nL = N // 2
        nH = N - nL
        pz = S.PZ if e["pz"] is None else e["pz"]

        uni_pi = np.full(4, k / N)
        W_uni, p_uni = welfare_from_pi(N, k, nL, nH, degr, py, uni_pi, pz)

        # 手設計代表（step3 で凍結）
        pia = H.pi_attribute_weighted(N, k, degr, beta_star)
        Wa, pa = H.eval_sizek(N, k, pia, degr, py, pz)
        kL = int(np.clip(int(round(rho_star * k)), max(0, k - nH), min(k, nL)))
        pig = H.pi_group_concentration(N, group, kL, k - kL)
        Wg, pg = H.eval_sizek(N, k, pig, degr, py, pz)
        W_hd, p_hd = (Wa, pa) if Wa >= Wg else (Wg, pg)

        (W_l1, p_l1, pi_l1, order), rows = best_priority(N, k, nL, nH, degr, py, pz)
        W_u, p_u, pi_u = ceiling_U(N, k, nL, nH, degr, py, pz)
        fb = FB.solve_two_group(nL, nH, degr[0], degr[-1], py[0], py[-1])

        out.append(dict(env=e, W_uni=W_uni, p_uni=p_uni, W_hd=W_hd, p_hd=p_hd,
                        W_l1=W_l1, p_l1=p_l1, pi_l1=pi_l1.tolist(),
                        order_l1=[f"{g}{y}" for g, y in order],
                        W_u=W_u, p_u=p_u, pi_u=pi_u.tolist(), fb=fb))
        tag = f"N={N} k={k} Δ={d:.2f}"
        print(f"{tag:<20}{W_uni:>8.4f}{W_hd:>8.4f}{W_l1:>10.4f}{W_u:>9.4f}{fb:>8.4f} | "
              f"{(W_u/W_hd-1)*100:>8.3f}%{(W_l1/W_hd-1)*100:>9.3f}%{W_u/fb*100:>6.1f}%")

    print("\n" + "=" * 96)
    print("判定（δ_W = 3%, δ_p = 相対2% かつ 絶対0.005）")
    print("=" * 96)
    gains_u = [(r["W_u"] / r["W_hd"] - 1) * 100 for r in out]
    gains_l1 = [(r["W_l1"] / r["W_hd"] - 1) * 100 for r in out]
    gains_uni = [(r["W_u"] / r["W_uni"] - 1) * 100 for r in out]
    print(f"  U  vs 手設計代表 : 平均 {np.mean(gains_u):+.4f}%  最大 {np.max(gains_u):+.4f}%")
    print(f"  U  vs UNI        : 平均 {np.mean(gains_uni):+.4f}%  最大 {np.max(gains_uni):+.4f}%")
    print(f"  L1 vs 手設計代表 : 平均 {np.mean(gains_l1):+.4f}%  最大 {np.max(gains_l1):+.4f}%")
    print(f"  U の first-best 回収率: 平均 {np.mean([r['W_u']/r['fb'] for r in out])*100:.2f}%")
    verdict = "余地なし → honest null（exact 側で確定）" if max(gains_u) < 3.0 \
        else "余地あり → step4b で generic / diagnosis-informed DL を実装"
    print(f"\n  最大でも {max(gains_u):+.4f}% < δ_W=3%  →  {verdict}"
          if max(gains_u) < 3.0 else f"\n  最大 {max(gains_u):+.4f}% >= δ_W=3%  →  {verdict}")

    print("\n  上限 U を達成する π（型別選択確率）と、最良の固定優先順位:")
    for r in out:
        e = r["env"]
        pu = r["pi_u"]
        print(f"    N={e['N']} k={e['k']} Δ={e['delta']:.2f}: "
              f"π_L0={pu[0]:.4f} π_L1={pu[1]:.4f} π_H0={pu[2]:.4f} π_H1={pu[3]:.4f}"
              f"   | 最良順位 {'>'.join(r['order_l1'])}")

    print("\n  p*（認証指標）の比較:")
    for r in out:
        e = r["env"]
        dp_rel = (r["p_u"] - r["p_hd"]) / r["p_hd"] * 100
        print(f"    N={e['N']} k={e['k']} Δ={e['delta']:.2f}: "
              f"手設計 p*={r['p_hd']:.4f}  U の p*={r['p_u']:.4f}  "
              f"(相対 {dp_rel:+.3f}%, 絶対 {r['p_u']-r['p_hd']:+.5f})")

    with open(paths.RESULTS / "03_class_ceiling.json", "w") as f:
        json.dump([{k: (v.tolist() if isinstance(v, np.ndarray) else v)
                    for k, v in r.items()} for r in out], f, indent=1, default=str)
    print("\n-> 03_class_ceiling.json")


if __name__ == "__main__":
    main()
