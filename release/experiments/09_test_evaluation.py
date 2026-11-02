"""Final evaluation on the unseen test environments. The seal is released once.

Steps, in the order fixed before unsealing:

* evaluate seven quantities exactly in each test environment;
* apply the decision mechanically with delta_W = 3% and delta_p = 2% relative and 0.005
  absolute;
* compare against the predictions frozen before unsealing, marking each as held or missed;
* apply the interpretation rules governing the strength-extrapolation environments;
* guard: stop immediately if any learned policy exceeds the ceiling U by more than 1e-6.

Only frozen artifacts are used. Nothing -- the hand design, the network weights, the
thresholds -- is changed after unsealing.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import json
import time

import numpy as np
import torch

import deepsets as D4B
import environments as ES
import evaluator as H
import first_best as FB
import paths
import seal
import synthesis as S
from design_class import best_priority, welfare_from_pi
from frontier import group_table, solve_with_cap

REASON = "step5 final evaluation, authorized by Xun"
N_T = N_S = 241
GUARD_TOL = 1e-6


def main():
    t_start = time.time()
    print("=" * 104)
    print("Final evaluation on the unseen test environments")
    print("=" * 104)
    print(f"seal before: {'engaged' if seal.is_sealed() else 'released'}")

    # ---------------- release the seal, once ----------------
    envs = ES.test_envs(unseal=True, reason=REASON)
    print(f"seal after:  {'engaged' if seal.is_sealed() else 'released'}")
    print(f"test environments: {len(envs)}")

    frozen = json.load(open(paths.ARTIFACTS / "frozen_hand_design.json"))
    beta_star, rho_star = frozen["beta_star"], frozen["rho_star"]
    print(f"frozen hand design: beta*={beta_star}, rho*={rho_star}")

    nets = {}
    for v in ("generic", "diagnosis"):
        net = D4B.DeepSets(v)
        net.load_state_dict(torch.load(paths.ARTIFACTS / f"model_{v}_seed10.pt"))
        net.eval()
        nets[v] = net
        print(f"loaded frozen weights: model_{v}_seed10.pt "
              f"({sum(p.numel() for p in net.parameters())} parameters)")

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
        # 3. the hand-designed representative
        pia = H.pi_attribute_weighted(N, k, degr, beta_star)
        Wa, pa = H.eval_sizek(N, k, pia, degr, py, pz)
        kL = int(np.clip(int(round(rho_star * k)), max(0, k - nH), min(k, nL)))
        pig = H.pi_group_concentration(N, group, kL, k - kL)
        Wg, pg = H.eval_sizek(N, k, pig, degr, py, pz)
        W_hd, p_hd = (Wa, pa) if Wa >= Wg else (Wg, pg)
        hd_which = "ATTR" if Wa >= Wg else "GRP"
        # 4-5. both learned variants, hard top-k with full enumeration
        env4b = D4B.make_env(N, k, d, dy, e["pz"])
        dl = {}
        for v in ("generic", "diagnosis"):
            pi = D4B.policy_pi(nets[v], env4b, hard=True)
            W, p = welfare_from_pi(N, k, nL, nH, degr, py, pi, pz)
            dl[v] = dict(W=W, p=p, pi=pi.tolist())
        # 6. the ceilings U and U_c
        lo_t, hi_t = max(0.0, k - nH), min(float(k), float(nL))
        ts = np.linspace(lo_t, hi_t, N_T)
        WL, PL, PIL = group_table(N, k, nL, degr[0], py[0], ts, n_s=N_S, pz=pz)
        WH, PH, PIH = group_table(N, k, nH, degr[-1], py[-1], k - ts, n_s=N_S, pz=pz)
        cap = min(p_hd * 1.02, p_hd + 0.005)
        r_u = solve_with_cap(WL, PL, PIL, WH, PH, PIH, np.inf)
        r_c = solve_with_cap(WL, PL, PIL, WH, PH, PIH, cap)
        W_u, p_u = welfare_from_pi(N, k, nL, nH, degr, py, r_u["pi"], pz)
        W_c, p_c = welfare_from_pi(N, k, nL, nH, degr, py, r_c["pi"], pz)
        # L1: all fixed-priority masked top-k rules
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
        print(f"  N={N} k={k} delta={d:.2f} done ({time.time()-t0:.0f}s)")

    # ---------------- guard ----------------
    print("\n" + "=" * 104)
    print("Guard: no learned policy may exceed the unconstrained ceiling U")
    print("=" * 104)
    bad = []
    for r in out:
        for v in ("generic", "diagnosis"):
            if r[v]["W"] > r["W_u"] + GUARD_TOL:
                bad.append((r, v))
    if bad:
        print("  *** guard triggered: a counterexample to the reduction; stopping ***")
        for r, v in bad:
            print(f"    N={r['N']} k={r['k']} Δ={r['delta']}: {v} W={r[v]['W']:.8f} "
                  f"> U={r['W_u']:.8f}")
        json.dump(out, open(paths.RESULTS / "09_test_evaluation.json", "w"), indent=1)
        return
    mx = max(max(r[v]["W"] - r["W_u"] for v in ("generic", "diagnosis")) for r in out)
    print(f"  W <= U held in all {2*len(out)} cases (largest excess {-mx:.2e} below U)")

    # ---------------- results ----------------
    print("\n" + "=" * 104)
    print("Test results (exact evaluation, hard top-k)")
    print("=" * 104)
    print(f"  {'environment':<20}{'UNI':>8}{'FIX':>8}{'IND':>8}{'ROT':>8}{'hand':>8}"
          f"{'generic':>9}{'diagnosis':>10}{'U_c':>8}{'U':>8}{'FB':>8}")
    for r in out:
        tag = f"N={r['N']} k={r['k']} Δ={r['delta']:.2f}"
        print(f"  {tag:<20}{r['W_uni']:>8.4f}{r['W_fix']:>8.4f}{r['W_ind']:>8.4f}"
              f"{r['W_rot']:>8.4f}{r['W_hd']:>8.4f}{r['generic']['W']:>9.4f}"
              f"{r['diagnosis']['W']:>10.4f}{r['W_c']:>8.4f}{r['W_u']:>8.4f}{r['fb']:>8.4f}")

    print("\n  The certificate p*; W and p* are always reported as a pair")
    print(f"  {'environment':<20}{'hand p*':>9}{'cap':>8}{'generic':>9}{'':>5}"
          f"{'diagnosis':>10}{'':>5}{'U_c':>8}{'U':>8}")
    for r in out:
        tag = f"N={r['N']} k={r['k']} Δ={r['delta']:.2f}"
        og = "yes" if r["generic"]["p"] <= r["cap"] + 1e-12 else "over"
        od = "yes" if r["diagnosis"]["p"] <= r["cap"] + 1e-12 else "over"
        print(f"  {tag:<20}{r['p_hd']:>9.4f}{r['cap']:>8.4f}"
              f"{r['generic']['p']:>9.4f}{og:>5}{r['diagnosis']['p']:>10.4f}{od:>5}"
              f"{r['p_c']:>8.4f}{r['p_u']:>8.4f}")

    # ---------------- the decision ----------------
    print("\n" + "=" * 104)
    print("Decision (delta_W = 3%; delta_p = 2% relative and 0.005 absolute)")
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
    print(f"  1  diagnosis beats hand by delta_W: {c1a}/{len(out)} environments "
          f"(mean {np.mean(dhd):+.4f}%, max {np.max(dhd):+.4f}%)")
    print(f"     diagnosis beats generic by delta_W: {c1b}/{len(out)} environments "
          f"(mean {np.mean(dgen):+.4f}%)")
    print(f"  2  diagnosis within delta_p: "
          f"{len(out)-nviol_d}/{len(out)} environments ({nviol_d} over)")
    print(f"  3  stability across settings: "
          f"range against hand {min(dhd):+.3f}%..{max(dhd):+.3f}%")
    print(f"  4  running time: "
          f"{min(r['sec'] for r in out):.0f}-{max(r['sec'] for r in out):.0f} s "
          f"per environment")
    win = (c1a == len(out) and c1b == len(out) and nviol_d == 0)
    print(f"\n  All four conditions met: {'yes' if win else '**no**'}")
    print(f"  generic vs hand: mean {np.mean(ghd):+.4f}% "
          f"(range {min(ghd):+.3f}..{max(ghd):+.3f}), over delta_p in {nviol_g}/{len(out)}")
    print(f"  U_c vs hand: mean {np.mean(chd):+.4f}% max {np.max(chd):+.4f}% "
          f"-> over delta_W in {sum(1 for x in chd if x >= 3)}/{len(out)} environments")
    print(f"  U   vs hand: mean {np.mean(uhd):+.4f}% max {np.max(uhd):+.4f}%")

    if not win:
        print("\n  -> honest null. The applicable null conditions:")
        if not (c1a == len(out) and c1b == len(out)):
            print(f"     - the welfare gap is below delta_W somewhere "
                  f"({c1a}/{len(out)} against hand, {c1b}/{len(out)} against generic)")
        if nviol_d > 0:
            print(f"     - welfare bought at the cost of certification "
                  f"({nviol_d}/{len(out)} environments, absolute "
                  f"{min(r['diagnosis']['p']-r['p_hd'] for r in out):+.5f} to "
                  f"{max(r['diagnosis']['p']-r['p_hd'] for r in out):+.5f}, "
                  f"threshold 0.005)")

    # ---------------- against the frozen predictions ----------------
    print("\n" + "=" * 104)
    print("Predictions frozen before unsealing, against what was observed")
    print("=" * 104)
    preds = [
        ("diagnosis reaches over 99% of U", min(reach) > 99.0,
         f"observed {min(reach):.2f}-{max(reach):.2f}%"),
        ("diagnosis beats hand by +1.0 to +3.5%",
         1.0 <= min(dhd) and max(dhd) <= 3.5,
         f"observed {min(dhd):+.3f} to {max(dhd):+.3f}%"),
        ("diagnosis exceeds delta_p everywhere", nviol_d == len(out),
         f"observed {nviol_d}/{len(out)} environments"),
        ("U_c does not beat hand by delta_W", max(chd) < 3.0,
         f"observed max {max(chd):+.4f}%"),
        ("generic is unstable, -4.1 to +0.6% against hand",
         -4.1 - 1.0 <= min(ghd) and max(ghd) <= 0.6 + 1.0,
         f"observed {min(ghd):+.3f} to {max(ghd):+.3f}%"),
        ("the conclusion is an honest null", not win,
         "conditions not all met" if not win else "all conditions met"),
    ]
    nhit = 0
    for txt, hit, detail in preds:
        nhit += bool(hit)
        print(f"  [{'held' if hit else 'missed'}] {txt}  -- {detail}")
    print(f"\n  {nhit}/{len(preds)} predictions held")

    # ---------------- interpretation rules ----------------
    print("\n" + "=" * 104)
    print("Interpretation rules: invariance to heterogeneity strength")
    print("=" * 104)
    for (N, k) in sorted({(r["N"], r["k"]) for r in out}):
        rs = [r for r in out if r["N"] == N and r["k"] == k]
        if len(rs) < 2:
            continue
        pis = {r["delta"]: tuple(np.round(r["diagnosis"]["pi"], 6)) for r in rs}
        same = len(set(pis.values())) == 1
        print(f"  N={N} k={k}: the diagnosis policy at delta={sorted(pis)} is "
              f"{'identical, confirming invariance' if same else 'different'}")
        for r in rs:
            print(f"    Δ={r['delta']:.2f}: diagnosis W={r['diagnosis']['W']:.4f} / "
                  f"U={r['W_u']:.4f} / U_c={r['W_c']:.4f} / hand={r['W_hd']:.4f}")
    print("  R1: these strength-extrapolation results are not cited as evidence of "
          "robustness to")
    print("      heterogeneity strength, only as the level reachable from the "
          "y-conditioning")
    print("      structure with no strength information at all.")
    print("  R3: the decision used delta_W and delta_p only; the above did not enter it.")

    json.dump(out, open(paths.RESULTS / "09_test_evaluation.json", "w"), indent=1, default=float)
    print(f"\n-> 09_test_evaluation.json  (total {time.time()-t_start:.0f}s)")
    print(f"seal at exit: {'engaged' if seal.is_sealed() else 'released'}")


if __name__ == "__main__":
    main()
