"""step4b — generic / diagnosis-informed Deep Sets（同一アーキ・同一規模・seed 10）

構成:
  1. torch_group_eval : 微分可能な厳密評価器（numpy 版と一致することを検証）
  2. DeepSets         : 置換同変 h_i=φ(x_i^pub), g=ρ(Σh_j), s_i=ψ(h_i,g)
                        generic と diagnosis-informed は **層数・hidden・パラメータ数が完全に同一**で、
                        異なるのは (i) 入力属性の選択, (ii) ρ に渡す集約スカラー のみ
  3. policy_pi        : 学習済み方策から型別選択確率 π_{g,y} を厳密に取り出す
                        （型実現数を全列挙、leave-one-out。評価時は hard top-k）

spec 準拠:
  - 入力は公開情報のみ（DEGR_i, P_Y,i, y_i, z, w, k/N, 1/N）。私的な x_i と将来情報は使わない
  - masked top-k（サイズ k 固定）。学習は soft top-k、評価は hard top-k
  - 2〜4 層、hidden 64、学習 seed 10
  - 訓練の教師に厳密 welfare を使う（exact evaluator を錨に）
  - test 非開封
"""
import numpy as np
import torch
from scipy.stats import binom

import seal
import synthesis as S

torch.set_default_dtype(torch.float64)
HOLD, SELL = S.HOLD, S.SELL
TYPES = [("L", 0), ("L", 1), ("H", 0), ("H", 1)]


# ============================================================
# 1. 微分可能な厳密評価器（サイズ k 固定クラス）
# ============================================================
def _er_table(N, k, degr_g):
    """ER[(z,rec,x,a)]。π に依存しないので定数。C≡k（z=1）/ 0（z=0）。"""
    ER = {}
    for z in range(2):
        for rec in (HOLD, SELL):
            cmi = (k - 1 if rec == SELL else k) if z == 1 else 0
            for a in (HOLD, SELL):
                C = cmi + (1 if a == SELL else 0)
                for x in range(2):
                    if a == SELL:
                        v = S.PI[z] - 2 * S.KAPPA * (C / N) - (degr_g if x == 1 else S.C_BUY)
                    else:
                        v = S.V_HOLD
                    ER[(z, rec, x, a)] = v - S.charge(C, N)
    return ER


def torch_group_eval(N, k, degr_g, py_g, pi0, pi1, pz=None):
    """群 g の DER 1 台の期待私的報酬（torch, 微分可能）。pi0/pi1 は tensor。"""
    seal.check('step4b.torch_group_eval', N=N, degr=degr_g, py=py_g, pz=pz)
    pz = S.PZ if pz is None else pz
    ER = _er_table(N, k, degr_g)
    pzt = torch.as_tensor(pz)
    idx = lambda x, z: 2 * x + z

    def w(z, y, rec):
        py = py_g if y == 1 else 1 - py_g
        p = (pi0 if y == 0 else pi1) if z == 1 else torch.zeros((), dtype=torch.float64)
        return py * (p if rec == SELL else 1 - p)

    rows, bs = [], []
    for x in range(2):
        for z in range(2):
            coef = [torch.zeros((), dtype=torch.float64) for _ in range(4)]
            coef[idx(x, z)] = coef[idx(x, z)] + 1.0
            bb = torch.zeros((), dtype=torch.float64)
            for y in (0, 1):
                for rec in (HOLD, SELL):
                    ww = w(z, y, rec)
                    bb = bb + ww * ER[(z, rec, x, rec)]
                    x2 = S.next_x(rec, x, y)
                    for z2 in range(2):
                        j = idx(x2, z2)
                        coef[j] = coef[j] - ww * S.GAMMA_D * pzt[z, z2]
            rows.append(torch.stack(coef))
            bs.append(bb)
    A = torch.stack(rows)
    b = torch.stack(bs)
    Vf = torch.linalg.solve(A, b).reshape(2, 2)

    # 定常 (x,z)
    prows = []
    for x in range(2):
        for z in range(2):
            coef = [torch.zeros((), dtype=torch.float64) for _ in range(4)]
            for y in (0, 1):
                for rec in (HOLD, SELL):
                    ww = w(z, y, rec)
                    x2 = S.next_x(rec, x, y)
                    for z2 in range(2):
                        coef[idx(x2, z2)] = coef[idx(x2, z2)] + ww * pzt[z, z2]
            prows.append(torch.stack(coef))
    P = torch.stack(prows)
    M = torch.cat([(P.T - torch.eye(4))[:3], torch.ones(1, 4)])
    rhs = torch.tensor([0.0, 0.0, 0.0, 1.0])
    d = torch.linalg.solve(M, rhs).reshape(2, 2)

    ev = torch.zeros((), dtype=torch.float64)
    for x in range(2):
        for z in range(2):
            for y in (0, 1):
                for rec in (HOLD, SELL):
                    ev = ev + d[x, z] * w(z, y, rec) * ER[(z, rec, x, rec)]
    return ev


def torch_welfare(N, k, nL, nH, degr, py, pi, pz=None):
    evL = torch_group_eval(N, k, degr[0], py[0], pi[0], pi[1], pz)
    evH = torch_group_eval(N, k, degr[-1], py[-1], pi[2], pi[3], pz)
    return nL * evL + nH * evH


# ============================================================
# 2. Deep Sets（generic / diagnosis-informed で規模は完全に同一）
# ============================================================
D_IN = 7
HID = 64


class DeepSets(torch.nn.Module):
    """h_i = φ(x_i^pub), g = ρ([Σ_j h_j / N, s_agg]), s_i = ψ(h_i, g)

    variant='generic'   : 入力は公開属性を素朴に並べたもの、ρ の集約スカラーは n_{y=1}/N
    variant='diagnosis' : 入力は step4a の診断で特定した量（y=0 指標を先頭、費用の順位）、
                          ρ の集約スカラーは (n_{y=0} - k)/N（集約結合に対応した形）
    層数・hidden・パラメータ数は完全に同一。
    """

    def __init__(self, variant, hid=HID):
        super().__init__()
        self.variant = variant
        self.phi = torch.nn.Sequential(
            torch.nn.Linear(D_IN, hid), torch.nn.ReLU(),
            torch.nn.Linear(hid, hid), torch.nn.ReLU())
        self.rho = torch.nn.Sequential(
            torch.nn.Linear(hid + 1, hid), torch.nn.ReLU())
        self.psi = torch.nn.Sequential(
            torch.nn.Linear(2 * hid, hid), torch.nn.ReLU(),
            torch.nn.Linear(hid, 1))

    def type_features(self, env, z, w):
        """4 型の入力ベクトル。型実現数には依存しない（依存するのは ρ 側だけ）。"""
        N, k = env["N"], env["k"]
        dL, dH = env["degr_L"], env["degr_H"]
        pL, pH = env["py_L"], env["py_H"]
        feats = []
        for (g, y) in TYPES:
            dg = dL if g == "L" else dH
            pg = pL if g == "L" else pH
            if self.variant == "generic":
                f = [dg, pg, float(y), float(z), float(w), k / N, 1.0 / N]
            else:
                dbar = 0.5 * (dL + dH)
                dsp = max(1e-9, abs(dH - dL))
                pbar = 0.5 * (pL + pH)
                psp = abs(pH - pL) if abs(pH - pL) > 1e-12 else 1.0
                f = [1.0 - float(y), (dg - dbar) / dsp, (pg - pbar) / psp,
                     k / N, 1.0 / N, float(z), float(w)]
            feats.append(f)
        return torch.tensor(feats)

    def type_h(self, env, z, w):
        return self.phi(self.type_features(env, z, w))         # (4, hid)

    def scores_batch(self, env, h, counts, z, w):
        """counts: (R,4) の型実現数テンソル → スコア (R,4)。全実現を一括で処理する。"""
        N, k = env["N"], env["k"]
        pooled = (counts @ h) / N                              # (R, hid)
        nY1 = counts[:, 1] + counts[:, 3]
        agg = (nY1 / N) if self.variant == "generic" else ((N - nY1 - k) / N)
        g = self.rho(torch.cat([pooled, agg.unsqueeze(1)], dim=1))     # (R, hid)
        R = counts.shape[0]
        hid = h.shape[1]
        he = h.unsqueeze(0).expand(R, 4, hid)
        ge = g.unsqueeze(1).expand(R, 4, hid)
        return self.psi(torch.cat([he, ge], dim=2)).squeeze(2)         # (R,4)


# ============================================================
# 3. 方策 -> 型別選択確率 π（型実現数を全列挙、leave-one-out）
# ============================================================
def _alloc_hard(scores, counts, k):
    """masked top-k をベクトル化。scores/counts: (R,4) → 選択台数 (R,4)。"""
    order = np.argsort(-scores, axis=1)
    cs = np.take_along_axis(counts, order, axis=1)
    before = np.cumsum(cs, axis=1) - cs
    take = np.clip(k - before, 0, cs)
    c = np.zeros_like(counts)
    np.put_along_axis(c, order, take, axis=1)
    return c


def _alloc_soft(scores, counts, k, temp):
    """soft top-k: 行ごとにしきい値 θ を二分探索（θ は勾配を通さない）。"""
    with torch.no_grad():
        lo = scores.min(dim=1).values - 12.0
        hi = scores.max(dim=1).values + 12.0
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            tot = (counts * torch.sigmoid((scores - mid.unsqueeze(1)) / temp)).sum(1)
            gt = tot > k
            lo = torch.where(gt, mid, lo)
            hi = torch.where(gt, hi, mid)
        theta = 0.5 * (lo + hi)
    return torch.sigmoid((scores - theta.unsqueeze(1)) / temp)


def _realizations(env):
    """(自分の型 j, 他者の実現) を全列挙し、型実現数の配列と重みを返す。"""
    nL, nH = env["nL"], env["nH"]
    pyL, pyH = env["py_L"], env["py_H"]
    cnts, wts, own = [], [], []
    for j, (g, y) in enumerate(TYPES):
        n_own, py_own = (nL, pyL) if g == "L" else (nH, pyH)
        n_oth, py_oth = (nH, pyH) if g == "L" else (nL, pyL)
        for a in range(n_own):
            pa = binom.pmf(a, n_own - 1, py_own)
            if pa < 1e-14:
                continue
            for b in range(n_oth + 1):
                pb = binom.pmf(b, n_oth, py_oth)
                if pb < 1e-14:
                    continue
                own1 = a + (1 if y == 1 else 0)
                c = {}
                if g == "L":
                    c[("L", 1)], c[("L", 0)] = own1, n_own - own1
                    c[("H", 1)], c[("H", 0)] = b, n_oth - b
                else:
                    c[("H", 1)], c[("H", 0)] = own1, n_own - own1
                    c[("L", 1)], c[("L", 0)] = b, n_oth - b
                cnts.append([c[t] for t in TYPES])
                wts.append(pa * pb)
                own.append(j)
    return (np.array(cnts, dtype=float), np.array(wts), np.array(own))


def policy_pi(net, env, hard=True, temp=0.05, Wn=2):
    """学習済み方策の型別選択確率 π = (π_L0, π_L1, π_H0, π_H1) を厳密に計算。

    z=1 のみ売却（frozen class と同じ matched-marginal 設定）。
    共有信号 w は step4a で無効と示されているが、spec 通り入力に与え w について平均する。
    型実現数は全列挙（leave-one-out）なので標本誤差はない。
    """
    k = env["k"]
    if "_real" not in env:
        env["_real"] = _realizations(env)
    cnts, wts, own = env["_real"]
    ct = torch.tensor(cnts)
    acc = [0.0] * 4 if hard else [torch.zeros((), dtype=torch.float64)] * 4
    for wsig in range(Wn):
        h = net.type_h(env, z=1, w=wsig)
        s = net.scores_batch(env, h, ct, z=1, w=wsig)
        if hard:
            c = _alloc_hard(s.detach().numpy(), cnts, k)
            frac = c / np.maximum(cnts, 1e-12)
        else:
            frac = _alloc_soft(s, ct, k, temp)
        for j in range(4):
            m = own == j
            if hard:
                acc[j] += float((wts[m] * frac[m, j]).sum()) / Wn
            else:
                acc[j] = acc[j] + (torch.tensor(wts[m]) * frac[m, j]).sum() / Wn
    return np.array(acc) if hard else torch.stack(acc)


def make_env(N, k, delta, delta_y, pz=None):
    import environments as ES
    degr, py, group = ES.attributes(N, delta, delta_y)
    nL = N // 2
    return dict(N=N, k=k, nL=nL, nH=N - nL, degr=degr, py=py, group=group,
                degr_L=float(degr[0]), degr_H=float(degr[-1]),
                py_L=float(py[0]), py_H=float(py[-1]), pz=pz,
                delta=delta, delta_y=delta_y)


# ============================================================
# 検証: torch 評価器 vs numpy 評価器
# ============================================================
if __name__ == "__main__":
    import evaluator as H
    import environments as ES
    print("torch 評価器 vs numpy 厳密評価器の一致検証")
    worst = 0.0
    rng = np.random.default_rng(0)
    for e in ES.validation_envs():
        env = make_env(e["N"], e["k"], e["delta"], e["delta_y"])
        N, k, nL, nH = env["N"], env["k"], env["nL"], env["nH"]
        for _ in range(5):
            pi = rng.uniform(0.05, 0.95, 4)
            pi = pi * (k / (nL * ((1 - env["py_L"]) * pi[0] + env["py_L"] * pi[1])
                            + nH * ((1 - env["py_H"]) * pi[2] + env["py_H"] * pi[3])))
            if pi.max() > 1:
                continue
            wt = float(torch_welfare(N, k, nL, nH, env["degr"], env["py"],
                                     [torch.tensor(v) for v in pi]))
            from design_class import welfare_from_pi
            wn, _ = welfare_from_pi(N, k, nL, nH, env["degr"], env["py"], pi)
            worst = max(worst, abs(wt - wn))
    print(f"  最大差 = {worst:.2e} [{'OK' if worst < 1e-10 else 'FAIL'}]")

    for v in ("generic", "diagnosis"):
        net = DeepSets(v)
        n = sum(p.numel() for p in net.parameters())
        print(f"  {v:<10} パラメータ数 = {n}")
