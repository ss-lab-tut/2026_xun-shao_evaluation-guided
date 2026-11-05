"""P0-2: boundary discontinuity of p*.

For every stored point (phase05 realizability rows: validation and test U, U_c, L1, DL;
phase06 scaling rows: U, U_c, DL) and for a set of interior control points:
  p_exact  -- information sets of probability exactly 0 excluded (the definition);
  p_rel    -- release/ convention (probability < 1e-15 excluded);
  p_limit  -- every information set included (the limit from the interior);
  p_eps    -- p_exact after moving each face component inward by eps along E[C] = k
              (eps in 1e-12, 1e-9, 1e-6, 1e-3), with the group's per-DER sell rate fixed.
Test-environment rows are an audit of reported values only (instruction Sec. 6); no
optimisation or selection is made on them.
"""
import hashlib
import json
import pathlib
import re
import sys
import time

import numpy as np

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "src"))
import jr_core as J  # noqa: E402

AUD = pathlib.Path.home() / "Projects/2026_xun-shao_networked-grids/paper2_self_enforcing_ce/audit"
SRC5 = AUD / "phase05/out/p1_realizability.json"
SRC6 = AUD / "phase06/out/scaling_audit.json"
OUT = HERE.parents[1] / "results" / "p0_2_boundary.json"
TEST_PZ = np.array([[0.75, 0.25], [0.30, 0.70]])
t0 = time.process_time()


def env_of(row):
    d = float(re.search(r"d=([0-9.]+)", row["label"]).group(1))
    pz = TEST_PZ if row["kind"].startswith("test") else None
    return J.Env(row["N"], row["k"], d, row["delta_y"], pz)


def inward(env, pi, eps):
    """Move face components inward by eps, keeping each group's sell rate
    s_g = (1-p) pi_g0 + p pi_g1 (so E[C] = k is preserved)."""
    pi = np.array(pi, float)
    for g in (0, 1):
        p = env.py[g]
        a, b = pi[2 * g], pi[2 * g + 1]
        s = (1 - p) * a + p * b
        if b in (0.0, 1.0):
            b = eps if b == 0.0 else 1 - eps
            a = (s - p * b) / (1 - p)
        elif a in (0.0, 1.0):
            a = eps if a == 0.0 else 1 - eps
            b = (s - (1 - p) * a) / p
        if not (0 < a < 1 and 0 < b < 1):
            a2 = eps if a <= 0 else (1 - eps if a >= 1 else a)
            b = (s - (1 - p) * a2) / p
            a = a2
        pi[2 * g], pi[2 * g + 1] = a, b
    return pi


def audit(env, pi, label, kind):
    pi = np.array(pi, float)
    face = [int(i) for i in np.where((pi == 0.0) | (pi == 1.0))[0]]
    near = [int(i) for i in np.where(((pi > 0) & (pi < 1e-3)) | ((pi < 1) & (pi > 1 - 1e-3)))[0]]
    ex = J.evaluate(env, pi, "exact", tol=0.0)
    rel = J.evaluate(env, pi, "exact", tol=1e-15)
    lim = J.evaluate(env, pi, "limit")
    row = dict(label=label, kind=kind, pi=pi.tolist(), face_components=face,
               near_face_components=near, W=ex["W"], p_exact=ex["p"], p_release=rel["p"],
               p_limit=lim["p"], jump=lim["p"] - ex["p"], binding_exact=ex["binding"],
               binding_limit=lim["binding"])
    if face:
        row["p_eps"] = {}
        for eps in (1e-12, 1e-9, 1e-6, 1e-3):
            q = inward(env, pi, eps)
            e2 = J.evaluate(env, q, "exact", tol=0.0)
            row["p_eps"][f"{eps:g}"] = dict(p=e2["p"], W=e2["W"], pi=q.tolist())
    return row


rows = []
for r in json.load(open(SRC5))["rows"]:
    if r["kind"] == "N2":
        continue
    rows.append(audit(env_of(r), r["pi"], r["label"], r["kind"]))
for r in json.load(open(SRC6))["rows"]:
    env = J.Env(r["N"], r["k"], 0.05, 0.025)
    chk = J.evaluate(env, r["pi_c"], "exact", tol=1e-15)
    assert abs(chk["W"] - r["W_c"]) < 1e-9 and abs(chk["p"] - r["p_c"]) < 1e-9, (r["N"], chk)
    for key, kind in (("pi_u", "scale_U"), ("pi_c", "scale_Uc"), ("pi_dl", "scale_DL")):
        rows.append(audit(env, r[key], f"scale N={r['N']} k={r['k']} {key}", kind))

summary = {}
for row in rows:
    s = summary.setdefault(row["kind"], dict(n=0, on_face=0, near_face=0, jump_pos=0,
                                             max_jump=0.0, release_ne_exact=0))
    s["n"] += 1
    s["on_face"] += int(bool(row["face_components"]))
    s["near_face"] += int(bool(row["near_face_components"]))
    s["jump_pos"] += int(row["jump"] > 1e-12)
    s["max_jump"] = max(s["max_jump"], row["jump"])
    s["release_ne_exact"] += int(abs(row["p_release"] - row["p_exact"]) > 1e-12)
for k, v in summary.items():
    print(f"{k:<16} {v}")
for row in rows:
    if row["jump"] > 1e-12:
        print(row["label"], "face", row["face_components"], "p_exact", round(row["p_exact"], 6),
              "p_limit", round(row["p_limit"], 6),
              {e: round(v["p"], 6) for e, v in row.get("p_eps", {}).items()},
              row["binding_exact"], row["binding_limit"])

res = dict(meta=dict(date=time.strftime("%Y-%m-%d %H:%M:%S"),
                     code_sha=hashlib.sha256(HERE.read_bytes()).hexdigest()[:16],
                     inputs={str(p): hashlib.sha256(p.read_bytes()).hexdigest()[:16]
                             for p in (SRC5, SRC6)},
                     note="test rows: audit of reported values only"),
           summary=summary, rows=rows, cpu_seconds=time.process_time() - t0)
json.dump(res, open(OUT, "w"), indent=1, default=float)
print("cpu", res["cpu_seconds"])
