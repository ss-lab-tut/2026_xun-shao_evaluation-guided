"""Figures of the manuscript (tcns/body.tex) from saved results (no experiment is run).
  fig_gamma.pdf : a-priori bound Gamma (Corollary 3) against the realised gap of the balanced split,
                  relaxed problem, all environments with B nonempty (development + C + D, and E);
  fig_E.pdf     : confirmation set E, gap to solve_F of Method 2 and Method 3 per environment.
The other two figures are copied from reports/figures (p3_w_pstar.png, p35_locus.png)."""
import json
import pathlib
import shutil

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np               # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
JC = HERE.parent
RES = JC.parent / "experiments" / "results"
FIG = JC / "figures"
FIG.mkdir(exist_ok=True)
C1, C2, C3, INK, GRID = "#2a78d6", "#eb6834", "#1baf7a", "#52514e", "#e6e5e0"
plt.rcParams.update({"font.size": 8, "axes.edgecolor": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK})


def style(ax):
    ax.grid(color=GRID, lw=0.6)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)


th = [r for r in json.load(open(RES / "p35_locus_theory.json"))["rows"] if r["B_nonempty"]]
E = json.load(open(RES / "p36_E_evaluation.json"))["rows"]
fig, ax = plt.subplots(figsize=(3.4, 2.6))
g1 = np.array([r["cert"]["Gamma_rel"] for r in th]); a1 = np.array([max(r["gap_R_rel"], 1e-12) for r in th])
EB = [r for r in E if r["pred"]["B"]]
g2 = np.array([r["pred"]["Gamma_abs"] / r["W_hand"] for r in EB]); a2 = np.array([max((r["U_R"] - r["F_tb"]) / r["W_hand"], 1e-12) for r in EB])
lo, hi = 1e-9, 2e-5
ax.plot([lo, hi], [lo, hi], color=INK, lw=0.8, ls="--", label="gap = $\\Gamma$")
ax.scatter(g1, a1, s=14, color=C1, label=f"development + C + D ({len(th)})", zorder=3)
ax.scatter(g2, a2, s=22, marker="D", color=C2, edgecolor="white", lw=0.4, label=f"confirmation set E ({len(EB)})", zorder=4)
ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(lo, hi); ax.set_ylim(lo, hi)
ax.set_xlabel("a-priori bound $\\Gamma$ (relative to $W_{\\mathrm{hand}}$)")
ax.set_ylabel("realised gap $U_R-F(t_b)$ (relative)")
style(ax); ax.legend(frameon=False, fontsize=6.5, loc="upper left")
fig.tight_layout(); fig.savefig(FIG / "fig_gamma.pdf"); plt.close(fig)

Em = [r for r in E if not r["pred"]["B"]] 
Em.sort(key=lambda r: r["methods"]["M2"]["gap_rel"])
fig, ax = plt.subplots(figsize=(3.4, 2.5))
x = np.arange(len(Em))
for key, col, mk, lab in (("M2", C2, "o", "Method 2 (balanced split)"), ("M3", C1, "s", "Method 3 (switching rule)")):
    v = np.array([max(r["methods"][key]["gap_rel"], 1e-9) for r in Em])
    ax.scatter(x, v, color=col, marker=mk, s=18, label=lab, zorder=3)
ax.axhline(1e-4, color=INK, lw=0.7, ls=":")
ax.annotate("pre-registered tolerance $10^{-4}$", (0, 1.25e-4), ha="left", fontsize=6.5, color=INK)
for i, r in enumerate(Em):
    if r["name"] == "E17":
        ax.annotate("E17", (i, r["methods"]["M3"]["gap_rel"]), textcoords="offset points", xytext=(-14, 4), fontsize=6.5, color=INK)
ax.set_yscale("log"); ax.set_ylim(5e-10, 3e-1)
ax.set_xticks(x); ax.set_xticklabels([r["name"] for r in Em], rotation=90, fontsize=6)
ax.set_ylabel("gap to \\texttt{solve\\_F} (relative to $W_{\\mathrm{hand}}$)".replace("\\texttt{solve\\_F}", "solve_F"))
style(ax); ax.legend(frameon=False, fontsize=6.5, loc="upper left")
fig.tight_layout(); fig.savefig(FIG / "fig_E.pdf"); plt.close(fig)
# fig_enforcement.pdf: marginal value of the enforcement level (Proposition 9) along pbar for all seven
# scanned pool environments of phase39_derivative_validation.json (part C: the first two pool environments
# of each regime, in pool order). Line: closed form; markers: left one-sided difference of the numerical
# relaxed optimum (h = 1e-5); at q the left and right one-sided differences at the located switch.
SC = json.load(open(RES / "phase39_derivative_validation.json"))["scans"]
fig, ax = plt.subplots(figsize=(3.4, 2.5))
for i, c in enumerate(SC):
    pts = [p for p in c["points"] if "dU" in p]
    zk = pts[0]["lead"]
    x = np.array([p["pbar"] - c["q"] for p in pts])
    y = np.array([p["dU"] / zk for p in pts])
    for side in (x < 0, x > 0):                     # no line across the kink at q (a jump of the derivative)
        ax.plot(x[side], y[side], color=C1, lw=0.9, alpha=0.85, zorder=2,
                label="closed form (7 env.)" if (i == 0 and side[0]) else None)
    ax.scatter(x[::3], [p["fd_l"] / zk for p in pts][::3], s=7, facecolor="white", edgecolor=INK, lw=0.5, zorder=3,
               label="left difference, $h=10^{-5}$" if i == 0 else None)
    for s in c["switches"]:
        if abs(s["pbar"] - c["q"]) < 1e-6:
            o = s["one_sided"]["1e-05"]
            ax.scatter([0, 0], [o["left"] / zk, o["right"] / zk], s=14, marker="^", color=C2, zorder=4,
                       label="one-sided at $q$" if not any(h.get_label() == "one-sided at $q$" for h in ax.collections) else None)
    ax.plot([c["p_slack"] - c["q"]], [0], marker="|", color=INK, ms=6, zorder=4)
ax.axhline(1, color=INK, lw=0.6, ls="--")
ax.annotate("$\\zeta_1k$", (-0.118, 1.03), fontsize=6.5, color=INK)
ax.axvline(0, color=INK, lw=0.6, ls=":")
ax.annotate("both groups bound\n($\\bar p<q$)", (-0.112, 0.80), fontsize=6.5, color=INK)
ax.annotate("one group bound,\nthen slack", (0.004, 0.50), fontsize=6.5, color=INK)
ax.annotate("ticks: $\\bar p_{\\mathrm{slack}}-q$", (0.045, 0.10), fontsize=6.5, color=INK)
ax.set_xlim(-0.122, 0.09); ax.set_ylim(-0.05, 1.3)
ax.set_xlabel("$\\bar p-q$")
ax.set_ylabel("$(dU_{\\mathcal{R}}/d\\bar p)\\,/\\,\\zeta_1k$")
style(ax); ax.legend(frameon=False, fontsize=6, loc="lower left", bbox_to_anchor=(0.0, 0.18))
fig.tight_layout(); fig.savefig(FIG / "fig_enforcement.pdf", metadata={"CreationDate": None}); plt.close(fig)
for src, dst in (("p3_w_pstar.png", "fig_frontier.png"), ("p35_locus.png", "fig_locus.png")):
    shutil.copy(JC.parent / "reports" / "figures" / src, FIG / dst)
print("figures written")
