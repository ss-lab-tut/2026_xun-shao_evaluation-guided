"""Phase 3.6, step 1 (phase36_protocol.md): generate confirmation set E and fix the predictions.

E is a stratified sample, drawn with a fixed seed, by a fixed rule. Classification uses only
quantities available before any design is evaluated:
  * B status from the a-priori test of Proposition 7: q = p_full(t_b) > pbar_tol (closed form + root);
  * hand-design branch (ATTR / GRP) of the frozen hand design (the comparator itself, not a method);
  * k/N band and heterogeneity class (parameters).
No Method 2 / 3 / solve_F / solve_R result is computed here. Predictions recorded per environment:
B status, conditions (C1'), (C2'), (L), Gamma (Corollary 6, for B nonempty), and the split points
t_b and Method 3's t. Writes results/p36_E_envs.json and results/p36_predictions.json."""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common as C      # noqa: E402
import design as D      # noqa: E402
import design35 as D3   # noqa: E402
import enf as E         # noqa: E402
import locus as LC      # noqa: E402
import opt as O         # noqa: E402
from p35_locus_theory import all_envs  # noqa: E402

SEED = 36_2026_1106
PER_CELL = 3
KN = dict(low=(0.15, 0.35), high=(0.65, 0.85))
HET = dict(small=dict(delta=(0.005, 0.03), dy=(0.0, 0.04)), large=dict(delta=(0.06, 0.095), dy=(0.08, 0.20)))
MIN_BRANCH = 3            # per B status: at least this many ATTR and this many GRP environments
MAX_DRAWS = 40000


def draw(rng, kn, het):
    N = int(rng.integers(6, 16)) * 2                        # 12..30
    k = int(round(rng.uniform(*KN[kn]) * N))
    k = int(np.clip(k, 1, N - 1))
    h = HET[het]
    delta, dy = float(rng.uniform(*h["delta"])), float(rng.uniform(*h["dy"]))
    p01, p11 = float(rng.uniform(0.15, 0.40)), float(rng.uniform(0.50, 0.85))
    return (N, k, round(delta, 4), round(dy, 4), [[round(1 - p01, 4), round(p01, 4)], [round(1 - p11, 4), round(p11, 4)]])


def classify(e):
    env = C.make_env(*e)
    groups = E.env_groups(env)
    pi_h, eh, which = O.hand_design(env, C.FROZEN)
    pbar = C.cap_of(eh["p"])
    _, info = D3.split_rule(env, pbar, groups)
    return dict(env=env, groups=groups, branch=which, p_hand=eh["p"], pbar=pbar, q=info["q"],
                B=bool(info["q"] > pbar), split=info)


def predictions(e, c):
    env, groups, pbar = c["env"], c["groups"], c["pbar"]
    pb = pbar - D.MARGIN
    LL, LH = LC.Locus(groups[0], pb), LC.Locus(groups[1], pb)
    cond = [LC.conditions(Gr) for Gr in groups]
    rec = dict(B=c["B"], q=c["q"], pbar=pbar, p_hand=c["p_hand"], branch=c["branch"],
               C1p=bool(all(x["C1p"] >= 0 for x in cond)), C2p=bool(all(x["C2p"] >= 0 for x in cond)),
               L=bool(max(LL.h0_star, LL.l1_star) <= pb and max(LH.h0_star, LH.l1_star) <= pb),
               t_b=c["split"]["t_balance"], t_M3=c["split"]["t"], tau=c["split"]["tau"])
    tauL, tauH = c["split"]["tau"]
    if c["B"]:
        rec["Gamma_abs"] = LC.gamma_bound(env, LL, LH, c["split"]["t_balance"])
        S = LC.slope_conditions(env, LL, LH, tauL, tauH, True)
    else:
        S = LC.slope_conditions(env, LL, LH, tauL, tauH, False, c["split"]["t_inf"])
        rec["t_inf"] = c["split"]["t_inf"]
    rec["S"] = bool(all(v >= 0 for v in S.values()))
    rec["S_values"] = S
    return rec


if __name__ == "__main__":
    out_env, out_pred = C.RES / "p36_E_envs.json", C.RES / "p36_predictions.json"
    if out_env.exists() or out_pred.exists():
        sys.exit("E has already been generated; it is generated once")
    used = [e for _, e in all_envs()]
    rng = np.random.default_rng(SEED)
    cells = {(b, kn, het): [] for b in (True, False) for kn in KN for het in HET}
    supp = []
    log = dict(draws=0, rejected_full_cell=0)
    order = list(cells)
    j = 0
    while log["draws"] < MAX_DRAWS:
        kn, het = order[j % len(order)][1], order[j % len(order)][2]
        j += 1
        e = draw(rng, kn, het)
        log["draws"] += 1
        if any(e[0] == u[0] and e[1] == u[1] and abs(e[2] - u[2]) < 1e-9 and abs(e[3] - u[3]) < 1e-9 for u in used):
            continue
        c = classify(e)
        key = (c["B"], kn, het)
        entry = (e, kn, het, c)
        if len(cells[key]) < PER_CELL:
            cells[key].append(entry)
        else:
            # supplement stratum: only to reach MIN_BRANCH of a (B, branch) combination
            have = sum(x[3]["branch"] == c["branch"] for k_, v in cells.items() if k_[0] == c["B"] for x in v) + \
                sum(x[3]["branch"] == c["branch"] and x[3]["B"] == c["B"] for x in supp)
            if have < MIN_BRANCH and all(len(v) == PER_CELL for v in cells.values()):
                supp.append(entry)
            else:
                log["rejected_full_cell"] += 1
        full = all(len(v) == PER_CELL for v in cells.values())
        ok_branch = all(sum(x[3]["branch"] == br for k_, v in cells.items() if k_[0] == b for x in v) +
                        sum(x[3]["branch"] == br and x[3]["B"] == b for x in supp) >= MIN_BRANCH
                        for b in (True, False) for br in ("ATTR", "GRP"))
        if full and ok_branch:
            break
    envs, preds = [], []
    i = 0
    for key, v in list(cells.items()) + [(("supp",), supp)]:
        for e, kn, het, c in v:
            name = f"E{i + 1:02d}"
            i += 1
            stratum = "supplement" if key == ("supp",) else f"{'B' if key[0] else 'empty'}|{kn}|{het}"
            envs.append(dict(name=name, env=list(e), stratum=stratum, kN_band=kn, het=het, d_L=0.10 - e[2]))
            preds.append(dict(name=name, **predictions(e, c)))
    log.update(n_envs=len(envs), cells_filled={f"{'B' if k[0] else 'empty'}|{k[1]}|{k[2]}": len(v) for k, v in cells.items()},
               n_supplement=len(supp),
               branch_counts={f"{'B' if b else 'empty'}|{br}": sum(p["B"] == b and p["branch"] == br for p in preds)
                              for b in (True, False) for br in ("ATTR", "GRP")})
    C.dump(dict(seed=SEED, rule=dict(PER_CELL=PER_CELL, KN=KN, HET=HET, MIN_BRANCH=MIN_BRANCH,
                                     N="even 12..30", PZ="P01 ~ U[0.15, 0.40], P11 ~ U[0.50, 0.85]"),
                log=log, envs=envs), out_env.name)
    C.dump(dict(preds=preds), out_pred.name)
    print(json.dumps(log, indent=1))
