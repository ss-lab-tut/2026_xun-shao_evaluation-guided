import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import binom
import synthesis as S, four_arm as F, structured as ST

def arm_IND_prob(N, prob):
    rec_dist = [0.0, prob]
    cm = {}
    for z in range(2):
        for rec in (S.HOLD, S.SELL):
            if z == 1:
                cm[(z, rec)] = binom.pmf(np.arange(N), N-1, prob)
            else:
                d0 = np.zeros(N); d0[0] = 1.0; cm[(z, rec)] = d0
    ev, w = F.stationary_and_values(N, None, rec_dist, cm)
    return N*ev, w

data = {}
for N in (8, 16):
    ks = list(range(1, N))
    fix = [F.arm_A(N, k) for k in ks]
    uni = [F.arm_C(N, k) for k in ks]
    rot = [F.arm_D(N, k) for k in ks]
    probs = np.arange(0.06, 0.95, 0.02)
    ind = [arm_IND_prob(N, float(p)) for p in probs]
    data[N] = dict(ks=ks, fix=fix, uni=uni, rot=rot, probs=probs, ind=ind)
    print(f"N={N} computed")

fig, axes = plt.subplots(2, 2, figsize=(9.2, 5.6), sharex="col",
                         gridspec_kw=dict(height_ratios=[1.15, 1.0], hspace=0.08, wspace=0.16))
col = dict(FIX="#8a8a8a", IND="#1b4965", UNI="#b3452c", ROT="#3d8361")
mk  = dict(FIX="s", UNI="o", ROT="^")

for j, N in enumerate((8, 16)):
    d = data[N]
    ks = np.array(d["ks"], float)
    xI = d["probs"]*N
    WI = np.array([w for w, p in d["ind"]]); PI_ = np.array([p for w, p in d["ind"]])
    for row, key in ((0, 0), (1, 1)):
        ax = axes[row, j]
        vals = {a: np.array([v[key] for v in d[a.lower()]]) for a in ("FIX", "UNI", "ROT")}
        ax.plot(xI, (WI if key == 0 else PI_), color=col["IND"], lw=1.6, label="IND (continuous $q$)")
        for a in ("FIX", "ROT", "UNI"):
            y = vals[a]
            ax.plot(ks, y, mk[a], color=col[a], ms=4.5, ls=":", lw=0.8, label=a)
        # family bests (W panel): stars
        if key == 0:
            for a in ("FIX", "ROT", "UNI"):
                y = vals[a]; i = int(np.argmax(y))
                ax.plot(ks[i], y[i], "*", color=col[a], ms=13, mec="k", mew=0.4, zorder=5)
            iB = int(np.argmax(WI))
            ax.plot(xI[iB], WI[iB], "*", color=col["IND"], ms=13, mec="k", mew=0.4, zorder=5)
        ax.grid(alpha=0.25, lw=0.5)
    axes[0, j].set_title(f"$N={N}$", fontsize=11)
    axes[1, j].set_xlabel("expected concentration  $k = Nq$  (sellers in high-price regime)")
    # annotate the Lemma-2 coincidence at k=N/2
    kk = N//2
    yv = data[N]["uni"][kk-1][0]
    axes[0, j].annotate("UNI $\\equiv$ ROT\n(Lemma 2)", xy=(kk, yv), xytext=(kk-0.5, yv-0.55),
                        fontsize=7.5, ha="right",
                        arrowprops=dict(arrowstyle="-", lw=0.6, color="0.3"))
axes[0, 0].set_ylabel("welfare  $\\overline{W}$  (per period)")
axes[1, 0].set_ylabel("required penalty  $p^{*}$")
handles, labels = axes[0, 0].get_legend_handles_labels()
order = [labels.index(x) for x in ("FIX", "IND (continuous $q$)", "UNI", "ROT")]
axes[0, 1].legend([handles[i] for i in order], [labels[i] for i in order],
                  fontsize=8, loc="lower center", framealpha=0.9)
for j in range(2):
    axes[1, j].invert_yaxis()   # lower p* is better: keep "up = better" in both panels
    axes[1, j].text(0.02, 0.06, "$\\uparrow$ better (smaller $p^{*}$)",
                    transform=axes[1, j].transAxes, fontsize=7.5, color="0.35")
fig.align_ylabels(axes[:, 0])
fig.savefig("/mnt/user-data/outputs/F2_dominance.png", dpi=200, bbox_inches="tight")
fig.savefig("/mnt/user-data/outputs/F2_dominance.pdf", bbox_inches="tight")
print("saved")
