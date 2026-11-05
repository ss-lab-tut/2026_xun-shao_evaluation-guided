"""Audit before opening the confirmation set C (run once, before confirm_c.py).
Checks that no stored result evaluated a C environment (exactly, or within a small tolerance), that C
is separated from the test and development environments, that no C output exists yet, and records the
SHA-256 of the code and rule files with the git commit. Writes results/c_audit_before_opening.json."""
import hashlib
import json
import pathlib
import subprocess
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
HERE = pathlib.Path(__file__).resolve().parent
RES = HERE / "results"
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "src"))
from confirm_c import C_ENVS  # noqa: E402  (importing does not evaluate anything)

TOL = 1e-3


def walk(x, path=""):
    if isinstance(x, dict):
        if all(k in x for k in ("N", "k", "delta", "delta_y")):
            yield path, x
        for k, v in x.items():
            yield from walk(v, f"{path}/{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from walk(v, f"{path}[{i}]")


def pz_of(rec):
    pz = rec.get("pz")
    return None if pz is None else np.asarray(pz, float)


scanned, near, exact, pz_hits = 0, [], [], []
c_pz = [np.asarray(c[5], float) for c in C_ENVS]
for f in sorted(RES.glob("*.json")):
    if f.name.startswith("c_"):
        continue
    for path, rec in walk(json.load(open(f))):
        scanned += 1
        pz = pz_of(rec)
        for name, N, k, d, dy, cpz in C_ENVS:
            same_par = abs(rec["delta"] - d) < TOL and abs(rec["delta_y"] - dy) < TOL
            same_pz = pz is not None and pz.shape == (2, 2) and np.abs(pz - np.asarray(cpz)).max() < TOL
            if same_par and same_pz:
                near.append(dict(file=f.name, path=path, env=name, N=rec["N"], k=rec["k"]))
                if rec["N"] == N and rec["k"] == k:
                    exact.append(dict(file=f.name, path=path, env=name))
        if pz is not None and pz.shape == (2, 2) and any(np.abs(pz - q).max() < TOL for q in c_pz):
            pz_hits.append(dict(file=f.name, path=path))


def sha(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


files = ["experiments/confirm_c.py", "experiments/confirm_c_structural.py", "experiments/experiment_protocol.md",
         "src/common.py", "src/enf.py", "src/opt.py"]
ext = HERE.parent
hashes = {f: sha(ext / f) for f in files if (ext / f).exists()}
jr = REPO / "journal_revision/src/jr_core.py"
if jr.exists():
    hashes["journal_revision/src/jr_core.py"] = sha(jr)
fz = REPO / "journal_revision/vendor_release/artifacts/frozen_hand_design.json"
hashes["journal_revision/vendor_release/artifacts/frozen_hand_design.json"] = sha(fz)
git = lambda *a: subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=True).stdout.strip()
c_outputs = sorted(p.name for p in RES.glob("c_*.json"))
c_hist = git("log", "--all", "--oneline", "--", "research_extensions/paper1_strengthening/experiments/results/c_predictions.json",
             "research_extensions/paper1_strengthening/experiments/results/c_evaluation.json")
test_like = dict(delta=0.10, delta_y=0.075, pz=[[0.75, 0.25], [0.30, 0.70]])
sep = [dict(env=c[0], d_delta_from_E2_levels=min(abs(c[3] - v) for v in (0.03, 0.10)),
            d_delta_y_from_E2_levels=min(abs(c[4] - v) for v in (0.025, 0.075)),
            pz_dist_from_def_and_test=[float(np.abs(np.asarray(c[5]) - np.asarray(q)).max())
                                       for q in ([[0.8, 0.2], [0.35, 0.65]], test_like["pz"])])
       for c in C_ENVS]
out = dict(scanned_env_records=scanned, tolerance=TOL, exact_C_matches=exact, near_C_matches_any_size=near,
           records_with_a_C_PZ=len(pz_hits), c_outputs_present=c_outputs, c_outputs_in_git_history=c_hist,
           separation=sep, sha256=hashes, git_head=git("rev-parse", "HEAD"), git_branch=git("branch", "--show-current"),
           git_status_porcelain=git("status", "--porcelain"))
(RES / "c_audit_before_opening.json").write_text(json.dumps(out, indent=1))
print(json.dumps({k: v for k, v in out.items() if k != "sha256"}, indent=1))
