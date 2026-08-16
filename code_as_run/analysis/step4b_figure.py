"""step4b(a) — (W, p*) フロンティア上での各方式の位置

公開情報クラスの厳密パレート境界（step4a-2 で算出）の上に、
UNI / 手設計代表 / generic DL / diagnosis-informed DL / U / U_c / δ_p の上限を重ねる。

注: 本図は step4b の中間確認用でラベルは英字。spec §8 の最終図は
Noto Sans CJK JP を前提としており、このマシンには未導入（step8 で導入する）。
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

d4a2 = json.load(open("results_step4a2.json"))
d4b = json.load(open("results_step4b.json"))

fig, axes = plt.subplots(2, 4, figsize=(19, 8.4))
for ax, r2, rb in zip(axes.ravel(), d4a2, d4b):
    e = r2["env"]
    front = sorted(r2["front"], key=lambda x: x[2])
    fp = [f[2] for f in front]
    fw = [f[1] for f in front]
    ax.plot(fp, fw, "-", color="0.35", lw=1.8,
            label="exact Pareto frontier (public class)")
    ax.axvline(r2["cap"], color="crimson", ls="--", lw=1.3,
               label=r"$\delta_p$ cap")
    ax.axhline(rb["W_hd"] * 1.03, color="seagreen", ls=":", lw=1.3,
               label=r"hand-design $+\delta_W$ (3%)")

    pts = [("UNI", r2["W_uni"], None, "o", "tab:gray"),
           ("hand-design", rb["W_hd"], rb["p_hd"], "s", "tab:blue"),
           ("generic DL", rb["generic"]["W"], rb["generic"]["p"], "^", "tab:orange"),
           ("diagnosis DL", rb["diagnosis"]["W"], rb["diagnosis"]["p"], "D", "tab:red"),
           ("$U_c$ (certified ceiling)", rb["W_c"], None, "*", "tab:green"),
           ("$U$ (welfare ceiling)", rb["W_u"], rb["p_u"], "P", "tab:purple")]
    for nm, W, p, mk, col in pts:
        if p is None:
            p = r2["cap"] if nm.startswith("$U_c$") else None
        if p is None:
            continue
        ax.plot([p], [W], mk, color=col, ms=11, mec="k", mew=0.6, label=nm)

    ax.set_title(f"N={e['N']}, k={e['k']}, $\\Delta$={e['delta']:.2f}"
                 f"  (k/N={e['k']/e['N']:.2f})", fontsize=10)
    ax.set_xlabel("$p^*$  (minimum enforcement penalty)")
    ax.set_ylabel("$W$  (exact welfare)")
    ax.grid(alpha=0.25)

h, l = axes[0, 0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=5, frameon=False, fontsize=10.5)
fig.suptitle("Public-information mechanism class: welfare-enforcement frontier "
             "(validation environments)", fontsize=13)
fig.tight_layout(rect=[0, 0.075, 1, 0.96])
fig.savefig("fig_step4b_frontier.png", dpi=150)
print("-> fig_step4b_frontier.png")

# 数値サマリ
print("\n各方式のフロンティア上の位置（手設計代表を基準）")
print(f"{'環境':<20}{'方式':<16}{'ΔW%':>9}{'Δp*':>10}{'δ_p':>6}")
for r2, rb in zip(d4a2, d4b):
    e = r2["env"]
    tag = f"N={e['N']} k={e['k']} Δ={e['delta']:.2f}"
    for nm, W, p in (("generic DL", rb["generic"]["W"], rb["generic"]["p"]),
                     ("diagnosis DL", rb["diagnosis"]["W"], rb["diagnosis"]["p"]),
                     ("U (ceiling)", rb["W_u"], rb["p_u"])):
        ok = "OK" if p <= r2["cap"] + 1e-12 else "超過"
        print(f"{tag:<20}{nm:<16}{(W/rb['W_hd']-1)*100:>+8.3f}%{p-rb['p_hd']:>+10.5f}{ok:>6}")
        tag = ""
