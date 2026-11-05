"""Confirmation set C (experiment_protocol.md Sec. 6). The only code that evaluates C.

Two stages, run separately:
  confirm_c.py predict    computes the predictions with the frozen rule below from quantities of the
                          hand design only (no optimisation over F or R), writes
                          results/c_predictions.json and stops. Commit that file before stage 2.
  confirm_c.py evaluate   refuses to run unless results/c_predictions.json is committed and unchanged;
                          then computes G_cap, G_inf and the binding information sets, and scores the
                          predictions.

Frozen prediction rule (from E2/E3/E4, analysis of 2026-11-05; see reports/factor_analysis.md):
  G_fix  = gain of the best mechanism that keeps the hand design's split t (Corollary 4, closed form)
  k/N >= 0.5:  point G_fix / 0.940, interval [G_fix, G_fix / 0.613]     (E2+E3, k/N ~ 0.7: median, min)
  k/N <  0.5:  point G_fix / 0.487, interval [G_fix, G_fix / 0.358]     (E3 k/N sweep, 9 points: low confidence)
  G_cap >= 3 %  predicted iff the point prediction is >= 3 %
  binding at the hand design: group L, information set (x=1, z=1, rec=HOLD) whenever Delta > 0 and
  delta_y > 0 (Corollary 3); at the capped optimum: (x=1, z=1, rec=HOLD) in every group whose
  constraint binds (Proposition 4).
"""
import hashlib
import json
import pathlib
import subprocess
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import common as C      # noqa: E402
import enf as E         # noqa: E402

J = C.J
C_ENVS = [  # protocol Sec. 6.1, frozen before E2
    ("C1", 18, 13, 0.06, 0.04, [[0.85, 0.15], [0.25, 0.75]]),
    ("C2", 18, 13, 0.06, 0.10, [[0.85, 0.15], [0.25, 0.75]]),
    ("C3", 22, 15, 0.06, 0.04, [[0.70, 0.30], [0.40, 0.60]]),
    ("C4", 22, 15, 0.06, 0.10, [[0.70, 0.30], [0.40, 0.60]]),
    ("C5", 26, 18, 0.12, 0.04, [[0.85, 0.15], [0.25, 0.75]]),
    ("C6", 26, 18, 0.12, 0.10, [[0.70, 0.30], [0.40, 0.60]]),
    ("C7", 18, 5, 0.06, 0.10, [[0.85, 0.15], [0.25, 0.75]]),
    ("C8", 26, 8, 0.12, 0.04, [[0.70, 0.30], [0.40, 0.60]]),
]
PRED = C.RES / "c_predictions.json"


def g_fix(env):
    import opt as O
    pi_h, eh, which = O.hand_design(env, C.FROZEN)
    pbar = C.cap_of(eh["p"])
    tot, hand_groups = 0.0, []
    for g, (s, ah) in enumerate(C.sa_from_pi(env, pi_h)):
        Gr = E.Group(env, g)
        lo, hi, ok = Gr.a_interval(s, pbar - 1e-9)
        a = max(ah, min(E.a_range(Gr.p, s)[1], hi[0])) if ok[0] else ah
        tot += Gr.n * float(Gr.W(s, a))
        hand_groups.append(C.group_state(env, g, s, ah, pbar))
    return tot / eh["W"] - 1, eh, pbar, hand_groups


def predict():
    if PRED.exists():
        sys.exit("c_predictions.json exists; predictions are made once")
    rows = []
    for name, N, k, d, dy, pz in C_ENVS:
        env = C.make_env(N, k, d, dy, pz)
        G, eh, pbar, hg = g_fix(env)
        hi = k / N >= 0.5
        med, lo_ratio = (0.940, 0.613) if hi else (0.487, 0.358)
        point = G / med
        rows.append(dict(env=name, N=N, k=k, delta=d, delta_y=dy, pz=pz, G_fix=G, point=point,
                         interval=[G, G / lo_ratio], ge_3pct=bool(point >= 0.03),
                         hand_binding_group="L", hand_binding_infoset=[1, 1, "*", 0],
                         optimum_binding_infoset=[1, 1, "*", 0], confidence="normal" if hi else "low"))
    C.dump(dict(rule=__doc__, rows=rows), PRED.name)
    print("written", PRED, "- commit it before 'evaluate'")


def evaluate():
    rel = PRED.relative_to(C.REPO)
    st = subprocess.run(["git", "-C", str(C.REPO), "status", "--porcelain", "--", str(rel)],
                        capture_output=True, text=True).stdout.strip()
    tracked = subprocess.run(["git", "-C", str(C.REPO), "ls-files", "--error-unmatch", str(rel)],
                             capture_output=True).returncode == 0
    if not tracked or st:
        sys.exit("c_predictions.json must be committed and unchanged before evaluation")
    pred = {r["env"]: r for r in json.load(open(PRED))["rows"]}
    out = []
    for name, N, k, d, dy, pz in C_ENVS:
        m = C.metrics(C.make_env(N, k, d, dy, pz))
        p = pred[name]
        bind_hand = "L" if m["hand"]["groups"][0]["p"] >= m["hand"]["groups"][1]["p"] else "H"
        bi_hand = m["hand"]["groups"][0 if bind_hand == "L" else 1]["binding"]
        opt_sets = [g["binding"] for g in m["cap"]["groups"] if g["p"] >= m["cap"]["pbar"] - 1e-6]
        out.append(dict(env=name, G_cap=m["G_cap"], G_inf=m["G_inf"], achieved=m["cap"]["achieved"],
                        pred_point=p["point"], pred_interval=p["interval"],
                        hit_interval=bool(p["interval"][0] - 1e-9 <= m["G_cap"] <= p["interval"][1] + 1e-9),
                        hit_3pct=bool((m["G_cap"] >= 0.03) == p["ge_3pct"]),
                        hit_hand_binding=bool(bind_hand == "L" and bi_hand[0] == 1 and bi_hand[1] == 1 and bi_hand[3] == 0),
                        hit_opt_binding=bool(all(s[0] == 1 and s[1] == 1 and s[3] == 0 for s in opt_sets)),
                        metrics=m))
    score = {k_: sum(r[k_] for r in out) for k_ in ("hit_interval", "hit_3pct", "hit_hand_binding", "hit_opt_binding")}
    C.dump(dict(rows=out, score=score, n=len(out),
                predictions_sha256=hashlib.sha256(PRED.read_bytes()).hexdigest()), "c_evaluation.json")
    print(score)


if __name__ == "__main__":
    {"predict": predict, "evaluate": evaluate}[sys.argv[1]]()
