"""Training of the two Deep Sets variants (generic and diagnosis-informed).

Following the frozen specification:

* training uses the training environments only and model selection the validation
  environments only; the test set stays sealed;
* the teacher is exact welfare, computed by the differentiable evaluator in ``deepsets``,
  which agrees with the numpy evaluator to 8.9e-16;
* training uses a soft top-k, evaluation a hard top-k with the type-count realizations
  fully enumerated, so the evaluated policies carry no sampling error;
* the learning seed is 10;
* the two variants have identical depth, width and parameter count (17,217) and differ only
  in which public features enter phi and which aggregate scalar enters rho.

Guard: if the four-dimensional reduction holds, no policy can exceed the unconstrained
class ceiling U. A policy that does would be a counterexample to the reduction, and the
caller stops and reports rather than continuing.
"""
import time

import numpy as np
import torch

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
    """Exact evaluation with a hard top-k, paired with the reference values."""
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
        print(f"    [{variant}] trained in {time.time()-t0:.0f}s, "
              f"best validation W/N = {best[0]:.6f}")
    return net, hist
