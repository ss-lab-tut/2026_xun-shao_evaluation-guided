"""Phase 3.6, Sec. 6 (small counterexample search, not a study): do the closed-form results of
Phase 3.5 hold, at the relaxed-problem level, when (i) the discount factor gamma differs from the
frozen 0.95, (ii) the two groups have unequal sizes? The proofs (theory/proofs.md Secs. 11-14) do not
use gamma = 0.95 or n_L = n_H; this checks the implementation of those statements numerically.
gamma is changed by patching the module constants of jr_core, enf and locus for this process only;
unequal sizes by setting env.nL, env.nH (the frozen hand design is evaluated as given). No LP, no
mechanism construction. Writes results/p36_scope_check.json."""
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import common as C      # noqa: E402
import design as D      # noqa: E402
import design35 as D3   # noqa: E402
import enf as E         # noqa: E402
import locus as LC      # noqa: E402
import opt as O         # noqa: E402

J = C.J
SEED = 3606
N_ENV = 15


def set_gamma(g):
    J.G = g
    E.G = g
    LC.G = g


def one(e, sizes=None):
    env = C.make_env(*e)
    if sizes:
        env.nL, env.nH = sizes
    groups = E.env_groups(env)
    pi_h, eh, _ = O.hand_design(env, C.FROZEN)
    pbar = C.cap_of(eh["p"])
    pb = pbar - D.MARGIN
    LL, LH = LC.Locus(groups[0], pb), LC.Locus(groups[1], pb)
    out = dict(env=[env.N, env.k, env.delta, env.delta_y, np.asarray(env.pz).tolist()], nL=env.nL, nH=env.nH)
    # Prop 8: closed form vs the evaluator on locus points inside the feasible range, sigma common
    ss = np.linspace(0.05, 0.95, 37)
    err, herr = 0.0, 0.0
    for Lc in (LL, LH):
        a = 1 - ss - Lc.b(ss)
        lo, hi = E.a_range(Lc.p, ss)
        m = (a >= lo) & (a <= hi)
        if m.any():
            err = max(err, float(np.abs(Lc.w(ss[m]) - Lc.Gr.W(ss[m], a[m])).max()))
            herr = max(herr, float(np.abs(np.max(Lc.Gr.gains(ss[m], a[m]), axis=-1) - pb).max()))
    out.update(prop8_err=err, locus_h1_err=herr, sigma_diff=abs(LL.sigma - LH.sigma), kappa=[LL.kappa, LH.kappa])
    cond = [LC.conditions(Gr) for Gr in groups]
    out["conds"] = bool(all(c["C1p"] >= 0 and c["C2p"] >= 0 for c in cond) and
                        max(LL.h0_star, LL.l1_star) <= pb and max(LH.h0_star, LH.l1_star) <= pb)
    _, info = D3.split_rule(env, pbar, groups)
    r = O.solve_R_fine(env, pbar)
    if r is None:
        out["status"] = "infeasible"
        return out
    tb = info["t_balance"]
    tlo, thi = O.t_range(env)
    tauL, tauH = info["tau"]
    B = info["branch"] == "B_nonempty"
    if B:
        t_pred = float(np.clip(LC.t_ext_closed(env, LL, LH), max(tauH, tlo), min(tauL, thi)))
        S = LC.slope_conditions(env, LL, LH, tauL, tauH, True)
        Gam = LC.gamma_bound(env, LL, LH, tb)
    else:
        t_pred = info["t"]
        S = LC.slope_conditions(env, LL, LH, tauL, tauH, False, info["t_inf"])
        Gam = None
    Ftb = O.W_of_t(env, tb, pbar, groups)[0]
    Fp = O.W_of_t(env, t_pred, pbar, groups)[0]
    Wh = eh["W"]
    out.update(status="ok", B=B, S=bool(all(v >= 0 for v in S.values())),
               gap_pred_rel=float((r["W"] - Fp) / Wh) if np.isfinite(Fp) else None,
               gap_tb_rel=float((r["W"] - Ftb) / Wh) if np.isfinite(Ftb) else None,
               Gamma_rel=None if Gam is None else float(Gam / Wh),
               Gamma_holds=None if Gam is None or not np.isfinite(Ftb) else bool(r["W"] - Ftb <= Gam + 1e-12 * Wh),
               G_R_rel=float((r["W"] - Wh) / Wh))
    return out


def draws(rng, n):
    out = []
    for _ in range(n):
        N = int(rng.integers(6, 16)) * 2
        k = int(np.clip(round(rng.uniform(0.15, 0.85) * N), 1, N - 1))
        p01, p11 = rng.uniform(0.15, 0.4), rng.uniform(0.5, 0.85)
        out.append((N, k, float(rng.uniform(0.005, 0.095)), float(rng.uniform(0, 0.2)),
                    [[1 - p01, p01], [1 - p11, p11]]))
    return out


if __name__ == "__main__":
    t0 = time.process_time()
    rng = np.random.default_rng(SEED)
    envs = draws(rng, N_ENV)
    res = dict(gamma={}, sizes={})
    g0 = J.G
    for g in (0.80, 0.90, 0.99):
        set_gamma(g)
        res["gamma"][str(g)] = [one(e) for e in envs]
    set_gamma(g0)
    for frac in (0.4, 0.3):
        rows = []
        for e in envs:
            nL = max(2, int(round(frac * e[0])))
            nH = e[0] - nL
            if e[1] > nL + nH - 1:
                continue
            rows.append(one(e, (nL, nH)))
        res["sizes"][f"nL={frac}N"] = rows
    summ = {}
    for grp in ("gamma", "sizes"):
        for key, rows in res[grp].items():
            ok = [r for r in rows if r.get("status") == "ok"]
            pc = [r for r in ok if r["conds"] and r["S"] and r["gap_pred_rel"] is not None]
            summ[f"{grp}:{key}"] = dict(
                n=len(rows), ok=len(ok), B=sum(r["B"] for r in ok),
                max_prop8_err=max(r["prop8_err"] for r in rows), max_locus_h1_err=max(r["locus_h1_err"] for r in rows),
                max_sigma_diff=max(r["sigma_diff"] for r in rows),
                kappa_range=[min(min(r["kappa"]) for r in rows), max(max(r["kappa"]) for r in rows)],
                conditions_hold=len(pc), max_gap_pred=max((r["gap_pred_rel"] for r in pc), default=None),
                Gamma_holds=sum(bool(r.get("Gamma_holds")) for r in ok if r["B"]),
                max_Gamma=max((r["Gamma_rel"] for r in ok if r["B"] and r["Gamma_rel"] is not None), default=None),
                max_gap_tb_B=max((r["gap_tb_rel"] for r in ok if r["B"] and r["gap_tb_rel"] is not None), default=None),
                max_gap_tb_empty=max((r["gap_tb_rel"] for r in ok if not r["B"] and r["gap_tb_rel"] is not None), default=None))
    C.dump(dict(seed=SEED, results=res, summary=summ, cpu_seconds=time.process_time() - t0), "p36_scope_check.json")
    for k, v in summ.items():
        print(k, v)
