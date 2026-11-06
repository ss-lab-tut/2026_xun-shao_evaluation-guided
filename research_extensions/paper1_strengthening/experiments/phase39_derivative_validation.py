"""Phase 3.9 (2026-11-07): numerical validation of the marginal value of the enforcement level
(theory/phase39_marginal_enforcement_value.md, theory/phase39_proofs.md). Writes
results/phase39_derivative_validation.json. No saved result is overwritten; no manuscript file is read.

U_R(pbar) is the relaxed optimum with constraint p^lim <= pbar (exact level; solve_R_fine's internal
1e-9 shift is undone in enforcement_value.U_num). The formula of Theorem A is compared with

  A. pool (96 environments of p35_numerics at the Method 3 level pbar - 1e-6):
     central / left / right finite differences of U_num with h in {1e-3, 1e-4, 1e-5, 1e-6};
     the finite difference of the closed-form U (Theorem 2 / Proposition 11);
     KKT multipliers from finite differences of Group.W and Group.gains in a (no locus constant);
     the envelope value at the numerical optimum (binding groups read from the optimizer);
     the decomposition lead + first order + remainder and the explicit remainder bound;
     for B nonempty, the derivative of the balanced-split value F(t_b(pbar); pbar) (Method 3's relaxed value).
  B. 50-digit check (hp_eval, an independent evaluator): partial derivative in pbar of the relaxed
     welfare at the fixed optimal split, with a_g solved in mpmath from p^lim = pbar.
  C. pbar scans for 7 pool environments: regime, thresholds q and p_slack predicted a priori vs the
     switches observed, one-sided differences at the switches, value agreement, second differences.
  D. finite changes 0.01-0.04 (p3_compare_sens, 17 environments with d_L > 0): relaxed change vs the
     integral of the formula, the linear predictions, and the stored constructed (M2) and solve_F values.
  E. small random search (not a confirmation set): formula vs differences along pbar where the
     conditions hold, and a record of every condition failure."""
import json
import pathlib
import sys
import time

import mpmath as mp
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import common as C              # noqa: E402
import enf as E                 # noqa: E402
import enforcement_value as V   # noqa: E402
import hp_eval as HP            # noqa: E402
import locus as LC              # noqa: E402
import opt as O                 # noqa: E402

M3_MARGIN = 1e-6
HS = (1e-3, 1e-4, 1e-5, 1e-6)
T0 = time.process_time()
LOG = []


def log(*a):
    s = " ".join(str(x) for x in a)
    LOG.append(s)
    print(s, flush=True)


def fd(f, x, h):
    up, c, dn = f(x + h), f(x), f(x - h)
    if None in (up, c, dn):
        return None
    return dict(central=(up - dn) / (2 * h), right=(up - c) / h, left=(c - dn) / h)


def rel(a, b):
    return abs(a - b) / max(abs(b), 1e-12)


def kkt(env, groups, sol, pbar, h=1e-7):
    """Per group: multiplier mu_g = (dw/da) / (dh1/da) at the numerical optimum, from Group.W and
    Group.gains only; None if a_g is at a_max (constraint slack or degenerate corner)."""
    out = []
    j = E.INFOSETS.index((1, 1, 0, 0))
    for Gr, s, a in ((groups[0], sol["sL"], sol["aL"]), (groups[1], sol["sH"], sol["aH"])):
        amax = E.a_range(Gr.p, s)[1]
        if a > amax - 1e-8:
            out.append(None)
            continue
        dw = (float(Gr.W(s, a + h)) - float(Gr.W(s, a - h))) / (2 * h)
        dh = (float(Gr.gains(s, a + h)[j]) - float(Gr.gains(s, a - h)[j])) / (2 * h)
        out.append(Gr.n * dw / dh)
    return out


def envelope_at_numeric(env, groups, sol, pbar):
    """Sum over groups whose a_g < a_max at the numerical optimum of n_g lam_g (envelope value)."""
    tot, bind = 0.0, []
    for g, (Gr, s, a) in enumerate(((groups[0], sol["sL"], sol["aL"]), (groups[1], sol["sH"], sol["aH"]))):
        if a < E.a_range(Gr.p, s)[1] - 1e-8:
            tot += Gr.n * V.lam(LC.Locus(Gr, pbar), s)
            bind.append("LH"[g])
    return tot, bind


# ---------------------------------------------------------------- A. pool
def part_a():
    nu = [r for r in json.load(open(C.RES / "p35_numerics.json"))["rows"] if r["set"] != "timing"]
    rows = []
    for r in nu:
        env = C.make_env(*r["env"])
        groups = E.env_groups(env)
        pb = r["pbar"] - M3_MARGIN
        R = V.regime(env, pb, groups)
        U = lambda p: V.U_num(env, p, groups)
        sol = O.solve_R_fine(env, pb + O.MARGIN)
        rec = dict(set=r["set"], env=r["env"], d_L=r["d_L"], W_hand=r["W_hand"], pbar=pb,
                   regime={k: v for k, v in R.items() if k not in ("S",)}, U_num=sol["W"],
                   U_closed=V.U_closed(env, pb, groups))
        rec["fd"] = {str(h): fd(U, pb, h) for h in HS}
        rec["fd_closed"] = fd(lambda p: V.U_closed(env, p, groups), pb, 1e-6)["central"]
        mu = kkt(env, groups, sol, pb)
        rec["kkt"] = mu
        rec["kkt_sum"] = float(sum(m for m in mu if m is not None))
        rec["envelope_numeric"], rec["binding_numeric"] = envelope_at_numeric(env, groups, sol, pb)
        if R["B"]:
            tb, q = V.balance(env, groups)
            rec["t_b"], rec["q"] = tb, q
            Fb = lambda p: O.W_of_t(env, tb, p + O.MARGIN, groups)[0]     # t_b does not depend on pbar
            rec["dF_tb_fd"] = fd(Fb, pb, 1e-6)["central"]
            LL, LH = LC.Locus(groups[0], pb), LC.Locus(groups[1], pb)
            rec["dF_tb_formula"] = float(env.nL * V.lam(LL, tb / env.nL) + env.nH * V.lam(LH, (env.k - tb) / env.nH))
        else:
            rec["t_b"], rec["q"] = V.balance(env, groups)
        f5 = rec["fd"]["1e-05"]["central"]
        rec["err_formula_vs_fd5"] = rel(R["dU"], f5) if abs(f5) > 1e-9 else abs(R["dU"] - f5)
        rows.append(rec)
        log("A", r["set"], r["env"][:2], R["kind"], "dU=%.6f fd5=%.6f kkt=%.6f envnum=%.6f" %
            (R["dU"], f5, rec["kkt_sum"], rec["envelope_numeric"]))
    return rows


# ---------------------------------------------------------------- B. 50 digits
def hp_partial(env, t, pbar, h=mp.mpf("1e-15")):
    """d/dpbar of sum_g n_g w_g at fixed split t, with a_g solving p^lim_g = pbar in 50 digits."""
    mp.mp.dps = HP.DPS
    groups = E.env_groups(env)
    total = mp.mpf(0)
    vals = {}
    for g, s in ((0, t / env.nL), (1, (env.k - t) / env.nH)):
        Gr = groups[g]
        p = mp.mpf(env.py[g])
        s_ = mp.mpf(s)
        a0 = float(Gr.a_hi_closed(s, pbar))

        def w_at(pb):
            def f(a):
                pi1 = 1 - a / p
                pi0 = (s_ - p * pi1) / (1 - p)
                return HP.group_eval(env, g, pi0, pi1)["p_limit"] - pb
            a = mp.findroot(f, (mp.mpf(a0) - mp.mpf("1e-6"), mp.mpf(a0) + mp.mpf("1e-6")), solver="secant", tol=mp.mpf("1e-45"))
            pi1 = 1 - a / p
            pi0 = (s_ - p * pi1) / (1 - p)
            return HP.group_eval(env, g, pi0, pi1)["w"]
        pb = mp.mpf(pbar)
        d = (w_at(pb + h) - w_at(pb - h)) / (2 * h)
        vals["LH"[g]] = d
        total += Gr.n * d
    return total, vals


def part_b(rows):
    out = []
    cands = [r for r in rows if r["regime"]["kind"] == "both_bind_interior"][::6]
    for r in cands:
        env = C.make_env(*r["env"])
        tot, _ = hp_partial(env, r["regime"]["t"], r["pbar"])
        out.append(dict(env=r["env"], dU_formula=r["regime"]["dU"], dW_dp_50digit=float(tot),
                        rel_diff=rel(float(tot), r["regime"]["dU"])))
        log("B", r["env"][:2], "formula=%.15f hp=%.15f rel=%.1e" % (r["regime"]["dU"], float(tot), out[-1]["rel_diff"]))
    return out


# ---------------------------------------------------------------- C. pbar scans
def kind_of(env, p, groups):
    try:
        return V.regime(env, p, groups)["kind"]
    except Exception as ex:      # recorded
        return "error:" + type(ex).__name__


def part_c(rows, n=49):
    picks = []
    want = ["both_bind_interior", "both_bind_clip_tauL", "slack", "one_bind_corner_L"]
    for w in want:
        picks += [r for r in rows if r["regime"]["kind"] == w][:2]
    picks = picks[:7]
    out = []
    for r in picks:
        env = C.make_env(*r["env"])
        groups = E.env_groups(env)
        tb, q = V.balance(env, groups)
        t_inf = float(LC.free_opt(env, LC.Locus(groups[0], q), LC.Locus(groups[1], q)))   # free_opt does not use pbar
        p_slack = max(V.h1_full(groups[0], t_inf / env.nL), V.h1_full(groups[1], (env.k - t_inf) / env.nH))
        lo, hi = q - 0.12, p_slack + 0.03
        grid = np.linspace(lo, hi, n)
        pts = []
        for p in grid:
            R = V.regime(env, p, groups)
            Un = V.U_num(env, p, groups)
            if Un is None:
                pts.append(dict(pbar=float(p), feasible=False))
                continue
            f = fd(lambda x: V.U_num(env, x, groups), p, 1e-5)
            pts.append(dict(pbar=float(p), kind=R["kind"], S_ok=R["S_ok"], L=R["L"], dU=R["dU"],
                            lead=R["lead"], fd_c=f["central"], fd_l=f["left"], fd_r=f["right"],
                            U_num=Un, U_closed=V.U_closed(env, p, groups)))
        # switches: bisection on the regime label between neighbouring grid points
        sw = []
        for a, b in zip(pts[:-1], pts[1:]):
            if a.get("kind") and b.get("kind") and a["kind"] != b["kind"]:
                x0, x1 = a["pbar"], b["pbar"]
                for _ in range(45):
                    m = 0.5 * (x0 + x1)
                    if kind_of(env, m, groups) == a["kind"]:
                        x0 = m
                    else:
                        x1 = m
                ps = 0.5 * (x0 + x1)
                one = {}
                for h in (1e-4, 1e-5, 1e-6):
                    f = fd(lambda x: V.U_num(env, x, groups), ps, h)
                    one[str(h)] = dict(left=f["left"], right=f["right"])
                sw.append(dict(pbar=ps, frm=a["kind"], to=kind_of(env, x1, groups), grid_next=b["kind"],
                               formula_left=V.regime(env, ps - 1e-9, groups)["dU"],
                               formula_right=V.regime(env, ps + 1e-9, groups)["dU"], one_sided=one))
        Us = np.array([x["U_num"] for x in pts if "U_num" in x])
        d2 = np.diff(Us, 2)
        ok = [x for x in pts if "fd_c" in x]
        near = lambda x: any(abs(x["pbar"] - s["pbar"]) < 3e-5 for s in sw)
        errs = [rel(x["dU"], x["fd_c"]) if abs(x["fd_c"]) > 1e-9 else abs(x["dU"] - x["fd_c"]) for x in ok if not near(x)]
        out.append(dict(env=r["env"], q=q, t_b=tb, t_inf=t_inf, p_slack=p_slack, points=pts, switches=sw,
                        max_err_away_from_switches=max(errs), max_value_diff=max(abs(x["U_num"] - x["U_closed"]) for x in ok),
                        max_second_difference=float(d2.max()) if d2.size else None))
        log("C", r["env"][:2], "q=%.4f p_slack=%.4f switches=%s maxerr=%.1e maxvaldiff=%.1e maxd2=%.1e" %
            (q, p_slack, [(round(s["pbar"], 5), s["frm"], s["to"]) for s in sw], max(errs), out[-1]["max_value_diff"],
             out[-1]["max_second_difference"]))
    return out


# ---------------------------------------------------------------- D. finite changes
def part_d():
    sens = [r for r in json.load(open(C.RES / "p3_compare_sens.json"))["rows"] if 0.10 - r["delta"] > 1e-12]
    out = []
    for r in sens:
        env = C.make_env(r["N"], r["k"], r["delta"], r["delta_y"], r["pz"])
        groups = E.env_groups(env)
        Wh, cap = r["W_hand"], r["cap"]
        base = V.U_num(env, cap, groups)
        d0 = V.regime(env, cap, groups)["dU"]
        rec = dict(env=[r["N"], r["k"], r["delta"], r["delta_y"], r["pz"]], W_hand=Wh, cap=cap,
                   kind_cap=V.regime(env, cap, groups)["kind"], levels={})
        tb, q = V.balance(env, groups)
        t_inf = float(LC.free_opt(env, LC.Locus(groups[0], q), LC.Locus(groups[1], q)))
        p_slack = max(V.h1_full(groups[0], t_inf / env.nL), V.h1_full(groups[1], (env.k - t_inf) / env.nH))
        rec.update(q=q, p_slack=p_slack)
        for lev, L in r["levels"].items():
            pb = L["pbar"]
            # piecewise trapezoid, split at the kink q (and at p_slack), so that the kink is a node
            cuts = [cap] + [x for x in (q, p_slack) if cap < x < pb] + [pb]
            integ, grid = 0.0, []
            for x0, x1 in zip(cuts[:-1], cuts[1:]):
                gg = np.linspace(x0, x1, 81)
                gg[0], gg[-1] = x0 + 1e-10, x1 - 1e-10
                der = np.array([V.regime(env, x, groups)["dU"] for x in gg])
                integ += float(np.sum(0.5 * (der[1:] + der[:-1]) * np.diff(gg)))
                grid += list(gg)
            Un = V.U_num(env, pb, groups)
            kinds = sorted(set(V.regime(env, x, groups)["kind"] for x in grid))
            m2 = L["methods"]["M2"]
            rec["levels"][lev] = dict(pbar=pb, dU_R=Un - base, integral=integ, linear_zeta1k=V.regime(env, cap, groups)["lead"] * (pb - cap),
                                      linear_at_cap=d0 * (pb - cap), kinds=kinds,
                                      M2_W=m2.get("W"), M2_repaired=m2.get("repaired"), F_W=L["methods"]["F"].get("W"),
                                      U_R=Un)
        out.append(rec)
        l4 = rec["levels"]["0.04"]
        log("D", rec["env"][:2], rec["kind_cap"], "dU_R(0.04)=%.5f integral=%.5f lin=%.5f lin_cap=%.5f kinds=%s" %
            (l4["dU_R"], l4["integral"], l4["linear_zeta1k"], l4["linear_at_cap"], l4["kinds"]))
    return out


# ---------------------------------------------------------------- E. small random search
def part_e(n_env=60, n_p=10, seed=20261107):
    rng = np.random.default_rng(seed)
    out = []
    while len(out) < n_env:
        N = int(rng.integers(5, 16)) * 2
        k = int(np.clip(round(rng.uniform(0.15, 0.9) * N), 1, N - 1))
        delta, dy = float(rng.uniform(0.0, 0.099)), float(rng.uniform(0.0, 0.2))
        p01, p11 = float(rng.uniform(0.1, 0.5)), float(rng.uniform(0.4, 0.9))
        e = [N, k, delta, dy, [[1 - p01, p01], [1 - p11, p11]]]
        env = C.make_env(*e)
        groups = E.env_groups(env)
        rec = dict(env=e, points=[])
        try:
            tb, q = V.balance(env, groups)
            t_inf = float(LC.free_opt(env, LC.Locus(groups[0], q), LC.Locus(groups[1], q)))
            p_slack = max(V.h1_full(groups[0], t_inf / env.nL), V.h1_full(groups[1], (env.k - t_inf) / env.nH))
        except Exception as ex:          # recorded, not dropped
            rec["error"] = repr(ex)
            out.append(rec)
            continue
        rec.update(q=q, p_slack=p_slack)
        for p in np.linspace(q - 0.1, p_slack + 0.02, n_p):
            try:
                R = V.regime(env, p, groups)
            except Exception as ex:
                rec["points"].append(dict(pbar=float(p), error=repr(ex)))
                continue
            f = fd(lambda x: V.U_num(env, x, groups), p, 1e-5)
            if f is None:
                rec["points"].append(dict(pbar=float(p), feasible=False))
                continue
            sol = O.solve_R_fine(env, p + O.MARGIN)
            envn, bind = envelope_at_numeric(env, groups, sol, p)
            conds = dict(C1p=R["C1p"], C2p=R["C2p"], L=R["L"], S_ok=R["S_ok"])
            kink = abs(f["left"] - f["right"]) > 1e-3 * max(1.0, abs(f["central"]))
            rec["points"].append(dict(pbar=float(p), kind=R["kind"], conds=conds, dU=R["dU"], fd_c=f["central"],
                                      fd_l=f["left"], fd_r=f["right"], near_kink=bool(kink),
                                      envelope_numeric=envn, binding_numeric=bind))
        out.append(rec)
    return out


if __name__ == "__main__":
    A = part_a()
    log("cpu after A", time.process_time() - T0)
    B = part_b(A)
    Cs = part_c(A)
    log("cpu after C", time.process_time() - T0)
    D = part_d()
    Es = part_e()
    log("cpu total", time.process_time() - T0)
    C.dump(dict(pool=A, hp=B, scans=Cs, finite=D, random=Es, cpu_seconds=time.process_time() - T0),
           "phase39_derivative_validation.json")
    (C.RES / "phase39_derivative_validation.log").write_text("\n".join(LOG) + "\n")
