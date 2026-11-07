"""Phase 3, structure behind Method 2 (development environments and C, at pbar_tol):
W(t) of the relaxed problem at fixed split t (Proposition 5) on a fine t grid, the region where
both groups bind (a_g = a_hi < a_max), the variation of W over that region (the "plateau"), and
where the balanced split t_b and the relaxed optimum lie. Writes results/p3_plateau.json."""
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common as C      # noqa: E402
import design as D      # noqa: E402
import enf as E         # noqa: E402
import opt as O         # noqa: E402
from p3_compare import SETS  # noqa: E402


def analyse(e, nt=4001):
    env = C.make_env(*e)
    groups = E.env_groups(env)
    pi_h, eh, which = O.hand_design(env, C.FROZEN)
    pbar = C.cap_of(eh["p"])
    tlo, thi = O.t_range(env)
    t = np.linspace(tlo, thi, nt)[1:-1]
    W = np.full(t.size, -np.inf)
    kind = np.zeros((t.size, 2), int)          # 0 infeasible, 1 binds (interior), 2 full priority
    Wsum = np.zeros(t.size)
    ok_all = np.ones(t.size, bool)
    for g, (Gr, s) in enumerate(zip(groups, (t / env.nL, (env.k - t) / env.nH))):
        lo, hi, ok = Gr.a_interval(s, pbar - D.MARGIN)
        amax = E.a_range(Gr.p, s)[1]
        a = np.where(ok, np.minimum(amax, hi), np.nan)
        kind[:, g] = np.where(~ok, 0, np.where(hi < amax - 1e-12, 1, 2))
        Wsum += np.where(ok, Gr.n * Gr.W(s, np.nan_to_num(a)), 0.0)
        ok_all &= ok
    W = np.where(ok_all, Wsum, -np.inf)
    both = (kind[:, 0] == 1) & (kind[:, 1] == 1)
    i_opt = int(np.argmax(W))
    m2 = D.method2(env, pbar, pi_h, groups)[1]
    rec = dict(env=list(e[:4]) + [e[4][1][1]], kN=env.k / env.N, branch=which,
               n_both=int(both.sum()), t_opt=float(t[i_opt]), opt_kinds=kind[i_opt].tolist(),
               t_b=m2["t_balance"], tb_kinds=[g["kind"] for g in m2["groups"]])
    if both.any():
        Wb = W[both]
        rec.update(plateau_t=[float(t[both].min()), float(t[both].max())],
                   plateau_rel_var=float((Wb.max() - Wb.min()) / eh["W"]),
                   opt_in_plateau=bool(both[i_opt]),
                   gap_plateau_max_to_opt=float((W[i_opt] - Wb.max()) / eh["W"]),
                   gap_plateau_min_to_opt=float((W[i_opt] - Wb.min()) / eh["W"]))
    return rec


if __name__ == "__main__":
    t0 = time.process_time()
    rows = []
    for name in ("val", "d70", "e2", "e3kN", "c"):
        for e in SETS[name]:
            r = analyse(e)
            r["set"] = name
            rows.append(r)
            print(name, r["env"], r["n_both"], r.get("plateau_rel_var"), r["opt_kinds"], r["tb_kinds"], flush=True)
    C.dump(dict(rows=rows, cpu_seconds=time.process_time() - t0), "p3_plateau.json")
    dev = [r for r in rows if r["set"] != "c" and "plateau_rel_var" in r]
    print("dev with plateau:", len(dev), "of", sum(r["set"] != "c" for r in rows),
          "max rel var", max(r["plateau_rel_var"] for r in dev),
          "opt in plateau", sum(r["opt_in_plateau"] for r in dev),
          "max gap plateau-min to opt", max(r["gap_plateau_min_to_opt"] for r in dev))
