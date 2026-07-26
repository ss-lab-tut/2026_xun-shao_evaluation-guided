"""Figures for the paper. Every number traces to the stored results.

Fig. 1   the eight test environments in the (W, p*) plane, with the delta_p cap and the
         delta_W line
Fig. 2   the contribution ladder at low and high concentration, with the certified ceiling
         drawn as a horizontal line
Fig. S1  frozen predictions against observed outcomes (supplementary; the body carries the
         equivalent table)
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import paths

d5 = json.load(open(paths.RESULTS / "09_test_evaluation.json"))

# ---------------------------------------------------------------- Fig.1
fig, axes = plt.subplots(2, 4, figsize=(19, 8.6))
for ax, r in zip(axes.ravel(), d5):
    pts = [("UNI", r["W_uni"], r["p_uni"], "o", "tab:gray"),
           ("hand-design", r["W_hd"], r["p_hd"], "s", "tab:blue"),
           ("generic DL", r["generic"]["W"], r["generic"]["p"], "^", "tab:orange"),
           ("diagnosis DL", r["diagnosis"]["W"], r["diagnosis"]["p"], "D", "tab:red"),
           (r"$U_c$ (certified ceiling)", r["W_c"], r["p_c"], "*", "tab:green"),
           (r"$U$ (welfare ceiling)", r["W_u"], r["p_u"], "P", "tab:purple")]
    ax.axvline(r["cap"], color="crimson", ls="--", lw=1.3, label=r"$\delta_p$ cap")
    ax.axhline(r["W_hd"] * 1.03, color="seagreen", ls=":", lw=1.3,
               label=r"hand-design $+\delta_W$")
    for nm, W, p, mk, col in pts:
        ax.plot([p], [W], mk, color=col, ms=11, mec="k", mew=0.6, label=nm)
    ax.set_title(f"N={r['N']}, k={r['k']}, $\\Delta$={r['delta']:.2f}"
                 f"  (k/N={r['k']/r['N']:.2f})", fontsize=10)
    ax.set_xlabel(r"$p^*$ (minimum enforcement penalty)")
    ax.set_ylabel("$W$ (exact welfare)")
    ax.grid(alpha=0.25)
h, l = axes[0, 0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=4, frameon=False, fontsize=10.5)
fig.suptitle("Welfare and enforcement on the unseen test environments "
             "(exact evaluation; each mechanism plotted as a $(W,p^*)$ pair)",
             fontsize=13)
fig.tight_layout(rect=[0, 0.085, 1, 0.955])
fig.savefig(paths.FIGURES / "fig1_test_frontier.png", dpi=150)
print("-> fig1_test_frontier.png")

# ---------------------------------------------------------------- Fig.2
lows = [r for r in d5 if r["k"] / r["N"] < 0.5]
highs = [r for r in d5 if r["k"] / r["N"] >= 0.5]
fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.4))
for ax, grp, ttl in ((axes[0], lows, "low concentration ($k/N \\approx 0.30$)"),
                     (axes[1], highs, "high concentration ($k/N \\approx 0.70$)")):
    keys = [("UNI", lambda r: r["W_uni"], None),
            ("hand-design", lambda r: r["W_hd"], lambda r: True),
            ("generic DL", lambda r: r["generic"]["W"],
             lambda r: r["generic"]["p"] <= r["cap"] + 1e-12),
            ("diagnosis DL", lambda r: r["diagnosis"]["W"],
             lambda r: r["diagnosis"]["p"] <= r["cap"] + 1e-12),
            ("$U$ (welfare ceiling)", lambda r: r["W_u"],
             lambda r: r["p_u"] <= r["cap"] + 1e-12),
            ("first-best", lambda r: r["fb"], None)]
    # mean relative to the hand-designed representative
    vals = [np.mean([(f(r) / r["W_hd"] - 1) * 100 for r in grp]) for _, f, _ in keys]
    cert = [None if c is None else all(c(r) for r in grp) for _, _, c in keys]
    uc = np.mean([(r["W_c"] / r["W_hd"] - 1) * 100 for r in grp])
    x = np.arange(len(keys))
    cols = ["tab:gray", "tab:blue", "tab:orange", "tab:red", "tab:purple", "0.3"]
    for i, (v, c, col) in enumerate(zip(vals, cert, cols)):
        ax.bar(i, v, color=col, alpha=0.85,
               hatch="" if c in (None, True) else "///",
               edgecolor="k", linewidth=0.6)
        ax.text(i, v + (0.4 if v >= 0 else -0.9), f"{v:+.2f}%",
                ha="center", fontsize=9)
    ax.axhline(uc, color="tab:green", lw=2.4,
               label=f"$U_c$ certified ceiling ({uc:+.2f}%)")
    ax.axhline(3.0, color="seagreen", ls=":", lw=1.5, label=r"$\delta_W = 3\%$")
    ax.axhline(0, color="k", lw=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels([k for k, _, _ in keys], rotation=20, ha="right", fontsize=9)
    ax.set_ylabel("welfare relative to hand-designed representative (%)")
    ax.set_title(ttl, fontsize=11)
    ax.grid(axis="y", alpha=0.25)
    ax.legend(fontsize=9, loc="upper left")
fig.suptitle("Contribution ladder on the test environments. "
             "Hatched bars violate the enforcement tolerance $\\delta_p$.", fontsize=12.5)
fig.tight_layout(rect=[0, 0, 1, 0.93])
fig.savefig(paths.FIGURES / "fig2_ladder.png", dpi=150)
print("-> fig2_ladder.png")

# ---------------------------------------------------------------- Fig.S1
uc = [(r["W_c"] / r["W_hd"] - 1) * 100 for r in d5]
dia = [(r["diagnosis"]["W"] / r["W_hd"] - 1) * 100 for r in d5]
gen = [(r["generic"]["W"] / r["W_hd"] - 1) * 100 for r in d5]
reach = [r["diagnosis"]["W"] / r["W_u"] * 100 for r in d5]
nviol = sum(1 for r in d5 if r["diagnosis"]["p"] > r["cap"] + 1e-12)
items = [
    ("diagnosis reaches\n>99% of $U$", (99, 100), (min(reach), max(reach)), True),
    ("diagnosis vs hand\n(predicted +1.0..+3.5%)", (1.0, 3.5), (min(dia), max(dia)), False),
    ("$U_c$ vs hand\n(predicted < +3%)", (0, 3.0), (min(uc), max(uc)), False),
    ("generic vs hand\n(predicted -4.1..+0.6%)", (-4.1, 0.6), (min(gen), max(gen)), False),
]
fig, ax = plt.subplots(figsize=(9.5, 4.6))
for i, (nm, pred, obs, hit) in enumerate(items):
    ax.plot(pred, [i + 0.14] * 2, lw=9, color="tab:blue", alpha=0.45,
            solid_capstyle="butt", label="predicted (frozen)" if i == 0 else None)
    ax.plot(obs, [i - 0.14] * 2, lw=9, color="tab:red" if not hit else "tab:green",
            solid_capstyle="butt", label="observed" if i == 0 else None)
ax.set_yticks(range(len(items)))
ax.set_yticklabels([n for n, _, _, _ in items], fontsize=9)
ax.set_xlabel("range (%)")
ax.set_title(f"Frozen predictions vs. observed test outcomes "
             f"(2 of 6 held; $\\delta_p$ violated in {nviol} of 8, predicted 8 of 8)",
             fontsize=11)
ax.grid(axis="x", alpha=0.25)
ax.legend(fontsize=9)
fig.tight_layout()
fig.savefig(paths.FIGURES / "figS1_prediction_vs_outcome.png", dpi=150)
print("-> figS1_prediction_vs_outcome.png")

print("\nAggregates used in the text and figures")
print(f"  U_c vs hand      : {min(uc):+.3f}% .. {max(uc):+.3f}%  (over delta_W in "
      f"{sum(1 for x in uc if x >= 3)}/8)")
print(f"  diagnosis vs hand: {min(dia):+.3f}% .. {max(dia):+.3f}%")
print(f"  generic vs hand  : {min(gen):+.3f}% .. {max(gen):+.3f}%")
print(f"  diagnosis / U    : {min(reach):.2f}% .. {max(reach):.2f}%")
print(f"  diagnosis over delta_p: {nviol}/8")
