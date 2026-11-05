"""Quantifying the diagnosis with the exact evaluator alone.

The question: can the exact ceiling of *any* implementable mechanism using public
information -- public attributes, the DER's own generation shock y_i, and the shared signal
w -- beat UNI or the hand-designed representative by delta_W = 3%?

The class reduces exactly, for three reasons.

1. Because C is identically k, DER i's reward depends only on its own (a_i, x_i, z) and a
   deterministic aggregate. Welfare therefore separates over DERs, and each DER's
   contribution is a function of its own selection marginal alone. The same holds for p*:
   the recommendation carries no information about C, so nothing is learned from it.
2. The shared signal w is inert. It is i.i.d. and independent of everything else, so a
   w-dependent selection probability gives exactly the same (W, p*) as its mean. This is
   confirmed numerically below.
3. y_t is i.i.d. and independent of x_t, which is determined by the history up to t-1, so y
   cannot identify which DERs are currently charged. It can act only through the
   preservation of future charging opportunities: making a DER with y = 1 sell destroys a
   charging opportunity.

It follows that for any memoryless, permutation-equivariant, public-information, fixed-size
mechanism, welfare and p* are determined by the four numbers

    pi_{g,y} = P(rec = SELL | group g, own y, z = 1),   g in {L, H}, y in {0, 1},

subject to E[C] = k, that is

    n_L[(1-p_L) pi_L0 + p_L pi_L1] + n_H[(1-p_H) pi_H0 + p_H pi_H1] = k.

Three quantities are reported.

    U        the optimum of that four-dimensional problem: an exact ceiling on every
             public-information mechanism, including randomized and count-dependent ones.
             No implementable mechanism exceeds it.
    L1       the best fixed-priority masked top-k rule, by enumerating all 24 orderings of
             the four types. This is exactly the deterministic rule that Deep Sets with a
             hard top-k can produce, given permutation equivariance.
    current  UNI and the frozen hand-designed representative.

Validation environments only; the test set is not touched.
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
# Exact evaluation of one DER of a group, conditioning on y
# ============================================================
def group_eval(N, k, degr_g, py_g, pi0, pi1, pz=None):
    """Expected private reward and one-shot deviation gain of one DER of group g.

    The selection probability is (pi0, pi1) according to the DER's own y in the high
    regime, and zero in the low regime.
    """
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
    """Exact W and p* from pi = (piL0, piL1, piH0, piH1)."""
    evL, pL = group_eval(N, k, degr[0], py[0], pi[0], pi[1], pz)
    evH, pH = group_eval(N, k, degr[-1], py[-1], pi[2], pi[3], pz)
    return nL * evL + nH * evH, max(pL, pH)


def expected_C(nL, nH, pyL, pyH, pi):
    return (nL * ((1 - pyL) * pi[0] + pyL * pi[1])
            + nH * ((1 - pyH) * pi[2] + pyH * pi[3]))


# ============================================================
# U: the optimum of the four-dimensional problem, an exact ceiling on the class
# ============================================================
def ceiling_U(N, k, nL, nH, degr, py, pz=None, n_t=241, n_s=241, refine=3):
    """Since the groups separate, split the expected selection count and solve two
    one-dimensional problems."""
    pyL, pyH = py[0], py[-1]

    def group_best(n_g, py_g, degr_g, t, grid):
        """Best (pi0, pi1) on the line n_g[(1-py) pi0 + py pi1] = t."""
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

    # local refinement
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
# L1: all 24 fixed-priority masked top-k rules, enumerated
# ============================================================
def priority_pi(nL, nH, pyL, pyH, k, order):
    """Per-type selection probabilities of the rule that fills k slots by a priority order.

    The realized type counts follow n_L1 ~ Bin(nL, pyL) and n_H1 ~ Bin(nH, pyH). Conditional
    on a DER being of type tau, the realizations of the others are enumerated exactly to
    give pi_tau = E[c_tau / n_tau].
    """
    pi = {}
    for (g, y) in TYPES:
        n_own = nL if g == "L" else nH
        py_own = pyL if g == "L" else pyH
        n_oth = nH if g == "L" else nL
        py_oth = pyH if g == "L" else pyL
        acc = 0.0
        # number with y = 1 among the other members of the own group, and among the other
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
# Numerical confirmation that the shared signal is inert
# ============================================================
def w_irrelevance_check():
    """Confirm numerically that the shared signal does not affect (W, p*).

    Analytically: w is i.i.d. and independent of (x, z, y), so marginalizing
    rec_i ~ Bern(pi(w)) over w gives the chain induced by the mean; and since C is
    identically k, nothing about C is learned from the recommendation, so p* does not depend
    on w either.

    The numerical check uses ROT, which is a fixed-size rule that *does* use w explicitly
    and is evaluated by the original evaluator with w handled explicitly. This module
    evaluates ROT from its marginals alone. Agreement at every k is direct evidence that w
    acts only through the marginals.
    """
    import four_arm as F
    worst = 0.0
    for N in (8, 16):
        degr = np.full(N, S.DEGR)
        py = np.full(N, S.PY)
        for k in range(1, N):
            Wd, pd = F.arm_D(N, k)                                   # w handled explicitly
            Wm, pm = H.eval_sizek(N, k, H.pi_rotation(N, k), degr, py)   # marginals only
            worst = max(worst, abs(Wd - Wm), abs(pd - pm))
    return worst


def main():
    envs = ES.validation_envs()
    frozen = json.load(open(paths.ARTIFACTS / "frozen_hand_design.json"))
    beta_star, rho_star = frozen["beta_star"], frozen["rho_star"]
    print("=" * 96)
    print("Exact ceiling of the public-information class, validation environments")
    print(f"  frozen hand design: beta*={beta_star}, rho*={rho_star}")
    print("=" * 96)

    wchk = w_irrelevance_check()
    print(f"\n[w-check] the shared signal acts only through the marginals: "
          f"explicit-w implementation (arm_D) against a marginals-only evaluation, "
          f"largest difference over all k at N in {{8, 16}} = {wchk:.2e} "
          f"[{'OK' if wchk < 1e-11 else 'FAIL'}]")
    print("  -> the class reduces exactly to (pi_L0, pi_L1, pi_H0, pi_H1)\n")

    hdr = (f"{'environment':<20}{'UNI':>8}{'hand':>8}{'L1(top-k)':>10}"
           f"{'U':>9}{'FB':>8} | {'U/hand':>9}{'L1/hand':>10}{'U/FB':>7}")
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

        # the frozen hand-designed representative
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
    print("Judgment (delta_W = 3%, delta_p = 2% relative and 0.005 absolute)")
    print("=" * 96)
    gains_u = [(r["W_u"] / r["W_hd"] - 1) * 100 for r in out]
    gains_l1 = [(r["W_l1"] / r["W_hd"] - 1) * 100 for r in out]
    gains_uni = [(r["W_u"] / r["W_uni"] - 1) * 100 for r in out]
    print(f"  U  vs hand design: mean {np.mean(gains_u):+.4f}%  max {np.max(gains_u):+.4f}%")
    print(f"  U  vs UNI        : mean {np.mean(gains_uni):+.4f}%  max {np.max(gains_uni):+.4f}%")
    print(f"  L1 vs hand design: mean {np.mean(gains_l1):+.4f}%  max {np.max(gains_l1):+.4f}%")
    print(f"  U recovers, of first-best: mean "
          f"{np.mean([r['W_u']/r['fb'] for r in out])*100:.2f}%")
    if max(gains_u) < 3.0:
        print(f"\n  largest {max(gains_u):+.4f}% < delta_W = 3%: no headroom, an honest "
              f"null settled by the exact evaluator")
    else:
        print(f"\n  largest {max(gains_u):+.4f}% >= delta_W = 3%: there is headroom for "
              f"a learned mediator")

    print("\n  The pi attaining U, and the best fixed priority order:")
    for r in out:
        e = r["env"]
        pu = r["pi_u"]
        print(f"    N={e['N']} k={e['k']} Δ={e['delta']:.2f}: "
              f"π_L0={pu[0]:.4f} π_L1={pu[1]:.4f} π_H0={pu[2]:.4f} π_H1={pu[3]:.4f}"
              f"   | best order {'>'.join(r['order_l1'])}")

    print("\n  The certificate p*:")
    for r in out:
        e = r["env"]
        dp_rel = (r["p_u"] - r["p_hd"]) / r["p_hd"] * 100
        print(f"    N={e['N']} k={e['k']} Δ={e['delta']:.2f}: "
              f"hand p*={r['p_hd']:.4f}  U p*={r['p_u']:.4f}  "
              f"(rel {dp_rel:+.3f}%, abs {r['p_u']-r['p_hd']:+.5f})")

    with open(paths.RESULTS / "03_class_ceiling.json", "w") as f:
        json.dump([{k: (v.tolist() if isinstance(v, np.ndarray) else v)
                    for k, v in r.items()} for r in out], f, indent=1, default=str)
    print("\n-> 03_class_ceiling.json")


if __name__ == "__main__":
    main()
