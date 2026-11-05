"""チュートリアル用の図を作る。release/ のコードと保存済みのモデルだけを使う（新しい実験はしない）。

  battery_states.png   電池の状態遷移（充電済み / 空）
  tradeoff_lines.png   属性のみ・y のみの方式を動かしたときの (p*, W)。N=14, k=9, Δ=0.05

実行：  python docs/tutorials/figures/make_tutorial_figures.py
"""
import pathlib
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "release" / "src"))
import design_class as DC  # noqa: E402
import environments as E  # noqa: E402
import evaluator as H  # noqa: E402

C1, C2, C3, C4 = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"
for fam in ("Hiragino Sans", "Hiragino Kaku Gothic ProN", "YuGothic", "Noto Sans CJK JP"):
    if any(fam == f.name for f in matplotlib.font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = fam
        break
plt.rcParams.update({"font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.grid": True,
                     "grid.color": GRID, "axes.axisbelow": True, "axes.spines.top": False,
                     "axes.spines.right": False})


def battery_states():
    fig, ax = plt.subplots(figsize=(6.8, 2.6))
    ax.set_axis_off()
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4)
    for x, label in ((1.2, "充電済み\nx = 1"), (6.8, "空\nx = 0")):
        ax.add_patch(FancyBboxPatch((x, 1.4), 2.0, 1.2, boxstyle="round,pad=0.1",
                                    fc="#eef4fc", ec=C1, lw=1.5))
        ax.text(x + 1.0, 2.0, label, ha="center", va="center", fontsize=11, color=INK)

    def arrow(p, q, rad, text, tx, ty, col):
        ax.add_patch(FancyArrowPatch(p, q, connectionstyle=f"arc3,rad={rad}",
                                     arrowstyle="-|>", mutation_scale=14, lw=1.4, color=col))
        ax.text(tx, ty, text, ha="center", va="center", fontsize=9.5, color=INK)

    arrow((3.35, 2.4), (6.65, 2.4), -0.35, "SELL（売ると空になる）", 5.0, 3.45, C2)
    arrow((6.65, 1.6), (3.35, 1.6), -0.35, "HOLD かつ 発電 y = 1（充電される）", 5.0, 0.55, C3)
    ax.text(0.15, 2.0, "HOLD\nなら\nそのまま", ha="center", va="center", fontsize=8.5, color=MUTED)
    ax.text(9.85, 2.0, "SELL、または\nHOLD で y = 0\nなら空のまま", ha="center", va="center",
            fontsize=8.5, color=MUTED)
    fig.tight_layout()
    fig.savefig(HERE / "battery_states.png", dpi=200)
    plt.close(fig)


def tradeoff_lines():
    N, k, delta, delta_y = 14, 9, 0.05, 0.025
    degr, py, group = E.attributes(N, delta, delta_y)
    nL = nH = N // 2
    W_uni, p_uni = DC.welfare_from_pi(N, k, nL, nH, degr, py, np.full(4, k / N))

    def rel(W):
        return (W / W_uni - 1) * 100

    # 属性のみ：π_L = q（y によらない）、π_H は E[C] = k から決まる
    qs = np.linspace(max(0, (k - nH) / nL), min(1, k / nL), 120)
    A = [DC.welfare_from_pi(N, k, nL, nH, degr, py, np.array([q, q, (k - nL * q) / nH,
                                                             (k - nL * q) / nH])) for q in qs]
    # y のみ：y = 1 の確率 v（群によらない）、y = 0 の確率 u は E[C] = k から決まる
    vs = np.linspace(2 / 7, 1, 160)
    Y = [DC.welfare_from_pi(N, k, nL, nH, degr, py, np.array([(9 - 7 * v) / 7, v, (9 - 7 * v) / 7, v]))
         for v in vs]
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    ax.plot([p - p_uni for _, p in A], [rel(w) for w, _ in A], color=C2, lw=2,
            label="属性だけで差をつける方式")
    v_best = 0.304   # Experiment C（LP）で確認した、実現できる最大の点。これより v が小さい区間は実現できない
    ok = vs >= v_best
    ax.plot([p - p_uni for (_, p), o in zip(Y, ok) if o], [rel(w) for (w, _), o in zip(Y, ok) if o],
            color=C1, lw=2, label="発電 y だけで差をつける方式")
    ax.plot([p - p_uni for (_, p), o in zip(Y, ok) if not o], [rel(w) for (w, _), o in zip(Y, ok) if not o],
            color=C1, lw=2, ls=":", label="同上・実現できない区間（緩和問題の解）")
    Wr, pr = Y[0]
    ax.plot([pr - p_uni], [rel(Wr)], "o", color="white", ms=7, mec=C1, mew=1.5)
    ax.annotate("緩和問題の最大（実現できない）", (pr - p_uni, rel(Wr)), xytext=(-0.12, 3.3),
                fontsize=9, arrowprops=dict(arrowstyle="-", color=MUTED))
    Wb, pb = DC.welfare_from_pi(N, k, nL, nH, degr, py,
                                np.array([(9 - 7 * v_best) / 7, v_best, (9 - 7 * v_best) / 7, v_best]))
    ax.plot([pb - p_uni], [rel(Wb)], "o", color=C1, ms=8, mec="white", mew=1.2)
    ax.annotate("実現できる最大の点", (pb - p_uni, rel(Wb)),
                xytext=(0.13, 2.4), fontsize=9, arrowprops=dict(arrowstyle="-", color=MUTED))
    ax.plot([0], [0], "^", color=MUTED, ms=8, mec="white", mew=1.2)
    ax.annotate("UNI（全員同じ確率）", (0, 0), xytext=(0.04, 1.0), fontsize=9,
                arrowprops=dict(arrowstyle="-", color=MUTED))
    ax.axhline(0, color=MUTED, lw=0.6)
    ax.axvline(0, color=MUTED, lw=0.6)
    ax.set_xlabel("必要な罰金 p* の UNI との差")
    ax.set_ylabel("社会厚生 W の UNI との差（%）")
    ax.legend(loc="lower right", frameon=False)
    fig.tight_layout()
    fig.savefig(HERE / "tradeoff_lines.png", dpi=200)
    plt.close(fig)
    print("UNI", W_uni, p_uni, "y-best", Wb, pb)


if __name__ == "__main__":
    battery_states()
    tradeoff_lines()
    print("written to", HERE)
