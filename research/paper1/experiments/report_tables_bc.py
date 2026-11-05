"""Tables and a figure for Experiments B and C, from saved results only."""
import json, pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
R = pathlib.Path(__file__).resolve().parents[1]
B = json.load(open(R / "results/exp_b_merged.json"))
C = json.load(open(R / "results/exp_c.json"))
pc = lambda v, h: "—" if v is None else f"{(v / h - 1) * 100:+.3f}%"
lines = ["| 環境 | k/N | cap_hand | 実現可能・執行制約つき [達成値, 上界] | 緩和の格子値（cap） | 拘束する群 | MC の z | 実現可能・制約なし [達成値, 上界] | 緩和の格子値（∞） |",
         "|---|---|---|---|---|---|---|---|---|"]
for e in B["envs"]:
    h = e["hand"]["W"]
    L = {l["level"]: l for l in e["levels"]}
    c, i = L["cap_hand"], L["inf"]
    lbc = max(c["L_F_grid"], c["bnb_F"]["lb"]); lbi = max(i["L_F_grid"], i["bnb_F"]["lb"])
    lines.append(f"| {e['env']} | {e['kN']:.3f} | {e['cap']:.4f} | [{pc(lbc, h)}, {pc(c['bnb_F']['ub'], h)}] | {pc(c['U_R_grid'], h)} | "
                 f"{c['binding']['group']} | {c['mc_z']:+.2f} | [{pc(lbi, h)}, {pc(i['bnb_F']['ub'], h)}] | {pc(i['U_R_grid'], h)} |")
open(R / "results/table_exp_b.md", "w").write("\n".join(lines) + "\n")
# Exp C
lines = ["| 環境 | UNI W/p* | 属性のみ | y のみ | 属性と y | Generic DS | 診断つき DS | HC1 | HC2 |", "|---|---|---|---|---|---|---|---|---|"]
hc1 = hc2 = 0; hc1v = hc2v = 0
for r in C["rows"]:
    u = r["UNI"]; a = r["attr_only"]["inf"]; y = r["y_only"]["inf"]; ay = r["attr_y"]["inf"]
    g, dg = r["generic"], r["diagnosis"]
    h1 = (y["W"] - a["W"]) > (a["W"] - u["W"]); h2 = y["p"] > a["p"]
    hc1 += h1; hc2 += h2
    if r["env"] in [e["env"] for e in B["envs"][:8]]:
        hc1v += h1; hc2v += h2
    f = lambda x: f"{x['W']:.4f} / {x['p']:.4f}"
    lines.append(f"| {r['env']} | {f(u)} | {f(a)} | {f(y)} | {f(ay)} | {f(g)}{'' if g['within_cap'] else ' ✗'} | {f(dg)}{'' if dg['within_cap'] else ' ✗'} | {'○' if h1 else '×'} | {'○' if h2 else '×'} |")
lines.append(f"\nHC1 holds in {hc1v}/8 validation and {hc1}/16 overall; HC2 in {hc2v}/8 validation and {hc2}/16 overall. ✗ = p* above cap_hand.")
open(R / "results/table_exp_c.md", "w").write("\n".join(lines) + "\n")
# frontier figure for four environments
fig, axs = plt.subplots(1, 4, figsize=(16, 3.6))
for ax, name in zip(axs, ["N=10 k=6 d=0.05", "N=14 k=9 d=0.05", "N=14 k=10 d=0.05", "N=30 k=21 d=0.05"]):
    e = [x for x in B["envs"] if x["env"] == name][0]
    h = e["hand"]["W"]
    lv = sorted([l for l in e["levels"] if np.isfinite(l["pbar"])], key=lambda l: l["pbar"])
    P = [l["pbar"] for l in lv]
    ax.plot(P, [(l["U_R_grid"] / h - 1) * 100 for l in lv], "k--", label="relaxed R (grid)")
    ax.plot(P, [(l["bnb_F"]["ub"] / h - 1) * 100 for l in lv], "b:", label="certified upper bound over F'")
    ax.plot(P, [(max(l["L_F_grid"], l["bnb_F"]["lb"]) / h - 1) * 100 for l in lv], "bo-", ms=3, label="realizable (LP-checked, constructed)")
    ax.axvline(e["cap"], color="r", lw=0.8)
    ax.set_title(f"{name}  (k/N={e['kN']:.2f})", fontsize=9); ax.set_xlabel("enforcement level p̄"); ax.grid(alpha=.3)
axs[0].set_ylabel("W vs hand design (%)"); axs[0].legend(fontsize=7)
(R / "figures").mkdir(exist_ok=True)
plt.tight_layout(); plt.savefig(R / "figures/exp_b_frontier.png", dpi=150)
print(open(R / "results/table_exp_b.md").read()); print(open(R / "results/table_exp_c.md").read())
