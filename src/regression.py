"""step2 — exact evaluator の回帰テスト（CLAUDE_CODE_INSTRUCTIONS.md §4 step2）

判定基準（指示書より、緩和しない）:
  T1  代表4規則の p*: 一段逸脱(p_needed_local) vs DP二分探索  残差 <= 5e-5
  T2  閉形式:  W_UNI - W_IND  ==  P(z=1)(gamma + 2 kappa) q (1-q)   残差 <= 1e-10
  T3  k = N/2 で ROT と UNI の W・p* が一致            差 <= 1e-12
  T4  予算均衡: 課金総額 = 混雑総額

exact 側は乱数を使わない（指示書 §5-6: シード不要）。
test 環境には一切触れない。
"""
import numpy as np
import synthesis as S
import structured as ST
import four_arm as F

TOL_T1, TOL_T2, TOL_T3 = 5e-5, 1e-10, 1e-12
results = []


def report(name, ok, detail):
    results.append((name, ok, detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}: {detail}")


# ---------------- T1: p* 突合（一段逸脱 vs DP 二分探索） ----------------
def p_needed_dp(nu, q, N, lo=0.0, hi=8.0, iters=60):
    """DP 二分探索: 全 agent の exact_exploitability が 0 になる最小の p。

    exact_exploitability は罰金 p_enf 込みで最良応答価値 - 遵守価値を返す。
    p について単調減少なので二分探索できる。
    """
    Wn = nu.shape[1]
    loo = {(z, w): S.loo_convolutions(list(S.sell_probs(q, z, w)))
           for z in range(2) for w in range(Wn)}

    def gap(p):
        return max(S.exact_exploitability(nu, q, N, i, loo=loo, p_enf=p)
                   for i in range(N))

    if gap(lo) <= 1e-14:
        return 0.0
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        if gap(mid) > 1e-14:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def t1_deviation_vs_dp(N=8):
    print("\nT1  p*: 一段逸脱 vs DP二分探索 (N=%d, 残差 <= %g)" % (N, TOL_T1))
    rules = [
        ("全員HOLD",        dict(k_by_z=[0, 0]),  2.1047),
        ("上位5が高値SELL", dict(k_by_z=[0, 5]),  1.8391),
        ("全員高値SELL",    dict(k_by_z=[0, N]),  0.4362),
        ("上位3常時",       dict(k_by_z=[3, 3]),  2.1366),
    ]
    for name, kw, expected in rules:
        nu, q = ST.rule(N, **kw)
        p_local = ST.p_needed_local(nu, q, N)
        p_dp = p_needed_dp(nu, q, N)
        resid = abs(p_local - p_dp)
        ref = abs(p_local - expected)
        ok = resid <= TOL_T1 and ref <= 1e-3
        report(f"T1 {name}",
               ok,
               f"local={p_local:.6f} dp={p_dp:.6f} 残差={resid:.2e} "
               f"(指示書参照値 {expected} との差 {ref:.2e})")


# ---------------- T2: 閉形式 W_UNI - W_IND ----------------
def t2_closed_form():
    print("\nT2  閉形式 W_UNI - W_IND = P(z=1)(gamma+2kappa)q(1-q) (残差 <= %g)" % TOL_T2)
    pz1 = S.PZ_STAT[1]
    for N in (8, 16):
        for k in range(1, N):
            W_uni, _ = F.arm_C(N, k)
            W_ind, _ = F.arm_B(N, k)
            qk = k / N
            closed = pz1 * (S.GAMMA_N + 2 * S.KAPPA) * qk * (1 - qk)
            resid = abs((W_uni - W_ind) - closed)
            if resid > TOL_T2 or k in (N // 2,):
                report(f"T2 N={N} k={k}", resid <= TOL_T2,
                       f"diff={W_uni - W_ind:.12f} closed={closed:.12f} 残差={resid:.2e}")
        # 全 k をまとめて 1 行に
        worst = max(abs((F.arm_C(N, k)[0] - F.arm_B(N, k)[0])
                        - pz1 * (S.GAMMA_N + 2 * S.KAPPA) * (k / N) * (1 - k / N))
                    for k in range(1, N))
        report(f"T2 N={N} 全k最大残差", worst <= TOL_T2, f"{worst:.2e}")


# ---------------- T3: k=N/2 で ROT == UNI ----------------
def t3_rot_equals_uni():
    print("\nT3  k=N/2 で ROT == UNI (差 <= %g)" % TOL_T3)
    for N in (8, 16):
        k = N // 2
        W_u, p_u = F.arm_C(N, k)
        W_r, p_r = F.arm_D(N, k)
        dW, dp = abs(W_u - W_r), abs(p_u - p_r)
        report(f"T3 N={N} k={k}", dW <= TOL_T3 and dp <= TOL_T3,
               f"dW={dW:.2e} dp*={dp:.2e}  (W={W_u:.6f}, p*={p_u:.6f})")


# ---------------- T4: 予算均衡 ----------------
def t4_budget_balance():
    print("\nT4  予算均衡: 課金総額 = 混雑総額")
    worst = 0.0
    for N in (8, 16, 32):
        for C in range(N + 1):
            total_charge = N * S.charge(C, N)          # 各 grid への課金の総和
            congestion = S.GAMMA_N * C * C / N          # 系統混雑費用
            worst = max(worst, abs(total_charge - congestion))
    report("T4 予算均衡", worst <= 1e-12, f"最大乖離={worst:.2e}")


def run_all():
    print("=" * 70)
    print("step2 — exact evaluator 回帰テスト")
    print("=" * 70)
    t1_deviation_vs_dp(8)
    t2_closed_form()
    t3_rot_equals_uni()
    t4_budget_balance()

    print("\n" + "=" * 70)
    n_fail = sum(1 for _, ok, _ in results if not ok)
    if n_fail:
        print(f"step2 FAILED: {n_fail}/{len(results)} 項目が不合格 — 以降の step に進まない")
    else:
        print(f"step2 PASSED: {len(results)}/{len(results)} 項目すべて合格")
    print("=" * 70)

    return results


if __name__ == "__main__":
    run_all()
