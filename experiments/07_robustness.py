"""step4b 頑健性 — 「診断の効果」が帰納バイアスか最適化不足かを切り分ける

主実験は spec 通り seed=10・固定学習量。しかし generic が手設計代表を下回ったため、
その差が (i) 帰納バイアスの欠如による**表現/最適化の困難さ**なのか、
(ii) 単に学習量が足りないだけなのか を区別しないと「診断の効果」を過大に主張しうる。

そこで seed x 学習量の格子で両変種を回し、
  - 学習量を増やしても generic が追いつかないか
  - seed 間のばらつきに対して差が頑健か
を確認する。validation のみ。test 非開封。
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import json

import paths
import numpy as np
import torch

import environments as ES
import deepsets as D
import training as R

SEEDS = [0, 1, 2, 3, 4, 10]
STEP_BUDGETS = [400, 1600]


def run(variant, seed, steps, train_envs, val_envs, refs):
    R.SEED = seed
    R.STEPS = steps
    net, _ = R.train(variant, train_envs, val_envs, refs, verbose=False)
    rows = R.evaluate(net, val_envs, refs)
    return rows


def main():
    refs = json.load(open(paths.RESULTS / "04_certified_ceiling.json"))
    val_envs = [D.make_env(e["N"], e["k"], e["delta"], e["delta_y"], e["pz"])
                for e in ES.validation_envs()]
    train_envs = [D.make_env(e["N"], e["k"], e["delta"], e["delta_y"], e["pz"])
                  for e in ES.train_envs()]
    hd = np.array([r["W_hd"] for r in refs])
    Uc = np.array([r["W_c"] for r in refs])
    Uu = np.array([r["W_u"] for r in refs])
    caps = np.array([r["cap"] for r in refs])

    print("=" * 104)
    print("step4b 頑健性: seed x 学習量（validation、hard top-k で厳密評価）")
    print("  数値は「手設計代表比の平均 ΔW%」/「U 到達率%」/「δ_p 超過環境数」")
    print("=" * 104)
    print(f"  {'steps':>6} {'seed':>5} | {'generic':>28} | {'diagnosis':>28} | {'diag-gen':>9}")
    print(f"  {'':>6} {'':>5} | {'ΔW%':>8}{'U到達%':>10}{'δp超':>8} | "
          f"{'ΔW%':>8}{'U到達%':>10}{'δp超':>8} | {'ΔW%':>9}")
    table = {}
    for steps in STEP_BUDGETS:
        for seed in SEEDS:
            cell = {}
            for variant in ("generic", "diagnosis"):
                rows = run(variant, seed, steps, train_envs, val_envs, refs)
                W = np.array([r["W"] for r in rows])
                p = np.array([r["p"] for r in rows])
                cell[variant] = dict(
                    dW=float(np.mean((W / hd - 1) * 100)),
                    reach=float(np.mean(W / Uu * 100)),
                    nviol=int((p > caps + 1e-12).sum()),
                    W=W.tolist(), p=p.tolist())
            g, d = cell["generic"], cell["diagnosis"]
            table[(steps, seed)] = cell
            print(f"  {steps:>6} {seed:>5} | {g['dW']:>+8.3f}{g['reach']:>10.2f}"
                  f"{g['nviol']:>8} | {d['dW']:>+8.3f}{d['reach']:>10.2f}{d['nviol']:>8} | "
                  f"{d['dW']-g['dW']:>+9.3f}")

    print("\n" + "=" * 104)
    print("集計")
    print("=" * 104)
    for steps in STEP_BUDGETS:
        gs = [table[(steps, s)]["generic"]["dW"] for s in SEEDS]
        ds = [table[(steps, s)]["diagnosis"]["dW"] for s in SEEDS]
        gr = [table[(steps, s)]["generic"]["reach"] for s in SEEDS]
        dr = [table[(steps, s)]["diagnosis"]["reach"] for s in SEEDS]
        print(f"  steps={steps}:")
        print(f"    generic   ΔW% 平均 {np.mean(gs):+.3f} (範囲 {min(gs):+.3f}..{max(gs):+.3f})"
              f"   U 到達率 平均 {np.mean(gr):.2f}%")
        print(f"    diagnosis ΔW% 平均 {np.mean(ds):+.3f} (範囲 {min(ds):+.3f}..{max(ds):+.3f})"
              f"   U 到達率 平均 {np.mean(dr):.2f}%")
        print(f"    診断の効果 (diag - gen) 平均 {np.mean(ds)-np.mean(gs):+.3f} ポイント"
              f"   seed 別の最小 {min(d-g for d, g in zip(ds, gs)):+.3f}")
    print(f"\n  δ_p 超過（両変種・全 seed・全学習量）:")
    for variant in ("generic", "diagnosis"):
        tot = sum(table[(st, s)][variant]["nviol"] for st in STEP_BUDGETS for s in SEEDS)
        n = len(STEP_BUDGETS) * len(SEEDS) * len(val_envs)
        print(f"    {variant:<10}: {tot}/{n} 環境-実行")

    with open(paths.RESULTS / "07_robustness.json", "w") as f:
        json.dump({f"{st}_{sd}": v for (st, sd), v in table.items()}, f, indent=1)
    print("\n-> 07_robustness.json")


if __name__ == "__main__":
    main()
