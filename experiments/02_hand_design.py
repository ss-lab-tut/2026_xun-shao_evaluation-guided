"""step3(b)(c) — 異質環境の不変量検証 と 手設計代表の validation 確定

(b) 異質化後に matched-marginal / Var(C)=0 / 予算均衡 が保たれることを検証
(c) 属性加重（β）と群別濃度（(k_L,k_H)）を **validation のみ** で最適化し、
    その最良を「手設計代表」として凍結する

厳守:
  - test 環境には一切触れない（env_split.test_envs は封緘済み）
  - β と (k_L,k_H) は validation の厚生のみで決める
  - 両方式を評価し、弱い方だけを代表にしない
  - 凍結する対象は「未見の (N,k) にも適用できる形」でなければならない。
    そこで per-env の全列挙（spec の文言どおり）に加えて、
    転移可能な形（単一の β*、単一の配分比 ρ*）を validation 平均で選び、
    **test に適用するのは後者**とする。両者の差も報告する。
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import json

import numpy as np

import environments as ES
import evaluator as H
import first_best as FB
import paths
import synthesis as S

BETA_GRID = [0.0, 1.0, 2.0, 5.0, 10.0, 20.0, 30.0, 50.0, 75.0,
             100.0, 150.0, 200.0, 300.0, 500.0, 1000.0]
RHO_GRID = [round(r, 3) for r in np.linspace(0.0, 1.0, 21)]


def kL_from_rho(rho, k, nL, nH):
    """配分比 ρ を実現可能な整数 k_L に落とす（未見の (N,k) にも適用できる形）。"""
    lo, hi = max(0, k - nH), min(k, nL)
    return int(np.clip(int(round(rho * k)), lo, hi))


def eval_env(env, verbose=False):
    """1 つの環境で全方式を評価。"""
    N, k = env["N"], env["k"]
    degr, py, group = ES.attributes(N, env["delta"], env["delta_y"])
    pz = S.PZ if env["pz"] is None else env["pz"]
    nL = int((group == 0).sum())
    nH = N - nL
    out = {}

    # ---- 参照腕 ----
    pi_u = H.pi_uniform(N, k)
    out["UNI"] = dict(zip(("W", "p"), H.eval_sizek(N, k, pi_u, degr, py, pz)))
    out["UNI"]["inv"] = H.check_invariants(N, k, pi_u, "sizek")

    pi_r = H.pi_rotation(N, k)
    out["ROT"] = dict(zip(("W", "p"), H.eval_sizek(N, k, pi_r, degr, py, pz)))
    out["ROT"]["inv"] = H.check_invariants(N, k, pi_r, "sizek")

    out["IND"] = dict(zip(("W", "p"), H.eval_independent(N, pi_u, degr, py, pz)))
    out["IND"]["inv"] = H.check_invariants(N, k, pi_u, "independent")

    out["FIX"] = dict(zip(("W", "p"), H.eval_fixed(N, k, degr, py, pz=pz)))
    out["FIX"]["inv"] = H.check_invariants(N, k, np.array([1.0] * k + [0.0] * (N - k)),
                                           "fixed")

    # ---- 属性加重: β 全格子 ----
    aw = {}
    for b in BETA_GRID:
        pi_b = H.pi_attribute_weighted(N, k, degr, b)
        W, p = H.eval_sizek(N, k, pi_b, degr, py, pz)
        aw[b] = dict(W=W, p=p, inv=H.check_invariants(N, k, pi_b, "sizek"))
    out["ATTR"] = aw

    # ---- 群別濃度: (k_L,k_H) 全列挙 ----
    gc = {}
    for kL in range(max(0, k - nH), min(k, nL) + 1):
        kH = k - kL
        pi_g = H.pi_group_concentration(N, group, kL, kH)
        W, p = H.eval_sizek(N, k, pi_g, degr, py, pz)
        gc[kL] = dict(kH=kH, W=W, p=p, inv=H.check_invariants(N, k, pi_g, "sizek"))
    out["GRP"] = gc

    # ---- first-best（群単位縮約 DP、群をまたぐ売却順序は全列挙）----
    out["FB"] = FB.solve_two_group(nL, nH, degr[0], degr[-1], py[0], py[-1])
    return out


def main():
    ES.describe()
    envs = ES.validation_envs()
    print(f"\nvalidation 環境 {len(envs)} 件を評価します（test は封緘のまま）\n")

    res = []
    for e in envs:
        r = eval_env(e)
        res.append((e, r))
        print(f"  N={e['N']:2d} k={e['k']:2d} Δ={e['delta']:.2f} δy={e['delta_y']:.3f} "
              f"| UNI W={r['UNI']['W']:.4f} | FB={r['FB']:.4f}")

    # ---------------- (b) 不変量 ----------------
    print("\n" + "=" * 78)
    print("(b) 異質環境での不変量検証")
    print("=" * 78)
    ec_err = varc_sizek = bb_err = 0.0
    varc_ind = []
    for e, r in res:
        for name in ("UNI", "ROT", "FIX"):
            ec_err = max(ec_err, r[name]["inv"]["EC_err"])
            bb_err = max(bb_err, r[name]["inv"]["budget_err"])
            varc_sizek = max(varc_sizek, r[name]["inv"]["varC"])
        for b, d in r["ATTR"].items():
            ec_err = max(ec_err, d["inv"]["EC_err"])
            varc_sizek = max(varc_sizek, d["inv"]["varC"])
            bb_err = max(bb_err, d["inv"]["budget_err"])
        for kL, d in r["GRP"].items():
            ec_err = max(ec_err, d["inv"]["EC_err"])
            varc_sizek = max(varc_sizek, d["inv"]["varC"])
            bb_err = max(bb_err, d["inv"]["budget_err"])
        ec_err = max(ec_err, r["IND"]["inv"]["EC_err"])
        varc_ind.append(r["IND"]["inv"]["varC"])
    print(f"  matched-marginal  : max |E[C] - k| = {ec_err:.2e}  "
          f"[{'OK' if ec_err < 1e-10 else 'FAIL'}]   (全方式・全 validation 環境)")
    print(f"  Var(C)=0 (サイズk固定): max Var(C) = {varc_sizek:.2e}  "
          f"[{'OK' if varc_sizek == 0.0 else 'FAIL'}]   (UNI/ROT/FIX/属性加重/群別濃度)")
    print(f"  予算均衡          : max |課金総額 - 混雑総額| = {bb_err:.2e}  "
          f"[{'OK' if bb_err < 1e-12 else 'FAIL'}]")
    print(f"  参考: IND のみ Var(C)>0 (対照群として意図的) = "
          f"{min(varc_ind):.3f}..{max(varc_ind):.3f}")

    # ---------------- (c) 手設計代表 ----------------
    print("\n" + "=" * 78)
    print("(c) 手設計代表の validation 確定")
    print("=" * 78)

    def mean_perDER(vals):
        return float(np.mean(vals))

    # 単一 β* を validation 平均（1台あたり厚生）で選ぶ
    beta_score = {b: mean_perDER([r["ATTR"][b]["W"] / e["N"] for e, r in res])
                  for b in BETA_GRID}
    beta_star = max(beta_score, key=beta_score.get)

    # 単一 ρ* を validation 平均で選ぶ
    rho_score = {}
    for rho in RHO_GRID:
        vals = []
        for e, r in res:
            nL = e["N"] // 2
            kL = kL_from_rho(rho, e["k"], nL, e["N"] - nL)
            vals.append(r["GRP"][kL]["W"] / e["N"])
        rho_score[rho] = mean_perDER(vals)
    rho_star = max(rho_score, key=rho_score.get)

    print("\n  凍結パラメータ（validation のみで決定）")
    print(f"    属性加重  β* = {beta_star}   (validation 平均 W/N = {beta_score[beta_star]:.6f})")
    print(f"    群別濃度  ρ* = {rho_star}   (validation 平均 W/N = {rho_score[rho_star]:.6f})")
    print("    ρ* の意味: k_L = clip(round(ρ*·k), max(0,k-n_H), min(k,n_L))")

    print(f"\n  {'環境':<22} {'UNI':>8} {'ATTR(β*)':>9} {'GRP(ρ*)':>9} "
          f"{'代表':>8} {'p*代表':>8} {'FB':>8} {'FB比':>7} {'勝者':>6}")
    rep_rows = []
    for e, r in res:
        N, k = e["N"], e["k"]
        nL = N // 2
        kL = kL_from_rho(rho_star, k, nL, N - nL)
        a, g = r["ATTR"][beta_star], r["GRP"][kL]
        win = "ATTR" if a["W"] >= g["W"] else "GRP"
        rep = a if a["W"] >= g["W"] else g
        rep_rows.append(dict(env=e, W=rep["W"], p=rep["p"], win=win,
                             uni=r["UNI"]["W"], fb=r["FB"],
                             attr=a["W"], grp=g["W"], kL=kL))
        tag = f"N={N} k={k} Δ={e['delta']:.2f}"
        print(f"  {tag:<22} {r['UNI']['W']:>8.4f} {a['W']:>9.4f} {g['W']:>9.4f} "
              f"{rep['W']:>8.4f} {rep['p']:>8.4f} {r['FB']:>8.4f} "
              f"{rep['W']/r['FB']*100:>6.1f}% {win:>6}")

    # per-env オラクル（全列挙の最良）との差 = 凍結による損失
    loss_a, loss_g = [], []
    for e, r in res:
        best_a = max(d["W"] for d in r["ATTR"].values())
        best_g = max(d["W"] for d in r["GRP"].values())
        kL = kL_from_rho(rho_star, e["k"], e["N"] // 2, e["N"] - e["N"] // 2)
        loss_a.append((best_a - r["ATTR"][beta_star]["W"]) / best_a)
        loss_g.append((best_g - r["GRP"][kL]["W"]) / best_g)
    print("\n  凍結による損失（per-env 全列挙オラクル比、相対）")
    print(f"    属性加重: 平均 {np.mean(loss_a)*100:.4f}%  最大 {np.max(loss_a)*100:.4f}%")
    print(f"    群別濃度: 平均 {np.mean(loss_g)*100:.4f}%  最大 {np.max(loss_g)*100:.4f}%")

    n_attr = sum(1 for r in rep_rows if r["win"] == "ATTR")
    print("\n  手設計代表 = 両方式の validation 最良（環境ごとに強い方を採用）")
    n_grp = len(rep_rows) - n_attr
    print(f"    ATTR wins {n_attr}/{len(rep_rows)}, "
          f"GRP wins {n_grp}/{len(rep_rows)}")
    print(f"    validation 平均 W/N   = {np.mean([r['W']/r['env']['N'] for r in rep_rows]):.6f}")
    print(f"    validation 平均 p*    = {np.mean([r['p'] for r in rep_rows]):.6f}")
    print(f"    UNI 比の平均改善      = "
          f"{np.mean([(r['W']-r['uni'])/r['uni'] for r in rep_rows])*100:.3f}%")
    print(f"    first-best 回収率平均 = "
          f"{np.mean([r['W']/r['fb'] for r in rep_rows])*100:.2f}%")

    frozen = dict(beta_star=beta_star, rho_star=rho_star,
                  rule="rep = argmax_W(ATTR(beta*), GRP(rho*)) per environment",
                  beta_grid=BETA_GRID, rho_grid=RHO_GRID,
                  validation_envs=[{k: (v.tolist() if isinstance(v, np.ndarray) else v)
                                    for k, v in e.items()} for e, _ in res])
    with open(paths.ARTIFACTS / "frozen_hand_design.json", "w") as f:
        json.dump(frozen, f, indent=1)
    print("\n  -> frozen_hand_design.json に凍結（step5 まで変更しない）")


if __name__ == "__main__":
    main()
