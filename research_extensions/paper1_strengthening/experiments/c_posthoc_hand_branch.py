"""Post-hoc diagnostic after opening C (2026-11-06): the slack rule (check A) failed in C4 and C7, the two C
environments where the frozen hand design selects its GRP branch (all E2/E3 environments selected ATTR).
Evaluates the slack S = p_L - p_H of the ATTR branch in every C environment, to see whether the
rule fails because of the branch. Not a confirmation; writes results/c_posthoc_hand_branch.json."""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common as C      # noqa: E402
import evaluator as H   # noqa: E402
from confirm_c import C_ENVS  # noqa: E402

J = C.J
pred = {r["env"]: r for r in json.load(open(C.RES / "c_structural_predictions.json"))["rows"]}
rows = []
for name, N, k, d, dy, pz in C_ENVS:
    env = C.make_env(N, k, d, dy, pz)
    degr = np.array([env.degr[0]] * env.nL + [env.degr[1]] * env.nH)
    pia = H.pi_attribute_weighted(N, k, degr, C.FROZEN["beta_star"])
    kL = int(np.clip(int(round(C.FROZEN["rho_star"] * k)), max(0, k - env.nH), min(k, env.nL)))
    out = dict(env=name, nL=env.nL, nH=env.nH, S_pred=pred[name]["S_pred"])
    for br, pi in (("ATTR", np.array([pia[0], pia[0], pia[-1], pia[-1]])),
                   ("GRP", np.array([kL / env.nL] * 2 + [(k - kL) / env.nH] * 2))):
        ev = J.evaluate(env, pi)
        gp = [C.group_state(env, g, s, a, C.cap_of(ev["p"]))["p"] for g, (s, a) in enumerate(C.sa_from_pi(env, pi))]
        out[br] = dict(W=ev["W"], p=ev["p"], pi=pi.tolist(), S=gp[0] - gp[1])
    out["selected"] = "ATTR" if out["ATTR"]["W"] >= out["GRP"]["W"] else "GRP"
    rows.append(out)
    print(name, out["selected"], "S_pred %.4f  S_ATTR %.4f  S_GRP %.4f  W_ATTR-W_GRP %.2e" % (
        out["S_pred"], out["ATTR"]["S"], out["GRP"]["S"], out["ATTR"]["W"] - out["GRP"]["W"]))
C.dump(dict(rows=rows), "c_posthoc_hand_branch.json")
