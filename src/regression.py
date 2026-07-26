"""Regression tests for the exact evaluator.

The tolerances are those fixed before implementation and are not relaxed:

    T1  p* of four representative rules: one-shot deviation against a DP bisection,
        residual <= 5e-5
    T2  closed form W_UNI - W_IND == P(z=1)(gamma + 2 kappa) q (1-q), residual <= 1e-10
    T3  ROT and UNI coincide in W and p* at k = N/2, difference <= 1e-12
    T4  budget balance: total charge equals total congestion cost

The exact side uses no randomness, so no seeds are involved. No test environment is
touched.
"""
import four_arm as F
import structured as ST
import synthesis as S

TOL_T1, TOL_T2, TOL_T3 = 5e-5, 1e-10, 1e-12
results = []


def report(name, ok, detail):
    results.append((name, ok, detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}: {detail}")


# ---------------- T1: one-shot deviation against a DP bisection ----------------
def p_needed_dp(nu, q, N, lo=0.0, hi=8.0, iters=60):
    """Smallest penalty at which every agent's exact exploitability vanishes.

    ``exact_exploitability`` returns best-response value minus compliance value with the
    penalty already applied, and is decreasing in the penalty, so a bisection is valid.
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
    print("\nT1  p*: one-shot deviation vs DP bisection (N=%d, residual <= %g)"
          % (N, TOL_T1))
    rules = [
        ("all hold",                  dict(k_by_z=[0, 0]),  2.1047),
        ("first five sell when high",  dict(k_by_z=[0, 5]),  1.8391),
        ("all sell when high",         dict(k_by_z=[0, N]),  0.4362),
        ("first three always sell",    dict(k_by_z=[3, 3]),  2.1366),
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
               f"local={p_local:.6f} dp={p_dp:.6f} residual={resid:.2e} "
               f"(reference {expected}, difference {ref:.2e})")


# ---------------- T2: the closed form for W_UNI - W_IND ----------------
def t2_closed_form():
    print("\nT2  closed form W_UNI - W_IND = P(z=1)(gamma+2kappa)q(1-q) "
          "(residual <= %g)" % TOL_T2)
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
                       f"diff={W_uni - W_ind:.12f} closed={closed:.12f} residual={resid:.2e}")
        # summarise all k in one line
        worst = max(abs((F.arm_C(N, k)[0] - F.arm_B(N, k)[0])
                        - pz1 * (S.GAMMA_N + 2 * S.KAPPA) * (k / N) * (1 - k / N))
                    for k in range(1, N))
        report(f"T2 N={N} worst residual over all k", worst <= TOL_T2, f"{worst:.2e}")


# ---------------- T3: ROT coincides with UNI at k = N/2 ----------------
def t3_rot_equals_uni():
    print("\nT3  ROT == UNI at k = N/2 (difference <= %g)" % TOL_T3)
    for N in (8, 16):
        k = N // 2
        W_u, p_u = F.arm_C(N, k)
        W_r, p_r = F.arm_D(N, k)
        dW, dp = abs(W_u - W_r), abs(p_u - p_r)
        report(f"T3 N={N} k={k}", dW <= TOL_T3 and dp <= TOL_T3,
               f"dW={dW:.2e} dp*={dp:.2e}  (W={W_u:.6f}, p*={p_u:.6f})")


# ---------------- T4: budget balance ----------------
def t4_budget_balance():
    print("\nT4  budget balance: total charge equals total congestion cost")
    worst = 0.0
    for N in (8, 16, 32):
        for C in range(N + 1):
            total_charge = N * S.charge(C, N)     # summed over all DERs
            congestion = S.GAMMA_N * C * C / N    # network congestion cost
            worst = max(worst, abs(total_charge - congestion))
    report("T4 budget balance", worst <= 1e-12, f"largest deviation={worst:.2e}")


def run_all():
    print("=" * 70)
    print("Exact evaluator regression tests")
    print("=" * 70)
    t1_deviation_vs_dp(8)
    t2_closed_form()
    t3_rot_equals_uni()
    t4_budget_balance()

    print("\n" + "=" * 70)
    n_fail = sum(1 for _, ok, _ in results if not ok)
    if n_fail:
        print(f"FAILED: {n_fail}/{len(results)} checks did not pass")
    else:
        print(f"PASSED: all {len(results)} checks")
    print("=" * 70)

    return results


if __name__ == "__main__":
    run_all()
