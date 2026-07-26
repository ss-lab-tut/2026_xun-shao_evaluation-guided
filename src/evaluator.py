"""異質環境の厳密評価器（DEGR_i・P_Y,i が DER 別）

核心3ファイル（synthesis / structured / four_arm）は改変しない。本モジュールは
four_arm.stationary_and_values と**同一の構造**を属性ベクトル化しただけのもので、
異質性を消すと四腕の値に厳密一致することを自己テストで保証する。

厳守する不変量（指示書の step3 制約 (2)）:
  - matched-marginal : どの腕も z=1 での期待濃度 E[C] = k を持つ
  - Var(C) = 0       : UNI / 属性加重 / 群別濃度 はサイズ k 固定抽選 → C ≡ k
  - 予算均衡         : 課金総額 = 混雑総額（厳密）
これが崩れると learned mediator との比較が「診断の効果」でなく
「分散チャネルの差」を測ってしまう。

サイズ k 固定設計の構造的事実（これが評価を厳密かつ安価にする）:
  |S| = k が常に成り立つので、周辺確率 π_i がどうであれ
      C_{-i} | rec_i=SELL = k-1,   C_{-i} | rec_i=HOLD = k
  が決定的に定まる。よって DER ごとの独立な 4 状態計算で厳密に評価できる。
"""
from itertools import combinations

import numpy as np
from scipy.stats import binom

import seal
import synthesis as S

HOLD, SELL = S.HOLD, S.SELL


# ============================================================
# 包含確率（条件付きポアソン抽出: P(S) ∝ Π_{i∈S} w_i, |S|=k）
# ============================================================
def _esym(w, k):
    """基本対称式 e_0..e_k を返す。"""
    e = np.zeros(k + 1)
    e[0] = 1.0
    for wi in w:
        for j in range(min(k, len(e) - 1), 0, -1):
            e[j] += wi * e[j - 1]
    return e


def inclusion_probs(w, k):
    """条件付きポアソン抽出のサイズ k 包含確率 π_i。Σ_i π_i = k を厳密に満たす。"""
    w = np.asarray(w, dtype=float)
    n = len(w)
    if k == 0:
        return np.zeros(n)
    if k == n:
        return np.ones(n)
    ek = _esym(w, k)[k]
    pi = np.empty(n)
    for i in range(n):
        rest = np.delete(w, i)
        pi[i] = w[i] * _esym(rest, k - 1)[k - 1] / ek
    return pi


def inclusion_probs_bruteforce(w, k):
    """全部分集合を列挙する参照実装（小 N の検証専用）。"""
    w = np.asarray(w, dtype=float)
    n = len(w)
    tot = 0.0
    acc = np.zeros(n)
    for S_ in combinations(range(n), k):
        p = float(np.prod(w[list(S_)]))
        tot += p
        for i in S_:
            acc[i] += p
    return acc / tot


# ============================================================
# DER 単位の厳密評価（four_arm.stationary_and_values の属性ベクトル版）
# ============================================================
def _as_rec_prob(rec_dist):
    """[p_z0, p_z1] または (2,2) の [z][y] 表を、常に (2,2) の rec_prob に正規化。"""
    a = np.asarray(rec_dist, dtype=float)
    if a.ndim == 1:
        return np.repeat(a[:, None], 2, axis=1)      # y に依存しない
    assert a.shape == (2, 2)
    return a


def _der_eval(N, degr_i, py_i, rec_dist, cminus, pz, pi_price=None):
    """1 台の DER の期待私的報酬と一段逸脱利得。

    rec_dist は
      - [p_z0, p_z1]           : P(rec=SELL | z)（y 非依存）
      - shape (2,2) の配列     : rec_prob[z][y] = P(rec=SELL | z, y)（y 条件）
    cminus[(z,rec)] = C_{-i} の pmf 配列。
    """
    PI = S.PI if pi_price is None else pi_price
    rp = _as_rec_prob(rec_dist)

    def base(a, x, z, C):
        if a == SELL:
            return PI[z] - 2 * S.KAPPA * (C / N) - (degr_i if x == 1 else S.C_BUY)
        return S.V_HOLD

    ER = {}
    for z in range(2):
        for rec in (HOLD, SELL):
            dm = cminus[(z, rec)]
            cs = np.arange(len(dm))
            for a in (HOLD, SELL):
                C = cs + (1 if a == SELL else 0)
                ER[(z, rec, 0, a)] = float(dm @ np.array(
                    [base(a, 0, z, float(c)) - S.charge(float(c), N) for c in C]))
                ER[(z, rec, 1, a)] = float(dm @ np.array(
                    [base(a, 1, z, float(c)) - S.charge(float(c), N) for c in C]))

    idx = lambda x, z: 2 * x + z

    def _wt(z, y, rec):
        """P(y) * P(rec | z, y)"""
        py = py_i if y == 1 else 1 - py_i
        p = rp[z, y] if rec == SELL else 1 - rp[z, y]
        return py * p

    # 遵守価値 V_f(x,z): 4 元連立
    A = np.eye(4)
    b = np.zeros(4)
    for x in range(2):
        for z in range(2):
            r = idx(x, z)
            for y in (0, 1):
                for rec in (HOLD, SELL):
                    w = _wt(z, y, rec)
                    if w < 1e-15:
                        continue
                    b[r] += w * ER[(z, rec, x, rec)]
                    x2 = S.next_x(rec, x, y)
                    for z2 in range(2):
                        A[r, idx(x2, z2)] -= w * S.GAMMA_D * pz[z, z2]
    Vf = np.linalg.solve(A, b).reshape(2, 2)

    # 一段逸脱利得（遵守継続価値に対して）
    worst = 0.0
    for x in range(2):
        for z in range(2):
            for y in (0, 1):
                for rec in (HOLD, SELL):
                    if _wt(z, y, rec) < 1e-15:
                        continue

                    def val(a):
                        x2 = S.next_x(a, x, y)
                        return ER[(z, rec, x, a)] + S.GAMMA_D * float(pz[z] @ Vf[x2])
                    worst = max(worst, val(1 - rec) - val(rec))

    # 定常 (x,z): 4 状態の遷移行列を作って直接解く（反復より速く、厳密）
    P = np.zeros((4, 4))
    for x in range(2):
        for z in range(2):
            for y in (0, 1):
                for rec in (HOLD, SELL):
                    w = _wt(z, y, rec)
                    if w < 1e-15:
                        continue
                    x2 = S.next_x(rec, x, y)
                    for z2 in range(2):
                        P[idx(x, z), idx(x2, z2)] += w * pz[z, z2]
    M = np.vstack([(P.T - np.eye(4))[:3], np.ones(4)])
    d = np.linalg.solve(M, np.array([0.0, 0.0, 0.0, 1.0])).reshape(2, 2)

    ev = 0.0
    for x in range(2):
        for z in range(2):
            for y in (0, 1):
                for rec in (HOLD, SELL):
                    w = _wt(z, y, rec)
                    if w < 1e-15:
                        continue
                    ev += d[x, z] * w * ER[(z, rec, x, rec)]
    return ev, max(0.0, worst)


# ============================================================
# 規則の評価
# ============================================================
def eval_sizek(N, k, pi, degr, py, pz=None):
    """サイズ k 固定抽選（Var(C)=0）。周辺確率 pi は任意（Σpi = k が必要）。"""
    seal.check('hetero.eval_sizek', N=N, degr=degr, py=py, pz=pz)
    pz = S.PZ if pz is None else pz
    assert abs(float(np.sum(pi)) - k) < 1e-10, f"Σπ={np.sum(pi)} != k={k}"
    cm = {}
    for z in range(2):
        for rec in (HOLD, SELL):
            d0 = np.zeros(N + 1)
            if z == 1:
                d0[k - 1 if rec == SELL else k] = 1.0
            else:
                d0[0] = 1.0
            cm[(z, rec)] = d0
    W = 0.0
    worst = 0.0
    for i in range(N):
        ev, w = _der_eval(N, degr[i], py[i], [0.0, float(pi[i])], cm, pz)
        W += ev
        worst = max(worst, w)
    return W, worst


def eval_independent(N, pi, degr, py, pz=None):
    """独立 Bern(π_i)（IND 腕の異質版）。C_{-i} はポアソン二項。"""
    seal.check('hetero.eval_independent', N=N, degr=degr, py=py, pz=pz)
    pz = S.PZ if pz is None else pz
    W = 0.0
    worst = 0.0
    for i in range(N):
        others = np.delete(np.asarray(pi, float), i)
        dm = np.array([1.0])
        for p in others:
            dm = np.convolve(dm, [1 - p, p])
        dm = np.concatenate([dm, np.zeros(N + 1 - len(dm))])
        d0 = np.zeros(N + 1)
        d0[0] = 1.0
        cm = {(1, HOLD): dm, (1, SELL): dm, (0, HOLD): d0, (0, SELL): d0}
        ev, w = _der_eval(N, degr[i], py[i], [0.0, float(pi[i])], cm, pz)
        W += ev
        worst = max(worst, w)
    return W, worst


def eval_fixed(N, k, degr, py, sel=None, pz=None):
    """固定部分集合（FIX 腕の異質版）。既定は先頭 k 台。"""
    seal.check('hetero.eval_fixed', N=N, degr=degr, py=py, pz=pz)
    pz = S.PZ if pz is None else pz
    sel = set(range(k)) if sel is None else set(sel)
    W = 0.0
    worst = 0.0
    for i in range(N):
        others = k - (1 if i in sel else 0)
        cm = {}
        for z in range(2):
            for rec in (HOLD, SELL):
                d0 = np.zeros(N + 1)
                d0[others if z == 1 else 0] = 1.0
                cm[(z, rec)] = d0
        ev, w = _der_eval(N, degr[i], py[i],
                          [0.0, 1.0 if i in sel else 0.0], cm, pz)
        W += ev
        worst = max(worst, w)
    return W, worst


# ============================================================
# 手設計方式（step3 の比較列）
# ============================================================
def pi_uniform(N, k):
    return np.full(N, k / N)


def pi_attribute_weighted(N, k, degr, beta):
    """属性加重: w_i ∝ exp(-β·DEGR_i) のサイズ k 非復元抽選（条件付きポアソン）。

    重みは正の定数倍に対して不変なので、w<=1 になるよう min を基準に正規化して
    大きい β でのオーバーフローを避ける（β->∞ で群貪欲に収束）。
    """
    degr = np.asarray(degr, float)
    w = np.exp(-beta * (degr - degr.min()))
    return inclusion_probs(w, k)


def pi_rotation(N, k, Wn=2):
    """ROT の異質版: 公開 Wn 値信号による回転。周辺確率のみで決まる（C ≡ k）。"""
    cnt = np.zeros(N)
    for w in range(Wn):
        for j in range(k):
            cnt[(j + w * k) % N] += 1
    return cnt / Wn


def pi_group_concentration(N, group, kL, kH):
    """群別濃度: 群 L から kL 台、群 H から kH 台（群内一様）。"""
    group = np.asarray(group)
    nL = int((group == 0).sum())
    nH = int((group == 1).sum())
    assert 0 <= kL <= nL and 0 <= kH <= nH
    pi = np.where(group == 0, kL / nL, kH / nH)
    return pi


# ============================================================
# 不変量の検査
# ============================================================
def check_invariants(N, k, pi, kind, verbose=False):
    """matched-marginal・Var(C)・予算均衡を検査して辞書で返す。"""
    pi = np.asarray(pi, float)
    EC = float(pi.sum())
    if kind == "sizek":
        varC = 0.0                              # C ≡ k（決定的）
    elif kind == "independent":
        varC = float((pi * (1 - pi)).sum())     # ポアソン二項
    elif kind == "fixed":
        varC = 0.0
    else:
        raise ValueError(kind)
    # 予算均衡: 全 C について 課金総額 == 混雑総額
    bb = max(abs(N * S.charge(C, N) - S.GAMMA_N * C * C / N) for C in range(N + 1))
    res = dict(EC=EC, EC_err=abs(EC - k), varC=varC, budget_err=bb)
    if verbose:
        print(f"    E[C]={EC:.12f} (誤差 {res['EC_err']:.2e})  "
              f"Var(C)={varC:.2e}  予算均衡誤差={bb:.2e}")
    return res


# ============================================================
# 自己テスト: 異質性を消すと四腕に厳密一致するか
# ============================================================
def _selftest():
    import four_arm as F
    print("=" * 72)
    print("evaluator.py 自己テスト — 異質性 Δ=0, δy=0 で四腕に一致するか")
    print("=" * 72)
    ok = True
    for N in (8, 16):
        degr = np.full(N, S.DEGR)
        py = np.full(N, S.PY)
        for k in range(1, N):
            Wc, pc = F.arm_C(N, k)
            Wh, ph = eval_sizek(N, k, pi_uniform(N, k), degr, py)
            Wb, pb = F.arm_B(N, k)
            Wi, pi_ = eval_independent(N, np.full(N, k / N), degr, py)
            Wa, pa = F.arm_A(N, k)
            Wf, pf = eval_fixed(N, k, degr, py)
            Wd, pd = F.arm_D(N, k)
            Wr, pr = eval_sizek(N, k, pi_rotation(N, k), degr, py)
            e = max(abs(Wc - Wh), abs(pc - ph), abs(Wb - Wi), abs(pb - pi_),
                    abs(Wa - Wf), abs(pa - pf), abs(Wd - Wr), abs(pd - pr))
            if e > 1e-11:
                ok = False
                print(f"  [FAIL] N={N} k={k} 最大差={e:.2e}")
        print(f"  N={N}: 全 k で UNI/IND/FIX/ROT の (W,p*) が四腕に一致 "
              f"[{'OK' if ok else 'FAIL'}]")

    # 包含確率: 再帰 vs 全列挙
    rng = np.random.default_rng(0)
    worst = 0.0
    for N, k in ((8, 3), (8, 5), (10, 4)):
        w = np.exp(rng.normal(0, 0.7, N))
        worst = max(worst, np.abs(inclusion_probs(w, k)
                                  - inclusion_probs_bruteforce(w, k)).max())
    print(f"  包含確率 再帰 vs 全列挙: 最大差={worst:.2e} "
          f"[{'OK' if worst < 1e-12 else 'FAIL'}]")

    # β=0 の属性加重は UNI に一致
    degr = np.array([0.06] * 4 + [0.14] * 4)
    d0 = np.abs(pi_attribute_weighted(8, 3, degr, 0.0) - pi_uniform(8, 3)).max()
    print(f"  β=0 の属性加重 == UNI: 最大差={d0:.2e} "
          f"[{'OK' if d0 < 1e-13 else 'FAIL'}]")
    return ok


if __name__ == "__main__":
    _selftest()
