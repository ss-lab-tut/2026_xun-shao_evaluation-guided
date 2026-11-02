"""Invariants under heterogeneity, and the hand-designed representative.

Two things happen here.

First, the invariants are checked once the environment is made heterogeneous: the matched
marginal, Var(C) = 0, and budget balance must all survive.

Second, attribute weighting (beta) and group concentration ((k_L, k_H)) are optimized on the
**validation environments only**, and the better of the two is frozen as the hand-designed
representative.

Constraints observed here: the test environments are never consulted; beta and (k_L, k_H)
are chosen on validation welfare alone; both families are evaluated so that the
representative is not quietly the weaker one; and what is frozen has to be applicable to
unseen (N, k). The per-environment enumeration is therefore accompanied by a transferable
form -- a single beta* and a single allocation ratio rho* chosen on the validation mean --
and it is the transferable form that is later applied. The difference between the two is
reported.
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
    """Map the allocation ratio to a feasible integer k_L, in a form that transfers to
    unseen (N, k)."""
    lo, hi = max(0, k - nH), min(k, nL)
    return int(np.clip(int(round(rho * k)), lo, hi))


def eval_env(env, verbose=False):
    """Evaluate every scheme in one environment."""
    N, k = env["N"], env["k"]
    degr, py, group = ES.attributes(N, env["delta"], env["delta_y"])
    pz = S.PZ if env["pz"] is None else env["pz"]
    nL = int((group == 0).sum())
    nH = N - nL
    out = {}

    # ---- reference arms ----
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

    # ---- attribute weighting, over the beta grid ----
    aw = {}
    for b in BETA_GRID:
        pi_b = H.pi_attribute_weighted(N, k, degr, b)
        W, p = H.eval_sizek(N, k, pi_b, degr, py, pz)
        aw[b] = dict(W=W, p=p, inv=H.check_invariants(N, k, pi_b, "sizek"))
    out["ATTR"] = aw

    # ---- group concentration, enumerating (k_L, k_H) ----
    gc = {}
    for kL in range(max(0, k - nH), min(k, nL) + 1):
        kH = k - kL
        pi_g = H.pi_group_concentration(N, group, kL, kH)
        W, p = H.eval_sizek(N, k, pi_g, degr, py, pz)
        gc[kL] = dict(kH=kH, W=W, p=p, inv=H.check_invariants(N, k, pi_g, "sizek"))
    out["GRP"] = gc

    # ---- first-best: group-reduced DP, cross-group selling order enumerated ----
    out["FB"] = FB.solve_two_group(nL, nH, degr[0], degr[-1], py[0], py[-1])
    return out


def main():
    ES.describe()
    envs = ES.validation_envs()
    print(f"\nEvaluating {len(envs)} validation environments; the test set stays sealed\n")

    res = []
    for e in envs:
        r = eval_env(e)
        res.append((e, r))
        print(f"  N={e['N']:2d} k={e['k']:2d} Δ={e['delta']:.2f} δy={e['delta_y']:.3f} "
              f"| UNI W={r['UNI']['W']:.4f} | FB={r['FB']:.4f}")

    # ---------------- invariants ----------------
    print("\n" + "=" * 78)
    print("Invariants under heterogeneity")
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
          f"[{'OK' if ec_err < 1e-10 else 'FAIL'}]   (all schemes, all environments)")
    print(f"  Var(C)=0 (fixed size) : max Var(C) = {varc_sizek:.2e}  "
          f"[{'OK' if varc_sizek == 0.0 else 'FAIL'}]   "
          f"(UNI/ROT/FIX/attribute weighting/group concentration)")
    print(f"  budget balance    : max |charge - congestion| = {bb_err:.2e}  "
          f"[{'OK' if bb_err < 1e-12 else 'FAIL'}]")
    print(f"  for reference, only IND has Var(C)>0, by design: "
          f"{min(varc_ind):.3f}..{max(varc_ind):.3f}")

    # ---------------- the hand-designed representative ----------------
    print("\n" + "=" * 78)
    print("Freezing the hand-designed representative on validation")
    print("=" * 78)

    def mean_perDER(vals):
        return float(np.mean(vals))

    # choose a single beta* on the validation mean of per-DER welfare
    beta_score = {b: mean_perDER([r["ATTR"][b]["W"] / e["N"] for e, r in res])
                  for b in BETA_GRID}
    beta_star = max(beta_score, key=beta_score.get)

    # choose a single rho* on the validation mean
    rho_score = {}
    for rho in RHO_GRID:
        vals = []
        for e, r in res:
            nL = e["N"] // 2
            kL = kL_from_rho(rho, e["k"], nL, e["N"] - nL)
            vals.append(r["GRP"][kL]["W"] / e["N"])
        rho_score[rho] = mean_perDER(vals)
    rho_star = max(rho_score, key=rho_score.get)

    print("\n  Frozen parameters, decided on validation alone")
    print(f"    attribute weighting  beta* = {beta_star}   "
          f"(validation mean W/N = {beta_score[beta_star]:.6f})")
    print(f"    group concentration  rho* = {rho_star}   "
          f"(validation mean W/N = {rho_score[rho_star]:.6f})")
    print("    rho* means: k_L = clip(round(rho* k), max(0, k-n_H), min(k, n_L))")

    print(f"\n  {'environment':<22} {'UNI':>8} {'ATTR':>9} {'GRP':>9} "
          f"{'repr':>8} {'p* repr':>8} {'FB':>8} {'/FB':>7} {'winner':>6}")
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

    # loss from freezing, against the per-environment enumeration oracle
    loss_a, loss_g = [], []
    for e, r in res:
        best_a = max(d["W"] for d in r["ATTR"].values())
        best_g = max(d["W"] for d in r["GRP"].values())
        kL = kL_from_rho(rho_star, e["k"], e["N"] // 2, e["N"] - e["N"] // 2)
        loss_a.append((best_a - r["ATTR"][beta_star]["W"]) / best_a)
        loss_g.append((best_g - r["GRP"][kL]["W"]) / best_g)
    print("\n  Loss from freezing, relative to the per-environment oracle")
    print(f"    attribute weighting: mean {np.mean(loss_a)*100:.4f}%  "
          f"max {np.max(loss_a)*100:.4f}%")
    print(f"    group concentration: mean {np.mean(loss_g)*100:.4f}%  "
          f"max {np.max(loss_g)*100:.4f}%")

    n_attr = sum(1 for r in rep_rows if r["win"] == "ATTR")
    print("\n  Representative = the better of the two families in each environment")
    n_grp = len(rep_rows) - n_attr
    print(f"    ATTR wins {n_attr}/{len(rep_rows)}, "
          f"GRP wins {n_grp}/{len(rep_rows)}")
    print(f"    validation mean W/N = "
          f"{np.mean([r['W']/r['env']['N'] for r in rep_rows]):.6f}")
    print(f"    validation mean p*  = {np.mean([r['p'] for r in rep_rows]):.6f}")
    print("    mean improvement over UNI = "
          f"{np.mean([(r['W']-r['uni'])/r['uni'] for r in rep_rows])*100:.3f}%")
    print("    mean first-best recovery  = "
          f"{np.mean([r['W']/r['fb'] for r in rep_rows])*100:.2f}%")

    frozen = dict(beta_star=beta_star, rho_star=rho_star,
                  rule="rep = argmax_W(ATTR(beta*), GRP(rho*)) per environment",
                  beta_grid=BETA_GRID, rho_grid=RHO_GRID,
                  validation_envs=[{k: (v.tolist() if isinstance(v, np.ndarray) else v)
                                    for k, v in e.items()} for e, _ in res])
    with open(paths.ARTIFACTS / "frozen_hand_design.json", "w") as f:
        json.dump(frozen, f, indent=1)
    print("\n  -> frozen to frozen_hand_design.json")


if __name__ == "__main__":
    main()
