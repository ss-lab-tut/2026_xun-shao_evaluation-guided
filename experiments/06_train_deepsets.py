"""Train the generic and diagnosis-informed Deep Sets variants (seed 10)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import json

import numpy as np
import torch

import deepsets as D
import environments as ES
import paths
from training import BATCH, GUARD_TOL, LR, SEED, STEPS, T0, T1, evaluate, train


def main():
    ref4a2 = json.load(open(paths.RESULTS / "04_certified_ceiling.json"))
    val_envs = [D.make_env(e["N"], e["k"], e["delta"], e["delta_y"], e["pz"])
                for e in ES.validation_envs()]
    train_envs = [D.make_env(e["N"], e["k"], e["delta"], e["delta_y"], e["pz"])
                  for e in ES.train_envs()]
    print("=" * 104)
    print("step4b — Deep Sets 二変種の学習（train 36 環境）と validation 評価（8 環境）")
    print(f"  seed={SEED}, steps={STEPS}, batch={BATCH}, lr={LR}, "
          f"温度 {T0}→{T1}, hidden={D.HID}")
    for v in ("generic", "diagnosis"):
        n = sum(p.numel() for p in D.DeepSets(v).parameters())
        print(f"  {v:<10} パラメータ数 = {n}")
    print("=" * 104)

    nets = {}
    for variant in ("generic", "diagnosis"):
        print(f"\n  --- {variant} Deep Sets ---")
        nets[variant], _ = train(variant, train_envs, val_envs, ref4a2)

    print("\n" + "=" * 104)
    print("validation 成績（hard top-k、厳密評価）")
    print("=" * 104)
    print(f"  {'環境':<18}{'UNI':>8}{'手設計':>8}{'generic':>9}{'diagnosis':>10}"
          f"{'U_c':>8}{'U':>8}{'FB':>8}")
    res = {}
    for variant in ("generic", "diagnosis"):
        res[variant] = evaluate(nets[variant], val_envs, ref4a2)

    guard_fail = []
    for i, ref in enumerate(ref4a2):
        e = val_envs[i]
        g, dg = res["generic"][i], res["diagnosis"][i]
        tag = f"N={e['N']} k={e['k']} Δ={e['delta']:.2f}"
        print(f"  {tag:<18}{ref['W_uni']:>8.4f}{ref['W_hd']:>8.4f}"
              f"{g['W']:>9.4f}{dg['W']:>10.4f}{ref['W_c']:>8.4f}"
              f"{ref['W_u']:>8.4f}{ref['fb']:>8.4f}")
        for nm, r in (("generic", g), ("diagnosis", dg)):
            if r["W"] > ref["W_u"] + GUARD_TOL:
                guard_fail.append((tag, nm, r["W"], ref["W_u"]))

    if guard_fail:
        print("\n  *** 安全弁作動: DL の W が無制約上限 U を超えた ***")
        for tag, nm, w, u in guard_fail:
            print(f"    {tag} {nm}: W={w:.8f} > U={u:.8f}")
        print("    → 4 次元縮約の反例。以降に進まず報告する。")
        return

    worst = max(max(r["W"] - ref["W_u"] for r, ref in zip(res[v], ref4a2))
                for v in res)
    print(f"\n  guard: W <= U held for all 16 cases (2 variants x 8 envs); "
          f"largest excess {worst:.2e}")

    print("\n  p*（認証指標）と δ_p 判定")
    print(f"  {'環境':<18}{'手設計p*':>9}{'cap':>8}{'generic':>9}{'判定':>6}"
          f"{'diagnosis':>10}{'判定':>6}{'U p*':>8}")
    for i, ref in enumerate(ref4a2):
        e = val_envs[i]
        g, dg = res["generic"][i], res["diagnosis"][i]
        okg = "OK" if g["p"] <= ref["cap"] + 1e-12 else "超過"
        okd = "OK" if dg["p"] <= ref["cap"] + 1e-12 else "超過"
        tag = f"N={e['N']} k={e['k']} Δ={e['delta']:.2f}"
        print(f"  {tag:<18}{ref['p_hd']:>9.4f}{ref['cap']:>8.4f}"
              f"{g['p']:>9.4f}{okg:>6}{dg['p']:>10.4f}{okd:>6}{ref['p_u']:>8.4f}")

    print("\n" + "=" * 104)
    print("(b) 診断の効果の分離: generic vs diagnosis-informed")
    print("=" * 104)
    dif = [(res["diagnosis"][i]["W"] / res["generic"][i]["W"] - 1) * 100
           for i in range(len(val_envs))]
    ghd = [(res["generic"][i]["W"] / ref4a2[i]["W_hd"] - 1) * 100
           for i in range(len(val_envs))]
    dhd = [(res["diagnosis"][i]["W"] / ref4a2[i]["W_hd"] - 1) * 100
           for i in range(len(val_envs))]
    print(f"  diagnosis vs generic     : 平均 {np.mean(dif):+.4f}%  "
          f"最大 {np.max(dif):+.4f}%  最小 {np.min(dif):+.4f}%")
    print(f"  generic   vs 手設計代表  : 平均 {np.mean(ghd):+.4f}%  最大 {np.max(ghd):+.4f}%")
    print(f"  diagnosis vs 手設計代表  : 平均 {np.mean(dhd):+.4f}%  最大 {np.max(dhd):+.4f}%")
    print("\n  δ_W=3% 判定（spec §3 勝利条件 #1）:")
    print(f"    diagnosis が手設計代表を 3% 超: "
          f"{sum(1 for x in dhd if x >= 3)}/{len(dhd)} 環境")
    print(f"    diagnosis が generic を 3% 超  : "
          f"{sum(1 for x in dif if x >= 3)}/{len(dif)} 環境")
    nviol = sum(1 for i in range(len(val_envs))
                if res["diagnosis"][i]["p"] > ref4a2[i]["cap"] + 1e-12)
    print(f"  δ_p 判定（勝利条件 #2）: diagnosis が cap 超過 {nviol}/{len(val_envs)} 環境")

    print("\n  学習された π（型別選択確率）:")
    for i, ref in enumerate(ref4a2):
        e = val_envs[i]
        g, dg = res["generic"][i], res["diagnosis"][i]
        print(f"    N={e['N']} k={e['k']} Δ={e['delta']:.2f}")
        print(f"      generic   π=({g['pi'][0]:.4f},{g['pi'][1]:.4f},"
              f"{g['pi'][2]:.4f},{g['pi'][3]:.4f})")
        print(f"      diagnosis π=({dg['pi'][0]:.4f},{dg['pi'][1]:.4f},"
              f"{dg['pi'][2]:.4f},{dg['pi'][3]:.4f})")
        print(f"      上限 U    π=({ref['pi_u'][0]:.4f},{ref['pi_u'][1]:.4f},"
              f"{ref['pi_u'][2]:.4f},{ref['pi_u'][3]:.4f})")

    out = []
    for i, ref in enumerate(ref4a2):
        e = val_envs[i]
        out.append(dict(N=e["N"], k=e["k"], delta=e["delta"], delta_y=e["delta_y"],
                        W_uni=ref["W_uni"], W_hd=ref["W_hd"], p_hd=ref["p_hd"],
                        cap=ref["cap"], W_c=ref["W_c"], W_u=ref["W_u"],
                        p_u=ref["p_u"], fb=ref["fb"],
                        generic=dict(W=res["generic"][i]["W"], p=res["generic"][i]["p"],
                                     pi=res["generic"][i]["pi"].tolist()),
                        diagnosis=dict(W=res["diagnosis"][i]["W"], p=res["diagnosis"][i]["p"],
                                       pi=res["diagnosis"][i]["pi"].tolist())))
    with open(paths.RESULTS / "06_deepsets.json", "w") as f:
        json.dump(out, f, indent=1)
    for variant in ("generic", "diagnosis"):
        torch.save(nets[variant].state_dict(), paths.ARTIFACTS / f"model_{variant}_seed{SEED}.pt")
    print("\n-> 06_deepsets.json, model_{generic,diagnosis}_seed10.pt")


if __name__ == "__main__":
    main()
