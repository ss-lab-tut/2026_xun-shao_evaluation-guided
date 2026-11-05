"""Phase 3 confirmation set D (phase3_protocol.md Sec. 6). Evaluated once, only after
results/p3_d_hypotheses.json is committed. Writes results/p3_d_evaluation.json."""
import hashlib
import json
import pathlib
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common as C      # noqa: E402
import design as D      # noqa: E402
import opt as O         # noqa: E402
from p3_compare import run_env  # noqa: E402
from p3_plateau import analyse  # noqa: E402

D_ENVS = [  # phase3_protocol.md Sec. 6, fixed before development
    ("D1", 26, 19, 0.051, 0.023, [[0.712, 0.288], [0.372, 0.628]]),
    ("D2", 16, 12, 0.089, 0.051, [[0.845, 0.155], [0.350, 0.650]]),
    ("D3", 18, 14, 0.033, 0.037, [[0.826, 0.174], [0.378, 0.622]]),
    ("D4", 16, 11, 0.064, 0.115, [[0.693, 0.307], [0.258, 0.742]]),
    ("D5", 12, 9, 0.056, 0.072, [[0.825, 0.175], [0.209, 0.791]]),
    ("D6", 26, 9, 0.056, 0.065, [[0.845, 0.155], [0.200, 0.800]]),
    ("D7", 16, 5, 0.025, 0.066, [[0.785, 0.215], [0.219, 0.781]]),
    ("D8", 26, 10, 0.090, 0.102, [[0.739, 0.261], [0.398, 0.602]]),
]
HYP = C.RES / "p3_d_hypotheses.json"
OUT = C.RES / "p3_d_evaluation.json"


def committed(path):
    rel = path.relative_to(C.REPO)
    st = subprocess.run(["git", "-C", str(C.REPO), "status", "--porcelain", "--", str(rel)],
                        capture_output=True, text=True).stdout.strip()
    tracked = subprocess.run(["git", "-C", str(C.REPO), "ls-files", "--error-unmatch", str(rel)],
                             capture_output=True).returncode == 0
    return tracked and not st


if __name__ == "__main__":
    if not committed(HYP) or not committed(pathlib.Path(D.__file__)):
        sys.exit("hypotheses and src/design.py must be committed and unchanged before evaluating D")
    if OUT.exists():
        sys.exit("D has been evaluated; it is evaluated once")
    t0 = time.process_time()
    rows = []
    for name, N, k, d, dy, pz in D_ENVS:
        e = (N, k, d, dy, pz)
        r = run_env(e)
        pl = analyse(e)
        env = C.make_env(*e)
        pi_h, eh, _ = O.hand_design(env, C.FROZEN)
        t_h = D.hand_split(env, pi_h)
        M = r["levels"]["cap"]["methods"]
        m1, m2, F = M["M1"], M["M2"], M["F"]
        region = pl.get("plateau_t")
        h = dict(
            H1=all(m["status"] == "ok" and m["meets"] and m["exactly_k"] for m in (m1, m2)),
            H2=all(m["W"] >= eh["W"] * (1 - 1e-9) for m in (m1, m2)),
            H3=(all(g["kind"] == "closed_form" for g in m2["info"]["groups"]) == (pl["n_both"] > 0)),
            H6=(M["DEEPSETS"].get("status") != "ok") or (not M["DEEPSETS"]["meets"]),
            H7=m2["info"]["rule_cpu_s"] < 0.01 * F["info"]["rule_cpu_s"])
        if region:
            cap2 = m2.get("capture")
            h["H4"] = bool(pl["opt_in_plateau"] and pl["plateau_rel_var"] <= 4e-5 and (cap2 is None or cap2 >= 0.99))
            in_region = region[0] <= t_h <= region[1]
            cap1 = m1.get("capture")
            h["H5"] = None if cap1 is None else bool((cap1 >= 0.99) == in_region)
        rows.append(dict(env=name, params=[N, k, d, dy, pz], kN=k / N, compare=r, plateau=pl, t_hand=t_h,
                         hypotheses=h))
        print(name, h, "M1 %+.3f%% M2 %+.3f%% F %+.3f%%" % (100 * m1["G_vs_hand"], 100 * m2["G_vs_hand"],
                                                           100 * F["G_vs_hand"]), flush=True)
    score = {}
    for key in ("H1", "H2", "H3", "H4", "H5", "H6", "H7"):
        vals = [r["hypotheses"].get(key) for r in rows]
        score[key] = dict(held=sum(v is True for v in vals), failed=[r["env"] for r, v in zip(rows, vals) if v is False],
                          not_applicable=[r["env"] for r, v in zip(rows, vals) if v is None])
    C.dump(dict(hypotheses_sha256=hashlib.sha256(HYP.read_bytes()).hexdigest(),
                design_sha256=hashlib.sha256(pathlib.Path(D.__file__).read_bytes()).hexdigest(),
                rows=rows, score=score, cpu_seconds=time.process_time() - t0), OUT.name)
    print(json.dumps(score, indent=1))
