"""Is the effect of the diagnosis an inductive bias, or just insufficient training?

The main experiment uses seed 10 and a fixed budget, as specified. The generic variant came
out below the hand-designed representative, and claiming an effect of the diagnosis would
overstate the case unless we can tell whether that gap comes from the missing inductive bias
or simply from too little training.

This sweeps both variants over a grid of seeds and training budgets to check whether the
generic variant catches up given more training, and whether the gap is robust across seeds.

Validation environments only; the test set is not touched.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import json

import numpy as np

import deepsets as D
import environments as ES
import paths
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
    Uu = np.array([r["W_u"] for r in refs])
    caps = np.array([r["cap"] for r in refs])

    print("=" * 104)
    print("Robustness over seeds and training budgets (validation, exact hard top-k)")
    print("  columns: mean dW% against the hand design / % of U reached / envs over delta_p")
    print("=" * 104)
    print(f"  {'steps':>6} {'seed':>5} | {'generic':>28} | {'diagnosis':>28} | {'diag-gen':>9}")
    print(f"  {'':>6} {'':>5} | {'dW%':>8}{'%of U':>10}{'over':>8} | "
          f"{'dW%':>8}{'%of U':>10}{'over':>8} | {'dW%':>9}")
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
    print("Summary")
    print("=" * 104)
    for steps in STEP_BUDGETS:
        gs = [table[(steps, s)]["generic"]["dW"] for s in SEEDS]
        ds = [table[(steps, s)]["diagnosis"]["dW"] for s in SEEDS]
        gr = [table[(steps, s)]["generic"]["reach"] for s in SEEDS]
        dr = [table[(steps, s)]["diagnosis"]["reach"] for s in SEEDS]
        print(f"  steps={steps}:")
        print(f"    generic   mean dW% {np.mean(gs):+.3f} (range {min(gs):+.3f}..{max(gs):+.3f})"
              f"   mean % of U {np.mean(gr):.2f}")
        print(f"    diagnosis mean dW% {np.mean(ds):+.3f} (range {min(ds):+.3f}..{max(ds):+.3f})"
              f"   mean % of U {np.mean(dr):.2f}")
        print(f"    effect of the diagnosis (diag - gen): mean "
              f"{np.mean(ds)-np.mean(gs):+.3f} points"
              f"   smallest over seeds {min(d-g for d, g in zip(ds, gs)):+.3f}")
    print("\n  Environments over delta_p, both variants, all seeds and budgets:")
    for variant in ("generic", "diagnosis"):
        tot = sum(table[(st, s)][variant]["nviol"] for st in STEP_BUDGETS for s in SEEDS)
        n = len(STEP_BUDGETS) * len(SEEDS) * len(val_envs)
        print(f"    {variant:<10}: {tot}/{n} environment-runs")

    with open(paths.RESULTS / "07_robustness.json", "w") as f:
        json.dump({f"{st}_{sd}": v for (st, sd), v in table.items()}, f, indent=1)
    print("\n-> 07_robustness.json")


if __name__ == "__main__":
    main()
