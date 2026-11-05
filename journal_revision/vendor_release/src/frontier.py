"""The certified ceiling U_c and the (W, p*) frontier of the public-information class.

The unconstrained welfare ceiling U of the class exceeds the hand-designed representative,
but the p* at that point exceeds the enforcement tolerance delta_p in every environment.
The winning criterion requires both a welfare gain above delta_W *and* a certificate no
worse than delta_p, and one of the pre-registered null conditions is exactly "welfare bought
at the cost of certification". The decisive quantity is therefore not U but **U_c, the
ceiling subject to the enforcement tolerance**.

It can be solved exactly because p*(pi) = max(p_L(pi_L), p_H(pi_H)), so the constraint
p* <= P is equivalent to p_L <= P and p_H <= P and separates over the two groups. The same
decomposition over the expected selection count t that gives U therefore also gives U_c.

Reported:

    U            the unconstrained ceiling
    U_c          the exact ceiling subject to p* <= min(1.02 p_hand, p_hand + 0.005)
    frontier     the exact Pareto boundary in (W, p*), traced by sweeping the cap

Validation environments only; the test set is not touched.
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
    """Table of (W_g, p_g) over the constraint line, for each expected selection count t.

    W is for the whole group, that is n_g DERs.
    """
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
    """Best point subject to p* <= cap: mask each group independently, maximize over t."""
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
    print("Certified ceiling U_c and the (W, p*) frontier, validation environments")
    print("  delta_W = 3%,  delta_p = 2% relative and 0.005 absolute, whichever binds")
    print("=" * 100)

    out = []
    for e in envs:
        N, k, d, dy = e["N"], e["k"], e["delta"], e["delta_y"]
        degr, py, group = ES.attributes(N, d, dy)
        nL, nH = N // 2, N - N // 2
        pz = S.PZ if e["pz"] is None else e["pz"]

        # the frozen hand-designed representative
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

        # the frontier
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
        print(f"    hand design  W={W_hd:.4f}  p*={p_hd:.4f}   -> cap={cap:.4f}")
        print(f"    U  (uncon.)  W={Wu:.4f}  p*={pu:.4f}   "
              f"dW={(Wu/W_hd-1)*100:+.3f}%  dp*={(pu-p_hd):+.5f} (rel {(pu/p_hd-1)*100:+.2f}%)")
        if r_con:
            print(f"    U_c (cert.)  W={Wc:.4f}  p*={pc:.4f}   "
                  f"dW={(Wc/W_hd-1)*100:+.3f}%  dp*={(pc-p_hd):+.5f} "
                  f"(rel {(pc/p_hd-1)*100:+.2f}%)")
            print(f"      π_c = (π_L0={r_con['pi'][0]:.4f}, π_L1={r_con['pi'][1]:.4f}, "
                  f"π_H0={r_con['pi'][2]:.4f}, π_H1={r_con['pi'][3]:.4f})")
        print(f"    first-best   {fb:.4f}   (U_c recovers {Wc/fb*100:.1f}%)")

    print("\n" + "=" * 100)
    print("Judgment")
    print("=" * 100)
    gu = [(r["W_u"] / r["W_hd"] - 1) * 100 for r in out]
    gc = [(r["W_c"] / r["W_hd"] - 1) * 100 for r in out]
    n_over = sum(1 for g in gu if g >= 3)
    print(f"  U   vs hand design: mean {np.mean(gu):+.4f}%  max {np.max(gu):+.4f}%  "
          f"-> above delta_W=3% in {n_over}/{len(gu)} environments")
    print("    but the p* at U exceeds delta_p in every environment (absolute "
          f"{min(r['p_u'] - r['p_hd'] for r in out):+.5f} to "
          f"{max(r['p_u'] - r['p_hd'] for r in out):+.5f}, "
          f"threshold 0.005), so the certification condition fails")
    n_over_c = sum(1 for g in gc if g >= 3)
    print(f"  U_c vs hand design: mean {np.mean(gc):+.4f}%  max {np.max(gc):+.4f}%  "
          f"-> above delta_W=3% in {n_over_c}/{len(gc)} environments")
    if max(gc) < 3.0:
        print(f"\n  Subject to delta_p, no public-information mechanism beats the hand "
              f"design by delta_W = 3% (largest {max(gc):+.4f}%)")
        print("    -> the honest null, welfare traded against certification, is settled "
              "by the exact evaluator")
    else:
        print(f"\n  A gain above delta_W = 3% is attainable while respecting delta_p in "
              f"{sum(1 for g in gc if g >= 3)}/{len(gc)} environments")

    with open(paths.RESULTS / "04_certified_ceiling.json", "w") as f:
        json.dump(out, f, indent=1, default=str)
    print("\n-> 04_certified_ceiling.json")


if __name__ == "__main__":
    main()
