"""Phase 3.8 (2026-11-07): re-tally of saved results and closed forms for the final reassessment
(reports/paper1_novelty_reassessment.md). No new environment and no new experiment: for the 96 pool
environments it recomputes, from the closed forms, the relaxed fixed-split welfare F(t) on the
feasible grid and compares the flatness on B with the variation over all feasible splits, and reads
the stored Method 1/2/3, solve_F and timing records. Writes results/p38_reassessment_tally.json."""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import common as C   # noqa: E402
import design as D   # noqa: E402
import enf as E      # noqa: E402
import locus as LC   # noqa: E402
import opt as O      # noqa: E402

th = {tuple(map(str, r["env"])): r for r in json.load(open(C.RES / "p35_locus_theory.json"))["rows"]}
nu = json.load(open(C.RES / "p35_numerics.json"))["rows"]
rows = []
for r in nu:
    if r["set"] == "timing":
        continue
    env = C.make_env(*r["env"])
    groups = E.env_groups(env)
    pbar = r["pbar"]
    Wh = r["W_hand"]
    R = O.solve_R(env, pbar - D.MARGIN, nt=4001)
    t, W = R["curve"]["t"], R["curve"]["W"]
    ok = np.isfinite(W)
    Rf = O.solve_R(env, np.inf, nt=4001)                     # no enforcement constraint
    tauL, tauH = LC.crossings(env, groups, pbar)
    inB = ok & (t > tauH) & (t < tauL)
    M = r["methods"]
    t_hand = D.hand_split(env, np.asarray(O.hand_design(env, C.FROZEN)[0], float))
    rec = dict(set=r["set"], env=r["env"], d_L=r["d_L"], W_hand=Wh,
               B_nonempty=bool(inB.any()),
               F_range_feasible_rel=float((W[ok].max() - W[ok].min()) / Wh),
               F_range_B_rel=float((W[inB].max() - W[inB].min()) / Wh) if inB.any() else None,
               F_loss_at_hand_split_rel=float((W[ok].max() - np.interp(t_hand, t[ok], W[ok])) / Wh),
               U_R_rel_gain=float(W[ok].max() / Wh - 1),
               U_R_inf_rel_gain=float(np.nanmax(Rf["curve"]["W"]) / Wh - 1),
               enforcement_cost_rel=float((np.nanmax(Rf["curve"]["W"]) - W[ok].max()) / Wh),
               Gamma_rel=(th[tuple(map(str, r["env"]))].get("cert") or {}).get("Gamma_rel")
               if isinstance(th[tuple(map(str, r["env"]))].get("cert"), dict) else None,
               M1=M["M1"].get("W"), M2=M["M2"].get("W"), M3=M["M3"].get("W"), F=M["F"].get("W"),
               M3_stage=M["M3"].get("stage"), M3_branch=M["M3"].get("info", {}).get("branch"))
    rows.append(rec)
    print(rec["set"], r["env"][:2], "B" if rec["B_nonempty"] else "-", "%.1e %.1e" % (rec["F_range_feasible_rel"], rec["F_range_B_rel"] or 0), flush=True)
C.dump(dict(rows=rows), "p38_reassessment_tally.json")


# ---------------------------------------------------------------- value of enforcement (Candidate A check)
def value_of_enforcement(h=1e-4, every=7):
    """Finite-difference dU_R/dpbar vs the envelope value dW_ext/dpbar at t* and its expansion
    zeta1*k + 2 zeta1 sum_g n_g Psi1*_g |chi_g| / ((c_b - d_g) eps_g). Small check, not a result
    for the manuscript."""
    out = []
    for r in [x for x in rows if x["B_nonempty"] and x["d_L"] > 0][::every]:
        env = C.make_env(*r["env"])
        G = E.env_groups(env)
        pi_h, eh, _ = O.hand_design(env, C.FROZEN)
        pb = C.cap_of(eh["p"]) - D.MARGIN
        R0, R1 = O.solve_R_fine(env, pb), O.solve_R_fine(env, pb + h)
        t = R0["t"]
        wext = lambda p: sum(n * LC.Locus(g, p).w(s) for n, g, s in ((env.nL, G[0], t / env.nL), (env.nH, G[1], (env.k - t) / env.nH)))
        L = [LC.Locus(g, pb) for g in G]
        lead = L[0].z1 * env.k
        corr = sum(n * 2 * Lc.z1 * Lc.Psi1 * abs(Lc.kappa) / (Lc.cb_d * Lc.eps) for n, Lc in zip((env.nL, env.nH), L))
        out.append(dict(env=r["env"], dU_fd=(R1["W"] - R0["W"]) / h, dWext_dp=float((wext(pb + h) - wext(pb)) / h),
                        lead_zeta1_k=float(lead), lead_plus_first_order=float(lead + corr), W_hand=r["W_hand"]))
    return out


if __name__ == "__main__":
    C.dump(dict(rows=rows, value_of_enforcement=value_of_enforcement()), "p38_reassessment_tally.json")
