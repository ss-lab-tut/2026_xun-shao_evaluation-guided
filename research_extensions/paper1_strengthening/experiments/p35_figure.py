"""Phase 3.5 figure: the relaxed welfare at a fixed split F(t), the upper envelope W_ext (both groups on
their extended loci, Proposition 9) and the free branch F_free (no enforcement) for one environment
with B nonempty and one with B empty; marks t_b (Method 2), t* (Theorem 2 / Proposition 11) and B.
Writes ../reports/figures/p35_locus.png."""
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np               # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import common as C      # noqa: E402
import design as D      # noqa: E402
import design35 as D3   # noqa: E402
import enf as E         # noqa: E402
import locus as LC      # noqa: E402
import opt as O         # noqa: E402

OUT = pathlib.Path(__file__).resolve().parents[1] / "reports" / "figures"
ENVS = [((14, 10, 0.03, 0.025, C.PZ_DEF), "B nonempty: N=14, k=10, Δ=0.03, δy=0.025 (D70)"),
        ((20, 4, 0.03, 0.025, C.PZ_DEF), "B empty: N=20, k=4, Δ=0.03, δy=0.025 (E3)")]
COL = dict(F="#2a78d6", ext="#eb6834", free="#1baf7a")

fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
for ax, (e, title) in zip(axes, ENVS):
    env = C.make_env(*e)
    groups = E.env_groups(env)
    pi_h, eh, _ = O.hand_design(env, C.FROZEN)
    pbar = C.cap_of(eh["p"])
    pb = pbar - D.MARGIN
    LL, LH = LC.Locus(groups[0], pb), LC.Locus(groups[1], pb)
    tlo, thi = O.t_range(env)
    t = np.linspace(tlo, thi, 3001)[1:-1]
    F = np.array([O.W_of_t(env, x, pbar, groups)[0] for x in t])
    sL, sH = t / env.nL, (env.k - t) / env.nH
    ok = (LL.b(sL) <= 1) & (LH.b(sH) <= 1)
    Wext = np.where(ok, env.nL * LL.w(sL) + env.nH * LH.w(sH), np.nan)
    Wfree = env.nL * LL.w_free(sL) + env.nH * LH.w_free(sH)
    g = lambda W: 100 * (W / eh["W"] - 1)
    feas = np.isfinite(F)
    lo, hi = t[feas].min(), t[feas].max()
    pad = 0.6 * (hi - lo)
    m = (t >= lo - pad) & (t <= hi + pad)
    if title.startswith("B empty"):      # in the B-nonempty panel F_free lies far above the plotted range
        ax.plot(t[m], g(Wfree[m]), color=COL["free"], lw=1.6, ls="--", label="F_free (no enforcement)")
    else:
        ax.plot(t[m], g(Wext[m]), color=COL["ext"], lw=1.6, label="W_ext (both groups on h1 = pbar locus)")
    ax.plot(t[m & feas], g(F[m & feas]), color=COL["F"], lw=2.4, label="F(t) (relaxed, enforcement pbar_tol)")
    tauL, tauH = LC.crossings(env, groups, pbar)
    if tauH < tauL:
        ax.axvspan(tauH, tauL, color="#e6e5e0", alpha=0.7, lw=0, label="both-bind region B")
    _, info = D3.split_rule(env, pbar, groups)
    _, info_o = D3.split_rule(env, pbar, groups, variant="opt")
    tb, ts = info["t_balance"], info_o["t"]
    for x, mk, lab in ((tb, "o", "t_b (Method 2)"), (ts, "*", "t* (Thm 2 / Prop 11)")):
        ax.scatter([x], [g(O.W_of_t(env, x, pbar, groups)[0])], marker=mk, s=70 if mk == "*" else 40,
                   color="#0b0b0b", zorder=5, label=lab)
    yl = g(F[feas]).max()
    ax.set_ylim(yl - (0.6 if title.startswith("B empty") else 0.25), yl + 0.12)
    ax.set_title(title, fontsize=9)
    ax.set_xlabel("split t = expected SELL to group L")
    ax.set_ylabel("welfare gain over hand design (%)")
    ax.grid(color="#e6e5e0", lw=0.6)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
for ax in axes:
    ax.legend(fontsize=7.2, frameon=False, loc="lower left")
fig.tight_layout()
OUT.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT / "p35_locus.png", dpi=150)
print("written", OUT / "p35_locus.png")
