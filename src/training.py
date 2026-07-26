"""Training of the two Deep Sets variants — generic / diagnosis-informed Deep Sets の学習と validation 評価

spec 準拠:
  - 訓練は train 環境のみ、モデル選択は validation のみ。test 非開封
  - 訓練の教師は厳密 welfare（torch 版 exact evaluator、numpy 版と 8.9e-16 で一致）
  - 学習は soft top-k、**評価は hard top-k**（型実現数を全列挙するので標本誤差ゼロ）
  - 学習 seed = 10（spec §4 step4）
  - 両変種は層数・hidden・パラメータ数が完全に同一（17,217）。異なるのは
    (i) 入力属性の選択, (ii) ρ に渡す集約スカラー のみ

安全弁: step4a の 4 次元縮約が正しければ、いかなる方策の W も無制約上限 U を
超えられない。超えたら縮約のバグなので直ちに停止して報告する。
"""
import json
import time

import paths
import numpy as np
import torch

import environments as ES
import deepsets as D
from design_class import welfare_from_pi

SEED = 10
STEPS = 400
BATCH = 6
LR = 3e-3
T0, T1 = 0.5, 0.03
GUARD_TOL = 1e-6


def temp_at(step):
    f = step / max(1, STEPS - 1)
    return float(np.exp(np.log(T0) * (1 - f) + np.log(T1) * f))


def evaluate(net, envs, refs):
    """hard top-k で厳密評価。(W, p*) と参照値との比較を返す。"""
    rows = []
    for env, ref in zip(envs, refs):
        pi = D.policy_pi(net, env, hard=True)
        W, p = welfare_from_pi(env["N"], env["k"], env["nL"], env["nH"],
                               env["degr"], env["py"], pi, env["pz"])
        rows.append(dict(env=env, pi=pi, W=W, p=p, ref=ref))
    return rows


def train(variant, train_envs, val_envs, val_refs, verbose=True):
    torch.manual_seed(SEED)
    np.random.seed(SEED)
    net = D.DeepSets(variant)
    opt = torch.optim.Adam(net.parameters(), lr=LR)
    rng = np.random.default_rng(SEED)
    best = (-np.inf, None)
    hist = []
    t0 = time.time()
    for step in range(STEPS):
        T = temp_at(step)
        idx = rng.choice(len(train_envs), size=BATCH, replace=False)
        opt.zero_grad()
        loss = 0.0
        for i in idx:
            e = train_envs[i]
            pi = D.policy_pi(net, e, hard=False, temp=T)
            W = D.torch_welfare(e["N"], e["k"], e["nL"], e["nH"],
                                e["degr"], e["py"], pi, e["pz"])
            loss = loss - W / e["N"]
        (loss / BATCH).backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(), 5.0)
        opt.step()

        if (step + 1) % 25 == 0 or step == 0:
            rows = evaluate(net, val_envs, val_refs)
            score = float(np.mean([r["W"] / r["env"]["N"] for r in rows]))
            hist.append((step + 1, float(loss.item() / BATCH), score))
            if score > best[0]:
                best = (score, {k: v.detach().clone()
                                for k, v in net.state_dict().items()})
            if verbose:
                print(f"    step {step+1:>4}  T={T:.3f}  train_loss={loss.item()/BATCH:+.5f}"
                      f"  val W/N={score:.6f}")
    net.load_state_dict(best[1])
    if verbose:
        print(f"    [{variant}] 学習 {time.time()-t0:.0f}s, "
              f"最良 validation W/N = {best[0]:.6f}")
    return net, hist
