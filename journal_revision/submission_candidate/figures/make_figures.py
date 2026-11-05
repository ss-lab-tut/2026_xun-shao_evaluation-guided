"""Figures of the submission candidate, from saved result files only (no new computation).

  fig_frontier.pdf  Experiment B  results/exp_b_merged.json
  fig_ablation.pdf  Experiment C  results/exp_c.json
  fig_mc.pdf        Experiment A  results/exp_a.json

Run from submission_candidate/:  python figures/make_figures.py
Palette: categorical slots 1-4 of the dataviz reference palette, in fixed order; every series
also carries its own marker and line style, so identity never rests on colour alone.
"""
import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
RES = HERE.parents[1] / "results"
C1, C2, C3, C4 = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"

plt.rcParams.update({
    "font.family": "serif", "font.size": 7.5, "axes.labelsize": 7.5, "axes.titlesize": 7.5,
    "legend.fontsize": 6.5, "xtick.labelsize": 6.5, "ytick.labelsize": 6.5,
    "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.5, "axes.axisbelow": True,
    "lines.linewidth": 1.2, "lines.markersize": 3.5, "pdf.fonttype": 42,
    "axes.spines.top": False, "axes.spines.right": False, "mathtext.fontset": "stix",
    "font.serif": ["STIXGeneral", "Times New Roman", "DejaVu Serif"],
})
W1 = 3.5   # IEEE single column, inches


def ach_env(e, l):
    return max(max(m["L_F_grid"], m["bnb_F"]["lb"]) for m in e["levels"]
               if m.get("L_F_grid") is not None and m["pbar"] <= l["pbar"])


# ------------------------------------------------------------------ Experiment B
def frontier():
    eb = {e["env"]: e for e in json.load(open(RES / "exp_b_merged.json"))["envs"]}
    ec = {r["env"]: r for r in json.load(open(RES / "exp_c.json"))["rows"]}
    panels = [("N=14 k=9 d=0.05", "(a) validation, $N{=}14$, $k{=}9$"),
              ("N=14 k=10 d=0.05", "(b) D70 (post hoc), $N{=}14$, $k{=}10$")]
    fig, axs = plt.subplots(1, 2, figsize=(W1, 2.25), sharey=False)
    for ax, (name, title) in zip(axs, panels):
        e = eb[name]
        h = e["hand"]["W"]
        lv = sorted([l for l in e["levels"] if l.get("L_F_grid") is not None and np.isfinite(l["pbar"])],
                    key=lambda l: l["pbar"])
        P = np.array([l["pbar"] for l in lv])
        rel = lambda w: (np.asarray(w) / h - 1) * 100
        ax.plot(P, rel([l["U_R_grid"] for l in lv]), color=MUTED, ls="--", lw=1.0,
                label="relaxed $\\mathcal{R}$ (grid; not realizable)")
        ax.plot(P, rel([l["bnb_F"]["ub"] for l in lv]), color=C1, ls=":", lw=1.2,
                label="upper bound over $\\mathcal{F}'$")
        ax.plot(P, rel([ach_env(e, l) for l in lv]), color=C1, marker="o", ms=2.6, lw=1.2,
                label="achieved, realizable")
        ax.axvline(e["cap"], color=C2, lw=1.0, ls="-.")
        ax.text(e["cap"], ax.get_ylim()[1] if False else rel([lv[-1]["U_R_grid"]])[0],
                " $\\bar p_{\\mathrm{tol}}$", color=INK, fontsize=6.2, va="top", ha="left")
        for key, mk, col, lab in (("hand", "s", C3, "hand design"), ("UNI", "^", MUTED, "UNI"),
                                  ("diagnosis", "D", C4, "diagnosis DS")):
            r = ec[name][key]
            ax.plot([r["p"]], rel([r["W"]]), marker=mk, color=col, ls="none", ms=4,
                    mec="white", mew=0.6, label=lab)
        ax.set_title(title, loc="left", fontsize=7)
        ax.set_xlabel("enforcement level $\\bar p$")
    axs[0].set_ylabel("$W$ vs hand design (%)")
    h_, l_ = axs[0].get_legend_handles_labels()
    fig.legend(h_, l_, loc="lower center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 0.0),
               handlelength=2.2, columnspacing=1.2)
    fig.tight_layout(rect=(0, 0.2, 1, 1), w_pad=0.8)
    fig.savefig(HERE / "fig_frontier.pdf")
    plt.close(fig)


# ------------------------------------------------------------------ Experiment C
def ablation():
    ec = json.load(open(RES / "exp_c.json"))["rows"]
    fig, ax = plt.subplots(figsize=(W1, 2.2))
    conds = [("attr_only", "attribute only", C2, "s"), ("y_only", "$y$ only", C1, "o"),
             ("attr_y", "attribute + $y$", C3, "^"), ("diagnosis", "diagnosis DS", C4, "D")]
    for key, lab, col, mk in conds:
        dx, dy = [], []
        for r in ec:
            v = r[key] if key == "diagnosis" else r[key]["inf"]
            dx.append(v["p"] - r["UNI"]["p"])
            dy.append((v["W"] / r["UNI"]["W"] - 1) * 100)
        ax.plot(dx, dy, marker=mk, color=col, ls="none", ms=3.6, mec="white", mew=0.5,
                label=lab, alpha=0.95)
    ax.axhline(0, color=MUTED, lw=0.6)
    ax.axvline(0, color=MUTED, lw=0.6)
    ax.set_xlabel("$p^*$ minus $p^*$ of UNI")
    ax.set_ylabel("$W$ vs UNI (%)")
    ax.legend(loc="lower center", frameon=False, ncol=4, handletextpad=0.2, columnspacing=0.8,
              bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout()
    fig.savefig(HERE / "fig_ablation.pdf")
    plt.close(fig)


# ------------------------------------------------------------------ Experiment A
def mc():
    ea = json.load(open(RES / "exp_a.json"))["rows"]
    fig, axs = plt.subplots(1, 2, figsize=(W1, 1.95))
    Ts = [1000, 10000, 100000, 1000000]
    med, lo, hi = [], [], []
    for T in Ts:
        v = [r["mc_W"][str(T)]["rel_err_mean"] * 100 for r in ea if str(T) in r["mc_W"]]
        med.append(np.median(v)); lo.append(min(v)); hi.append(max(v))
    ax = axs[0]
    ax.fill_between(Ts, lo, hi, color=C1, alpha=0.18, lw=0)
    ax.plot(Ts, med, color=C1, marker="o", ms=3, label="median\n(range shaded)")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("simulated periods $T$")
    ax.set_ylabel("mean $|$error$|$ in $W$ (%)")
    ax.set_title("(a) welfare", loc="left")
    ax.legend(frameon=False, loc="upper right", fontsize=6)
    ax = axs[1]
    groups = [("on the cap ($U_c$)", lambda r: r["mech"] == "Uc_realizable", C2, "o", "-"),
              ("$0.005$ inside (hand)", lambda r: r["mech"] == "hand", C3, "s", "--"),
              ("$\\geq 0.027$ above cap", lambda r: r["cap_margin"] < -0.01, C1, "^", ":")]
    for lab, f, col, mk, ls in groups:
        xs, ys = [], []
        for R in (100, 1000, 10000):
            v = [r["mc_p"][str(R)]["decision_error"] * 100 for r in ea
                 if f(r) and str(R) in r["mc_p"]]
            if v:
                xs.append(R); ys.append(np.mean(v))
        ax.plot(xs, ys, color=col, marker=mk, ls=ls, ms=3, label=lab)
    ax.axhline(5, color=MUTED, lw=0.6, ls="-")
    ax.text(105, 7, "declared 5%", color=MUTED, fontsize=6)
    ax.set_xscale("log")
    ax.set_ylim(-3, 103)
    ax.set_xlabel("rollouts per info set $R$")
    ax.set_ylabel("wrong cap decision (%)")
    ax.set_title("(b) cap decision", loc="left")
    ax.legend(frameon=False, loc="center", bbox_to_anchor=(0.5, 0.42), fontsize=6, handlelength=1.6)
    fig.tight_layout(w_pad=0.8)
    fig.savefig(HERE / "fig_mc.pdf")
    plt.close(fig)


if __name__ == "__main__":
    frontier()
    ablation()
    mc()
    print("figures written to", HERE)
