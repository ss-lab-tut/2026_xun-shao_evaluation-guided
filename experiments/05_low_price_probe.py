"""Attributing the gap to first-best.

Inspecting the first-best policy directly shows three differences from the four-arm and
hand-designed class:

(a) it sells charged units by preference (k_c = min(m, C)), which needs the private state of
    charge and is therefore unavailable to a public rule;
(b) it sells one or two charged units even at the low price, which **is** available to a
    public rule and is excluded only because the frozen class never sells in the low regime;
(c) it varies the number sold with the state, which the Var(C) = 0 restriction excludes.

So the residual gap to first-best is not all information rent. This script quantifies (b) by
extending the class to sell k0 units in the low regime and k in the high regime, keeping
Var(C) = 0 within each regime, and sweeping k0 while measuring welfare and p* exactly.

Validation environments only; the test set is not touched.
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


def eval_two_level(N, k0, k1, pi_z0, pi_z1, degr, py, nL, nH, pz=None):
    """C is identically k0 in the low regime and k1 in the high one.

    Each pi_zX = (piL0, piL1, piH0, piH1) conditions on the DER's own y.
    """
    pz = S.PZ if pz is None else pz

    def cm_for(k):
        d = {}
        for r in (H.HOLD, H.SELL):
            a = np.zeros(N + 1)
            a[max(0, k - 1) if r == H.SELL else k] = 1.0
            d[r] = a
        return d

    c0, c1 = cm_for(k0), cm_for(k1)
    cm = {(0, H.HOLD): c0[H.HOLD], (0, H.SELL): c0[H.SELL],
          (1, H.HOLD): c1[H.HOLD], (1, H.SELL): c1[H.SELL]}
    W = 0.0
    worst = 0.0
    for gi, (n_g, dg, pg) in enumerate([(nL, degr[0], py[0]), (nH, degr[-1], py[-1])]):
        rec = np.array([[pi_z0[2 * gi], pi_z0[2 * gi + 1]],
                        [pi_z1[2 * gi], pi_z1[2 * gi + 1]]])
        ev, w = H._der_eval(N, dg, pg, rec, cm, pz)
        W += n_g * ev
        worst = max(worst, w)
    return W, worst


def main():
    frozen = json.load(open(paths.ARTIFACTS / "frozen_hand_design.json"))
    beta_star = frozen["beta_star"]
    print("=" * 92)
    print("Allowing sales at the low price: an extension available to a public rule")
    print("=" * 92)

    for e in ES.validation_envs():
        N, k, d, dy = e["N"], e["k"], e["delta"], e["delta_y"]
        degr, py, group = ES.attributes(N, d, dy)
        nL, nH = N // 2, N - N // 2
        pz = S.PZ if e["pz"] is None else e["pz"]

        pia = H.pi_attribute_weighted(N, k, degr, beta_star)
        pi1 = np.array([pia[0], pia[0], pia[-1], pia[-1]])   # hand design, y-independent
        fb = FB.solve_two_group(nL, nH, degr[0], degr[-1], py[0], py[-1])
        base_W, base_p = eval_two_level(N, 0, k, np.zeros(4), pi1, degr, py, nL, nH, pz)

        best = (base_W, 0, base_p)
        rows = []
        for k0 in range(0, N + 1):
            p0 = np.full(4, k0 / N)
            W, p = eval_two_level(N, k0, k, p0, pi1, degr, py, nL, nH, pz)
            rows.append((k0, W, p))
            if W > best[0]:
                best = (W, k0, p)

        print(f"\n  N={N} k={k} delta={d:.2f}   hand design, no low-price selling: W={base_W:.4f} "
              f"p*={base_p:.4f}   first-best={fb:.4f}")
        print(f"    {'k0':>3} {'W':>9} {'p*':>8} {'vs hand':>9} {'vs FB':>7}")
        for k0, W, p in rows:
            mark = " <- best" if k0 == best[1] else ""
            print(f"    {k0:>3} {W:>9.4f} {p:>8.4f} {(W/base_W-1)*100:>8.3f}% "
                  f"{W/fb*100:>6.1f}%{mark}")
        print(f"    -> best k0={best[1]}: W={best[0]:.4f} "
              f"(vs hand {(best[0]/base_W-1)*100:+.3f}%, p* {base_p:.4f} -> {best[2]:.4f}, "
              f"first-best recovery {base_W/fb*100:.1f}% -> {best[0]/fb*100:.1f}%)")


if __name__ == "__main__":
    main()
