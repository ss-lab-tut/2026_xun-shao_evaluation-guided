import csv, numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

rows = list(csv.DictReader(open("/home/claude/margin_grid.csv")))
PS = [1.0, 1.5, 1.8]
MS = [0.0, 0.05, 0.1, 0.15, 0.2, 0.4]
def cell(p, m):
    return [r for r in rows if abs(float(r["p"])-p)<1e-9 and abs(float(r["m"])-m)<1e-9]

fig, ax = plt.subplots(1, 3, figsize=(13.5, 4.0))
colors = {1.0: "#1b4965", 1.5: "#5fa8d3", 1.8: "#c1666b"}
mk = {1.0: "o", 1.5: "s", 1.8: "^"}

# Panel A: m vs max delta (safety)
for p in PS:
    xs, ys, y2 = [], [], []
    for m in MS:
        c = cell(p, m)
        d = np.array([float(r["delta"]) for r in c])
        xs.append(m); ys.append(d.max()); y2.append(d.mean())
    ax[0].plot(xs, ys, marker=mk[p], color=colors[p], label=f"p={p} (max)")
    ax[0].plot(xs, y2, marker=mk[p], color=colors[p], ls=":", alpha=0.55, ms=4)
ax[0].axhline(0, color="k", lw=1.1)
ax[0].fill_between([-0.02, 0.42], 0, 0.20, color="#c1666b", alpha=0.07)
ax[0].text(0.40, 0.135, "infeasible\n($\\delta>0$)", ha="right", va="top", fontsize=8.5, color="#8a3b3f")
ax[0].set_xlabel("IC safety margin $m$"); ax[0].set_ylabel(r"overshoot $\delta = p^*_{\rm needed}(\hat\mu) - p$")
ax[0].set_title("A. Safety: margin removes the overshoot", fontsize=10.5)
ax[0].set_xlim(-0.02, 0.42); ax[0].legend(fontsize=8, loc="upper right"); ax[0].grid(alpha=0.25)

# Panel B: m vs welfare, with exact frontier prediction
for p in PS:
    xs, ys, es, pred = [], [], [], []
    for m in MS:
        c = cell(p, m)
        w = np.array([float(r["W_learn"]) for r in c])
        xs.append(m); ys.append(w.mean()); es.append(w.std())
        pred.append(float(c[0]["W_exact_pm"]))
    ax[1].errorbar(xs, ys, yerr=es, marker=mk[p], color=colors[p], capsize=2.5,
                   label=f"p={p} learned", lw=1.4)
    ax[1].plot(xs, pred, color=colors[p], ls="--", lw=1.0, alpha=0.8,
               label=f"p={p}  $W_{{\\rm exact}}(p-m)$")
ax[1].set_xlabel("IC safety margin $m$"); ax[1].set_ylabel("discounted raw welfare")
ax[1].set_title("B. Cost: welfare follows the exact frontier", fontsize=10.5)
ax[1].legend(fontsize=7.2, ncol=2); ax[1].grid(alpha=0.25)

# Panel C: prediction residual
for p in PS:
    xs, ys, es = [], [], []
    for m in MS:
        c = cell(p, m)
        r_ = np.array([float(x["W_learn"]) - float(x["W_exact_pm"]) for x in c])
        xs.append(m); ys.append(r_.mean()); es.append(r_.std())
    ax[2].errorbar(xs, ys, yerr=es, marker=mk[p], color=colors[p], capsize=2.5, lw=1.4, label=f"p={p}")
ax[2].axhline(0, color="k", lw=1.1)
ax[2].set_ylim(-0.25, 0.25)
ax[2].set_xlabel("IC safety margin $m$")
ax[2].set_ylabel(r"$W_{\rm learned}(p,m) - W_{\rm exact}(p-m)$")
ax[2].set_title("C. No extra learning penalty", fontsize=10.5)
ax[2].legend(fontsize=8); ax[2].grid(alpha=0.25)

fig.tight_layout()
fig.savefig("/mnt/user-data/outputs/margin_figure.png", dpi=190)
fig.savefig("/mnt/user-data/outputs/margin_figure.pdf")
print("figure written")

# ---- tables ----
print("\n=== TABLE 1: audit false negatives (delta > 0 but learned audit finds nothing) ===")
print(f"{'p':>4} {'m':>5} | {'delta>0':>8} {'DG>0':>6} {'false neg':>10} | {'max delta':>9} {'max DG':>7}")
tot_fn = tot_viol = 0
for p in PS:
    for m in MS:
        c = cell(p, m)
        dv = np.array([float(r["delta"]) for r in c])
        dg = np.array([float(r["DG_max"]) for r in c])
        nv = int((dv > 1e-9).sum()); nd = int((dg > 1e-6).sum())
        fn = int(((dv > 1e-9) & (dg <= 1e-6)).sum())
        tot_fn += fn; tot_viol += nv
        print(f"{p:>4.1f} {m:>5.2f} | {nv:>7}/8 {nd:>5}/8 {fn:>9}/8 | {dv.max():>+9.4f} {dg.max():>+7.3f}")
print(f"\noverall: {tot_viol} exact violations, of which {tot_fn} invisible to the learned audit "
      f"({100*tot_fn/max(tot_viol,1):.0f}% false-negative rate)")

print("\n=== TABLE 2: margin sufficiency ===")
print(f"{'p':>4} | " + " ".join(f"m={m:<5.2f}" for m in MS))
for p in PS:
    line = f"{p:>4.1f} | "
    for m in MS:
        c = cell(p, m)
        dv = np.array([float(r["delta"]) for r in c])
        line += f"{int((dv<=1e-9).sum())}/8    "
    print(line + "   (seeds with delta<=0)")
