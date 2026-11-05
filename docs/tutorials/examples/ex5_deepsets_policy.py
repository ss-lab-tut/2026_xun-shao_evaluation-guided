"""例題5：保存済みの Deep Sets（seed 10）を validation 環境に当てはめ、W と p* を厳密に計算する。

学習はやり直さない。release/artifacts/model_*_seed10.pt を読むだけ。
N = 14, k = 9, Δ = 0.05 では、診断つきが W = 8.2999 / p* = 1.3772、
generic が W = 7.6664 / p* = 1.2228 になる（Experiment C の表と同じ）。
"""
import _path  # noqa: F401
import torch

import deepsets as D
import design_class as DC

N, k, delta, delta_y = 14, 9, 0.05, 0.025
env = D.make_env(N, k, delta, delta_y, None)
for variant in ("diagnosis", "generic"):
    net = D.DeepSets(variant)
    net.load_state_dict(torch.load(_path.ROOT / "release" / "artifacts" / f"model_{variant}_seed10.pt"))
    net.eval()
    with torch.no_grad():
        pi = D.policy_pi(net, env, hard=True)      # 学習した方式の四つの周辺確率
    W, p_star = DC.welfare_from_pi(N, k, N // 2, N // 2, env["degr"], env["py"], pi)
    print(f"{variant:9s} π = {[round(float(x), 3) for x in pi]}  W = {W:.4f}  p* = {p_star:.4f}")
