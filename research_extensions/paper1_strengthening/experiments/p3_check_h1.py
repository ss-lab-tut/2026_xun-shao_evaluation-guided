"""Phase 3: numerical check of the assumption of Proposition 7 (the largest temptation is the charged
HOLD at z = 1, i.e. p_g = max(0, h1)) on the whole (s, a) domain of every group in the development
environments, C and D (4000 uniform points per group, seed 0). Writes results/p3_check_h1.json."""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common as C      # noqa: E402
import enf as E         # noqa: E402
from p3_compare import SETS  # noqa: E402
from p3_confirm_d import D_ENVS  # noqa: E402

envs = [e for s in ("val", "d70", "e2", "e3kN", "c") for e in SETS[s]] + [tuple(x[1:]) for x in D_ENVS]
rng = np.random.default_rng(0)
idx = [i for i, I in enumerate(E.INFOSETS) if I[0] == 1 and I[1] == 1 and I[3] == 0]
bad, tot = 0, 0
for e in envs:
    env = C.make_env(*e)
    for Gr in E.env_groups(env):
        s = rng.uniform(0.01, 0.99, 4000)
        lo, hi = np.maximum(0, Gr.p - s), np.minimum(Gr.p, 1 - s)
        a = lo + (hi - lo) * rng.uniform(0, 1, 4000)
        G = np.array([Gr.gains(si, ai) for si, ai in zip(s, a)]).reshape(4000, -1)
        bad += int((G.max(1) > G[:, idx].max(1) + 1e-12).sum())
        tot += 4000
C.dump(dict(n_envs=len(envs), n_points=tot, n_points_other_max=bad), "p3_check_h1.json")
print(len(envs), tot, bad)
