"""step5 — 未見 test 環境での最終判定（**開封は一回だけ**）

step5_protocol.md の手順どおりに実行する:
  §2 各 test 環境で 7 項目を厳密評価
  §3 δ_W = 3%, δ_p = 相対2% かつ 絶対0.005 で機械判定
  §4 開封前に凍結した事前予測との照合（的中/乖離を明示）
  §4b 解釈規則 R1〜R3（Δ 不変性の扱い）
  §5 安全弁: DL の W が U を 1e-6 超えて上回ったら直ちに停止

凍結済み成果物のみを使う。開封後に手設計代表・DL 重み・閾値を一切変更しない。
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import json
import time

import paths
import numpy as np
import torch

import environments as ES
import first_best as FB
import evaluator as H
import seal
import deepsets as D4B
import synthesis as S
from design_class import best_priority, welfare_from_pi
from frontier import group_table, solve_with_cap

REASON = "step5 final evaluation, authorized by Xun"
N_T = N_S = 241
GUARD_TOL = 1e-6


def main():
    t_start = time.time()
    print("=" * 104)
    print("step5 — 未見 test 環境での最終判定")
    print("=" * 104)
    print(f"開封前の封緘状態: {'封緘中' if seal.is_sealed() else '開封済み'}")

    # ---------------- 開封（一回だけ） ----------------
    envs = ES.test_envs(unseal=True, reason=REASON)
    print(f"開封後の封緘状態: {'封緘中' if seal.is_sealed() else '開封済み'}")
    print(f"test 環境数: {len(envs)}")

    frozen = json.load(open(paths.ARTIFACTS / "frozen_hand_design.json"))
    beta_star, rho_star = frozen["beta_star"], frozen["rho_star"]
    print(f"凍結手設計: β*={beta_star}, ρ*={rho_star}")

    nets = {}
    for v in ("generic", "diagnosis"):
        net = D4B.DeepSets(v)
        net.load_state_dict(torch.load(paths.ARTIFACTS / f"model_{v}_seed10.pt"))
        net.eval()
        nets[v] = net
        print(f"凍結重み読込: model_{v}_seed10.pt "
              f"({sum(p.numel() for p in net.parameters())} パラメータ)")

    fb_cache = {}
    out = []
    for e in envs:
        N, k, d, dy = e["N"], e["k"], e["delta"], e["delta_y"]
        pz = S.PZ if e["pz"] is None else e["pz"]
        degr, py, group = ES.attributes(N, d, dy)
        nL, nH = N // 2, N - N // 2
        t0 = time.time()

        # 1. UNI
        W_uni, p_uni = H.eval_sizek(N, k, H.pi_uniform(N, k), degr, py, pz)
        # 2. FIX / IND / ROT
        W_fix, p_fix = H.eval_fixed(N, k, degr, py, pz=pz)
        W_ind, p_ind = H.eval_independent(N, H.pi_uniform(N, k), degr, py, pz)
        W_rot, p_rot = H.eval_sizek(N, k, H.pi_rotation(N, k), degr, py, pz)
        # 3. 手設計代表
        pia = H.pi_attribute_weighted(N, k, degr, beta_star)
        Wa, pa = H.eval_sizek(N, k, pia, degr, py, pz)
        kL = int(np.clip(int(round(rho_star * k)), max(0, k - nH), min(k, nL)))
        pig = H.pi_group_concentration(N, group, kL, k - kL)
        Wg, pg = H.eval_sizek(N, k, pig, degr, py, pz)
        W_hd, p_hd = (Wa, pa) if Wa >= Wg else (Wg, pg)
        hd_which = "ATTR" if Wa >= Wg else "GRP"
        # 4-5. DL 二変種（hard top-k、型実現数全列挙）
        env4b = D4B.make_env(N, k, d, dy, e["pz"])
        dl = {}
        for v in ("generic", "diagnosis"):
            pi = D4B.policy_pi(nets[v], env4b, hard=True)
            W, p = welfare_from_pi(N, k, nL, nH, degr, py, pi, pz)
            dl[v] = dict(W=W, p=p, pi=pi.tolist())
        # 6. U と U_c
        lo_t, hi_t = max(0.0, k - nH), min(float(k), float(nL))
        ts = np.linspace(lo_t, hi_t, N_T)
        WL, PL, PIL = group_table(N, k, nL, degr[0], py[0], ts, n_s=N_S, pz=pz)
        WH, PH, PIH = group_table(N, k, nH, degr[-1], py[-1], k - ts, n_s=N_S, pz=pz)
        cap = min(p_hd * 1.02, p_hd + 0.005)
        r_u = solve_with_cap(WL, PL, PIL, WH, PH, PIH, np.inf)
        r_c = solve_with_cap(WL, PL, PIL, WH, PH, PIH, cap)
        W_u, p_u = welfare_from_pi(N, k, nL, nH, degr, py, r_u["pi"], pz)
        W_c, p_c = welfare_from_pi(N, k, nL, nH, degr, py, r_c["pi"], pz)
        # L1: 固定優先順位 masked top-k の全列挙
        (W_l1, p_l1, pi_l1, order), _ = best_priority(N, k, nL, nH, degr, py, pz)
        # 7. first-best
        key = (N, d, dy)
        if key not in fb_cache:
            fb_cache[key] = FB.solve_two_group(nL, nH, degr[0], degr[-1], py[0], py[-1])
        fb = fb_cache[key]

        out.append(dict(N=N, k=k, delta=d, delta_y=dy,
                        W_uni=W_uni, p_uni=p_uni, W_fix=W_fix, p_fix=p_fix,
                        W_ind=W_ind, p_ind=p_ind, W_rot=W_rot, p_rot=p_rot,
                        W_hd=W_hd, p_hd=p_hd, hd_which=hd_which, hd_kL=kL,
                        generic=dl["generic"], diagnosis=dl["diagnosis"],
                        W_u=W_u, p_u=p_u, pi_u=list(r_u["pi"]),
                        W_c=W_c, p_c=p_c, pi_c=list(r_c["pi"]), cap=cap,
                        W_l1=W_l1, p_l1=p_l1,
                        order_l1=[f"{g}{y}" for g, y in order],
                        fb=fb, sec=time.time() - t0))
        print(f"  N={N} k={k} Δ={d:.2f} 評価完了 ({time.time()-t0:.0f}s)")

    # ---------------- 安全弁 ----------------
    print("\n" + "=" * 104)
    print("安全弁（§5）: DL の W が無制約上限 U を超えていないか")
    print("=" * 104)
    bad = []
    for r in out:
        for v in ("generic", "diagnosis"):
            if r[v]["W"] > r["W_u"] + GUARD_TOL:
                bad.append((r, v))
    if bad:
        print("  *** 安全弁作動: 4 次元縮約の反例。以降の判定を行わず停止する ***")
        for r, v in bad:
            print(f"    N={r['N']} k={r['k']} Δ={r['delta']}: {v} W={r[v]['W']:.8f} "
                  f"> U={r['W_u']:.8f}")
        json.dump(out, open(paths.RESULTS / "09_test_evaluation.json", "w"), indent=1)
        return
    mx = max(max(r[v]["W"] - r["W_u"] for v in ("generic", "diagnosis")) for r in out)
    print(f"  全 {2*len(out)} 件で W <= U を確認（最大でも U を {-mx:.2e} 下回る）")

    # ---------------- 結果表 ----------------
    print("\n" + "=" * 104)
    print("test 成績（厳密評価、hard top-k）")
    print("=" * 104)
    print(f"  {'環境':<20}{'UNI':>8}{'FIX':>8}{'IND':>8}{'ROT':>8}{'手設計':>8}"
          f"{'generic':>9}{'diagnosis':>10}{'U_c':>8}{'U':>8}{'FB':>8}")
    for r in out:
        tag = f"N={r['N']} k={r['k']} Δ={r['delta']:.2f}"
        print(f"  {tag:<20}{r['W_uni']:>8.4f}{r['W_fix']:>8.4f}{r['W_ind']:>8.4f}"
              f"{r['W_rot']:>8.4f}{r['W_hd']:>8.4f}{r['generic']['W']:>9.4f}"
              f"{r['diagnosis']['W']:>10.4f}{r['W_c']:>8.4f}{r['W_u']:>8.4f}{r['fb']:>8.4f}")

    print(f"\n  p*（認証指標。(W,p*) は必ず対で提示）")
    print(f"  {'環境':<20}{'手設計p*':>9}{'cap':>8}{'generic':>9}{'':>5}"
          f"{'diagnosis':>10}{'':>5}{'U_c':>8}{'U':>8}")
    for r in out:
        tag = f"N={r['N']} k={r['k']} Δ={r['delta']:.2f}"
        og = "OK" if r["generic"]["p"] <= r["cap"] + 1e-12 else "超過"
        od = "OK" if r["diagnosis"]["p"] <= r["cap"] + 1e-12 else "超過"
        print(f"  {tag:<20}{r['p_hd']:>9.4f}{r['cap']:>8.4f}"
              f"{r['generic']['p']:>9.4f}{og:>5}{r['diagnosis']['p']:>10.4f}{od:>5}"
              f"{r['p_c']:>8.4f}{r['p_u']:>8.4f}")

    # ---------------- 判定（§3） ----------------
    print("\n" + "=" * 104)
    print("判定（§3、δ_W=3% / δ_p=相対2% かつ 絶対0.005）")
    print("=" * 104)
    dhd = [(r["diagnosis"]["W"] / r["W_hd"] - 1) * 100 for r in out]
    dgen = [(r["diagnosis"]["W"] / r["generic"]["W"] - 1) * 100 for r in out]
    ghd = [(r["generic"]["W"] / r["W_hd"] - 1) * 100 for r in out]
    chd = [(r["W_c"] / r["W_hd"] - 1) * 100 for r in out]
    uhd = [(r["W_u"] / r["W_hd"] - 1) * 100 for r in out]
    reach = [r["diagnosis"]["W"] / r["W_u"] * 100 for r in out]
    nviol_d = sum(1 for r in out if r["diagnosis"]["p"] > r["cap"] + 1e-12)
    nviol_g = sum(1 for r in out if r["generic"]["p"] > r["cap"] + 1e-12)

    c1a = sum(1 for x in dhd if x >= 3.0)
    c1b = sum(1 for x in dgen if x >= 3.0)
    print(f"  条件1 diagnosis が手設計代表を δ_W 超: {c1a}/{len(out)} 環境 "
          f"(平均 {np.mean(dhd):+.4f}%, 最大 {np.max(dhd):+.4f}%)")
    print(f"        diagnosis が generic を δ_W 超  : {c1b}/{len(out)} 環境 "
          f"(平均 {np.mean(dgen):+.4f}%)")
    print(f"  条件2 diagnosis の p* が δ_p 以内     : "
          f"{len(out)-nviol_d}/{len(out)} 環境（超過 {nviol_d}）")
    print(f"  条件3 複数設定での安定性             : "
          f"手設計比の範囲 {min(dhd):+.3f}%..{max(dhd):+.3f}%")
    print(f"  条件4 計算時間                       : "
          f"1 環境あたり {min(r['sec'] for r in out):.0f}〜{max(r['sec'] for r in out):.0f} 秒")
    win = (c1a == len(out) and c1b == len(out) and nviol_d == 0)
    print(f"\n  勝利条件（4 条件すべて充足）: {'充足' if win else '**不充足**'}")
    print(f"  参考: generic vs 手設計代表 平均 {np.mean(ghd):+.4f}% "
          f"(範囲 {min(ghd):+.3f}..{max(ghd):+.3f}), δ_p 超過 {nviol_g}/{len(out)}")
    print(f"  参考: U_c vs 手設計代表 平均 {np.mean(chd):+.4f}% 最大 {np.max(chd):+.4f}% "
          f"→ δ_W 超は {sum(1 for x in chd if x >= 3)}/{len(out)} 環境")
    print(f"  参考: U   vs 手設計代表 平均 {np.mean(uhd):+.4f}% 最大 {np.max(uhd):+.4f}%")

    if not win:
        print("\n  → honest null。該当する null 条件:")
        if not (c1a == len(out) and c1b == len(out)):
            print(f"     ・W 差が δ_W 未満の環境がある（手設計比 {c1a}/{len(out)}, "
                  f"generic 比 {c1b}/{len(out)} のみ δ_W 超）")
        if nviol_d > 0:
            print(f"     ・**W 向上と引き換えに認証指標が δ_p を超えて悪化**"
                  f"（{nviol_d}/{len(out)} 環境、絶対 "
                  f"{min(r['diagnosis']['p']-r['p_hd'] for r in out):+.5f}〜"
                  f"{max(r['diagnosis']['p']-r['p_hd'] for r in out):+.5f}、閾値 0.005）")

    # ---------------- 事前予測との照合（§4） ----------------
    print("\n" + "=" * 104)
    print("事前予測（step4b 時に凍結、§4）との照合")
    print("=" * 104)
    preds = [
        ("diagnosis が U の 99% 超に到達", min(reach) > 99.0,
         f"実測 {min(reach):.2f}〜{max(reach):.2f}%"),
        ("diagnosis が手設計代表を +1〜+3.5% 上回る",
         1.0 <= min(dhd) and max(dhd) <= 3.5,
         f"実測 {min(dhd):+.3f}〜{max(dhd):+.3f}%"),
        ("diagnosis が δ_p を全環境で超過", nviol_d == len(out),
         f"実測 超過 {nviol_d}/{len(out)} 環境"),
        ("U_c は手設計代表を δ_W=3% 超えない", max(chd) < 3.0,
         f"実測 最大 {max(chd):+.4f}%"),
        ("generic は不安定（手設計比 -4.1〜+0.6% の範囲）",
         -4.1 - 1.0 <= min(ghd) and max(ghd) <= 0.6 + 1.0,
         f"実測 {min(ghd):+.3f}〜{max(ghd):+.3f}%"),
        ("結論は honest null", not win, "勝利条件不充足" if not win else "勝利条件充足"),
    ]
    nhit = 0
    for txt, hit, detail in preds:
        nhit += bool(hit)
        print(f"  [{'的中' if hit else '乖離'}] {txt}  — {detail}")
    print(f"\n  予測 {nhit}/{len(preds)} 的中")

    # ---------------- 解釈規則 R1-R3（§4b） ----------------
    print("\n" + "=" * 104)
    print("解釈規則 R1〜R3 の適用（Δ 不変性）")
    print("=" * 104)
    for (N, k) in sorted({(r["N"], r["k"]) for r in out}):
        rs = [r for r in out if r["N"] == N and r["k"] == k]
        if len(rs) < 2:
            continue
        pis = {r["delta"]: tuple(np.round(r["diagnosis"]["pi"], 6)) for r in rs}
        same = len(set(pis.values())) == 1
        print(f"  N={N} k={k}: diagnosis の π が Δ={sorted(pis)} で"
              f"{'完全一致（Δ 不変を確認）' if same else '相違'}")
        for r in rs:
            print(f"    Δ={r['delta']:.2f}: diagnosis W={r['diagnosis']['W']:.4f} / "
                  f"U={r['W_u']:.4f} / U_c={r['W_c']:.4f} / 手設計={r['W_hd']:.4f}")
    print("  → R1: 上記の強度外挿成績は「強度への頑健性」の証拠として引用しない。")
    print("       「強度情報なしで y 条件構造のみで到達できる水準」としてのみ引用する。")
    print("  → R3: 主判定は δ_W / δ_p のみで行った（上記は判定に算入していない）。")

    json.dump(out, open(paths.RESULTS / "09_test_evaluation.json", "w"), indent=1, default=float)
    print(f"\n-> 09_test_evaluation.json  （総実行時間 {time.time()-t_start:.0f}s）")
    print(f"終了時の封緘状態: {'封緘中' if seal.is_sealed() else '開封済み（step5 で開封）'}")


if __name__ == "__main__":
    main()
