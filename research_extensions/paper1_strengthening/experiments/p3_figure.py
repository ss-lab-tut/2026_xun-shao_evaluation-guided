"""Phase 3 figure: welfare gain over the hand design against the enforcement level pbar for two
representative environments (D70-type and test-type), with the frontier U_F of E4 and the
mechanisms of Phase 3 at pbar_tol and the sensitivity levels. Writes ../reports/figures/p3_w_pstar.png."""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np               # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
RES = HERE / "results"
OUT = HERE.parent / "reports" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
COL = {"F": "#2a78d6", "M2": "#eb6834", "M1": "#1baf7a", "YONLY": "#eda100", "ATTR": "#e87ba4"}
LAB = {"F": "solve_F (optimum)", "M2": "Method 2 (balanced)", "M1": "Method 1 (hand split)",
       "YONLY": "best y-only", "ATTR": "best attribute-only"}
ENVS = [((14, 10, 0.03, 0.025, 0.65), "d70", "D70-type: N=14, k=10, Δ=0.03, δy=0.025, default P_Z"),
        ((20, 14, 0.10, 0.075, 0.70), "e2", "test-type: N=20, k=14, Δ=0.10, δy=0.075, test P_Z")]


def key(r):
    return (r["N"], r["k"], round(r["delta"], 3), round(r["delta_y"], 3), round(r["pz"][1][1], 2))


cap_rows = {}
for s in ("d70", "e2"):
    for r in json.load(open(RES / f"p3_compare_{s}.json"))["rows"]:
        cap_rows[key(r)] = r
sens = {key(r): r for r in json.load(open(RES / "p3_compare_sens.json"))["rows"]}
front = {}
for s in ("d70", "e2"):
    for r in json.load(open(RES / f"e4_frontier_{s}.json"))["rows"]:
        front[key(r)] = r

fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharey=False)
for ax, (k_, _, title) in zip(axes, ENVS):
    rc, rs, fr = cap_rows[k_], sens[k_], front[k_]
    Wh, ph = rc["W_hand"], rc["p_hand"]
    lev = [x for x in fr["levels"] if x.get("U_F") is not None]
    P = np.array([x["pbar"] for x in lev])
    ax.plot(P, 100 * (np.array([x["U_F"] for x in lev]) / Wh - 1), color="#b8b7b0", lw=1.2, zorder=1,
            label="frontier U_F (E4)")
    for m in ("F", "M2", "M1", "YONLY", "ATTR"):
        pts = [(rc["levels"]["cap"]["pbar"], rc["levels"]["cap"]["methods"][m])]
        pts += [(rs["levels"][l]["pbar"], rs["levels"][l]["methods"][m]) for l in ("0.01", "0.02", "0.03", "0.04")]
        xs = [p for p, d in pts if d.get("status") == "ok"]
        ys = [100 * d["G_vs_hand"] for p, d in pts if d.get("status") == "ok"]
        ax.plot(xs, ys, color=COL[m], lw=2, marker="o", ms=5, label=LAB[m], zorder=3)
    for m, mk in (("HAND", "s"), ("UNI", "D"), ("DEEPSETS", "^")):
        d = rc["levels"]["cap"]["methods"].get(m, {})
        if d.get("status") == "ok":
            ax.scatter([d["p_exact"]], [100 * d["G_vs_hand"]], marker=mk, s=40, color="#0b0b0b", zorder=4)
            ax.annotate({"HAND": "hand", "UNI": "UNI", "DEEPSETS": "Deep Sets (violates)"}[m],
                        (d["p_exact"], 100 * d["G_vs_hand"]), textcoords="offset points", xytext={"HAND": (-30, -12), "UNI": (4, 6), "DEEPSETS": (6, -10)}[m],
                        fontsize=8, color="#52514e")
    ax.axvline(rc["levels"]["cap"]["pbar"], color="#52514e", lw=0.8, ls=":")
    ax.annotate("pbar_tol", (rc["levels"]["cap"]["pbar"], ax.get_ylim()[0]), textcoords="offset points",
                xytext=(3, 4), fontsize=8, color="#52514e")
    ax.set_title(title, fontsize=9)
    ax.set_xlabel("enforcement level pbar (max deviation gain allowed)")
    ax.set_ylabel("welfare gain over hand design (%)")
    ax.grid(color="#e6e5e0", lw=0.6)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
axes[0].legend(fontsize=7.5, frameon=False, loc="lower right")
fig.tight_layout()
fig.savefig(OUT / "p3_w_pstar.png", dpi=150)
print("written", OUT / "p3_w_pstar.png")
