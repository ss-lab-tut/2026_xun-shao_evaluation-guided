"""E4 (part 6): documented examples, with the split t optimised continuously (opt.solve_R_fine).
(i) pi_g1 is not monotone in pbar: validation environment N = 10, k = 6, Delta = 0.03 (group H).
    Recorded with the y-priority deficit a_max - a, which stays 0 while pi_H1 rises.
(ii) the shadow-price formula (Observation 1) at a corner optimum: the first level of the same
    environment's path (e4g_optimum_classes.json) whose classes are corner + interior or corner + free;
    one-sided finite differences of U_R against the formula."""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import common as C      # noqa: E402
import enf as E         # noqa: E402
import opt as O         # noqa: E402

out = {}
e = (10, 6, 0.03, 0.025, C.PZ_DEF)
env = C.make_env(*e)
GL, GH = E.env_groups(env)
paths = {tuple(p["env"][:4]): p["path"] for p in json.load(open(C.RES / "e4g_optimum_classes.json"))["paths"]}
path = paths[e[:4]]
rows = []
for x in path:
    r = O.solve_R_fine(env, x["pbar"])
    rows.append(dict(pbar=x["pbar"], t=r["t"], pi1_H=float(E.pi_of(GH.p, r["sH"], r["aH"])[1]),
                     deficit_H=float(E.a_range(GH.p, r["sH"])[1] - r["aH"]), s_H=r["sH"], classes=x["classes"]))
up = [i for i in range(1, len(rows)) if rows[i]["pi1_H"] > rows[i - 1]["pi1_H"] + 1e-4]
out["pi1_nonmonotone"] = dict(env="N=10 k=6 Delta=0.03 delta_y=0.025 P_Z default", n_increases=len(up),
                              first=rows[up[0] - 1:up[0] + 3] if up else None,
                              deficit_at_increases=[rows[i]["deficit_H"] for i in up],
                              s_H_over_1_minus_pH=[rows[i]["s_H"] / (1 - GH.p) for i in up])


def formula(env, r, pb):
    lam = 0.0
    for Gr, s, a in ((GL, r["sL"], r["aL"]), (GH, r["sH"], r["aH"])):
        amax = E.a_range(Gr.p, s)[1]
        if float(Gr.p_limit(s, a)) >= pb - 1e-6 and a < amax - 1e-7:
            h = 1e-7
            lam += Gr.n * float((Gr.W(s, a + h) - Gr.W(s, a - h)) / (Gr.p_limit(s, a + h) - Gr.p_limit(s, a - h)))
    return lam


ex = []
for x in path:
    if "corner" in x["classes"]:
        pb = x["pbar"]
        r0, rp, rm = (O.solve_R_fine(env, pb + d) for d in (0.0, 1e-4, -1e-4))
        ex.append(dict(pbar=pb, classes=x["classes"], fd_right=(rp["W"] - r0["W"]) / 1e-4,
                       fd_left=(r0["W"] - rm["W"]) / 1e-4, formula=formula(env, r0, pb)))
interior = [x for x in path if x["classes"] == ["interior", "interior"]]
chk = []
for x in interior[:3]:
    pb = x["pbar"]
    r0, rp, rm = (O.solve_R_fine(env, pb + d) for d in (0.0, 1e-4, -1e-4))
    chk.append(dict(pbar=pb, fd=(rp["W"] - rm["W"]) / 2e-4, formula=formula(env, r0, pb)))
out["shadow_price_corner"] = ex[:5]
out["shadow_price_interior"] = chk
C.dump(out, "e4f_counterexample_records.json")
print(json.dumps(out, indent=1, default=str)[:3000])


# ---- (iii) corner shadow price: differentiate along the corner curve t_c(pbar) ----
def corner_formula(env, r, pb, h=1e-6):
    groups = (GL, GH)
    s_of = lambda t: (t / env.nL, (env.k - t) / env.nH)
    st = []
    for g, (Gr, s, a) in enumerate(((GL, r["sL"], r["aL"]), (GH, r["sH"], r["aH"]))):
        amax = E.a_range(Gr.p, s)[1]
        st.append("corner" if a >= amax - 1e-7 and float(Gr.p_limit(s, a)) >= pb - 1e-6 else
                  ("free" if a >= amax - 1e-7 else "interior"))
    if "corner" not in st:
        return None
    c = st.index("corner")
    o = 1 - c

    def pc(t):                       # corner group's p at full y-priority, as a function of t
        s = s_of(t)[c]
        return float(groups[c].p_limit(s, E.a_range(groups[c].p, s)[1]))

    def F(t):                        # welfare on the branch with group c at full y-priority
        sc, so = s_of(t)[c], s_of(t)[o]
        Wc = groups[c].n * float(groups[c].W(sc, E.a_range(groups[c].p, sc)[1]))
        lo, hi, ok = groups[o].a_interval(so, pb - 1e-9)
        ao = min(E.a_range(groups[o].p, so)[1], hi[0])
        return Wc + groups[o].n * float(groups[o].W(so, ao))
    t = r["t"]
    dpc = (pc(t + h) - pc(t - h)) / (2 * h)
    # the branch lies on the side of t_c where group c's constraint holds; use that one-sided slope
    side = -1 if dpc > 0 else 1
    dF = (F(t + side * h) - F(t)) / (side * h)
    lam = dF / dpc
    if st[o] == "interior":
        so = s_of(t)[o]
        a = r["aH"] if o == 1 else r["aL"]
        q = 1e-7
        Gr = groups[o]
        lam += Gr.n * float((Gr.W(so, a + q) - Gr.W(so, a - q)) / (Gr.p_limit(so, a + q) - Gr.p_limit(so, a - q)))
    return dict(classes=st, formula=lam)


cor = []
for x in path:
    if "corner" in x["classes"]:
        pb = x["pbar"]
        r0, rp, rm = (O.solve_R_fine(env, pb + d) for d in (0.0, 1e-5, -1e-5))
        cf = corner_formula(env, r0, pb)
        cor.append(dict(pbar=pb, classes=x["classes"], fd_right=(rp["W"] - r0["W"]) / 1e-5,
                        fd_left=(r0["W"] - rm["W"]) / 1e-5, corner_formula=None if cf is None else cf["formula"]))
out["shadow_price_corner_formula"] = cor
rel = [abs(0.5 * (x["fd_right"] + x["fd_left"]) - x["corner_formula"]) / abs(0.5 * (x["fd_right"] + x["fd_left"]))
       for x in cor if x["corner_formula"] is not None and abs(x["fd_right"] - x["fd_left"]) < 0.02 * abs(x["fd_right"])]
out["shadow_price_corner_formula_relerr"] = dict(n_smooth=len(rel), max=max(rel) if rel else None,
                                                 median=float(np.median(rel)) if rel else None,
                                                 n_kinked=len(cor) - len(rel))
C.dump(out, "e4f_counterexample_records.json")
print(out["shadow_price_corner_formula_relerr"])
for x in cor[:8]:
    print({k: (round(v, 5) if isinstance(v, float) else v) for k, v in x.items()})


# ---- (iv) both formulas on every level of every e4g path ----
allrows = []
for P_ in json.load(open(C.RES / "e4g_optimum_classes.json"))["paths"]:
    env = C.make_env(*P_["env"])
    GL, GH = E.env_groups(env)
    for x in P_["path"]:
        pb = x["pbar"]
        if x["classes"] == ["free", "free"]:
            continue
        r0, rp, rm = (O.solve_R_fine(env, pb + d) for d in (0.0, 1e-5, -1e-5))
        if r0 is None or rp is None or rm is None:
            continue
        fdr, fdl = (rp["W"] - r0["W"]) / 1e-5, (r0["W"] - rm["W"]) / 1e-5
        cf = corner_formula(env, r0, pb)
        val = cf["formula"] if cf is not None else formula(env, r0, pb)
        allrows.append(dict(env=P_["env"][:4], pbar=pb, classes=x["classes"], fd_right=fdr, fd_left=fdl,
                            formula=val, kinked=bool(abs(fdr - fdl) > 0.02 * max(abs(fdr), abs(fdl), 1e-9))))
smooth = [r for r in allrows if not r["kinked"]]
err = [abs(0.5 * (r["fd_right"] + r["fd_left"]) - r["formula"]) / max(1e-9, abs(0.5 * (r["fd_right"] + r["fd_left"])))
       for r in smooth if abs(r["fd_right"]) > 1e-3]
out["shadow_price_all"] = dict(n=len(allrows), n_kinked=len(allrows) - len(smooth), n_checked=len(err),
                               max_relerr=max(err), median_relerr=float(np.median(err)),
                               n_relerr_over_1pct=sum(e_ > 0.01 for e_ in err), rows=allrows)
C.dump(out, "e4f_counterexample_records.json")
print({k: v for k, v in out["shadow_price_all"].items() if k != "rows"})
bad = sorted([r for r in smooth if abs(r["fd_right"]) > 1e-3],
             key=lambda r: -abs(0.5 * (r["fd_right"] + r["fd_left"]) - r["formula"]) / abs(r["fd_right"]))[:4]
for r in bad:
    print(r)
