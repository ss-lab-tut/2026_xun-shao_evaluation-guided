"""Phase 3.5, Sec. 1 (search for counterexamples; development, not confirmation): random environments
with d_L > 0, at pbar_tol. For each, the conditions (C1'), (C2'), (L), (S) and the prediction of
Theorem 2 / Proposition 11 for the relaxed optimal split are compared with the 1-D search
solve_R_fine. Also the gap of the balanced split. Writes results/p35_random_scan.json."""
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import common as C      # noqa: E402
import design as D      # noqa: E402
import enf as E         # noqa: E402
import locus as LC      # noqa: E402
import opt as O         # noqa: E402

SEED, N_ENV = 20261106, 1500


def one(e):
    env = C.make_env(*e)
    groups = E.env_groups(env)
    pi_h, eh, _ = O.hand_design(env, C.FROZEN)
    pbar = C.cap_of(eh["p"])
    pb = pbar - D.MARGIN
    LL, LH = LC.Locus(groups[0], pb), LC.Locus(groups[1], pb)
    tlo, thi = O.t_range(env)
    cond = [LC.conditions(Gr) for Gr in groups]
    rec = dict(env=[env.N, env.k, env.delta, env.delta_y, np.asarray(env.pz).tolist()], kN=env.k / env.N,
               C1p=bool(all(c["C1p"] >= 0 for c in cond)), C2p=bool(all(c["C2p"] >= 0 for c in cond)),
               L=bool(max(LL.h0_star, LL.l1_star) <= pb and max(LH.h0_star, LH.l1_star) <= pb))
    tauL, tauH = LC.crossings(env, groups, pbar)
    m2 = D.method2(env, pbar, pi_h, groups)[1]
    tb = m2["t_balance"]
    q = float(groups[0].p_limit(tb / env.nL, E.a_range(groups[0].p, tb / env.nL)[1]))
    B = q > pbar
    r = O.solve_R_fine(env, pbar)
    if r is None:
        rec["status"] = "infeasible"
        return rec
    UR = r["W"]
    if B:
        t_star = float(np.clip(LC.t_ext_closed(env, LL, LH), max(tauH, tlo), min(tauL, thi)))
        S = LC.slope_conditions(env, LL, LH, tauL, tauH, True)
    else:
        t_inf = LC.free_opt(env, LL, LH)
        t_star = float(np.clip(t_inf, min(tauL, tauH), max(tauL, tauH)))
        S = LC.slope_conditions(env, LL, LH, tauL, tauH, False, t_inf)
    Fs = O.W_of_t(env, t_star, pbar, groups)[0]
    Ftb = O.W_of_t(env, tb, pbar, groups)[0]
    rec.update(status="ok", B=bool(B), S=bool(all(v >= 0 for v in S.values())), S_min=min(S.values()) if S else None,
               gap_tstar_rel=float((UR - Fs) / eh["W"]) if np.isfinite(Fs) else None,
               gap_tb_rel=float((UR - Ftb) / eh["W"]) if np.isfinite(Ftb) else None,
               G_R_rel=float((UR - eh["W"]) / eh["W"]), t_star=t_star, t_R=r["t"], t_b=tb)
    return rec


if __name__ == "__main__":
    rng = np.random.default_rng(SEED)
    t0 = time.process_time()
    rows = []
    while len(rows) < N_ENV:
        N = int(rng.integers(5, 16)) * 2
        k = int(np.clip(round(rng.uniform(0.15, 0.9) * N), 1, N - 1))
        delta = float(rng.uniform(0.0, 0.099))
        dy = float(rng.uniform(0.0, 0.2))
        p01, p11 = float(rng.uniform(0.1, 0.5)), float(rng.uniform(0.4, 0.9))
        pz = [[1 - p01, p01], [1 - p11, p11]]
        try:
            rows.append(one((N, k, delta, dy, pz)))
        except Exception as ex:          # recorded, not dropped
            rows.append(dict(env=[N, k, delta, dy, pz], status="error", error=repr(ex)))
    ok = [r for r in rows if r["status"] == "ok"]
    summary = dict(n=len(rows), ok=len(ok), errors=sum(r["status"] == "error" for r in rows),
                   infeasible=sum(r["status"] == "infeasible" for r in rows),
                   C1p=sum(r["C1p"] for r in ok), C2p=sum(r["C2p"] for r in ok), L=sum(r["L"] for r in ok),
                   S=sum(r["S"] for r in ok), B=sum(r["B"] for r in ok))
    allc = [r for r in ok if r["C1p"] and r["C2p"] and r["L"] and r["S"]]
    g = [r["gap_tstar_rel"] for r in allc if r["gap_tstar_rel"] is not None]
    summary.update(all_conditions=len(allc), max_gap_tstar_under_conditions=max(g) if g else None,
                   n_tstar_infeasible=sum(r["gap_tstar_rel"] is None for r in allc))
    bad = [r for r in ok if not (r["C1p"] and r["C2p"] and r["L"] and r["S"])]
    summary["violations"] = [dict(env=r["env"], C1p=r["C1p"], C2p=r["C2p"], L=r["L"], S=r["S"], S_min=r["S_min"],
                                  gap_tstar_rel=r["gap_tstar_rel"], B=r["B"]) for r in bad]
    gb = [r["gap_tb_rel"] for r in ok if r["B"] and r["gap_tb_rel"] is not None]
    ge = [(r["gap_tb_rel"], r["G_R_rel"]) for r in ok if not r["B"] and r["gap_tb_rel"] is not None]
    summary.update(max_gap_tb_B=max(gb) if gb else None, n_B=len(gb),
                   gap_tb_empty_max=max(x[0] for x in ge) if ge else None, n_empty=len(ge))
    C.dump(dict(seed=SEED, rows=rows, summary=summary, cpu_seconds=time.process_time() - t0), "p35_random_scan.json")
    print({k: v for k, v in summary.items() if k != "violations"})
    for v in summary["violations"][:20]:
        print(v)
