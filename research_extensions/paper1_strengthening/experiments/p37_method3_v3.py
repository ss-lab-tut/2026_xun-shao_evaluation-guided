"""Phase 3.7 (2026-11-07): regression and fallback check of Method 3 version 3 (src/design_v3.py).

No earlier result is recomputed or overwritten. For every environment already evaluated with the
version-2 pipeline (design35.method3 + finish_v2) it runs method3_v3 at the same tolerance and
compares with the stored version-2 Method 3 record:
  pool     96 environments of Phase 3 (dev, C, D)          results/p35_numerics.json
  timing   6 scaling environments N = 10..60 (incl. the N = 60 one where v1 violated pbar by 1.7e-9)
  E        26 environments of the confirmation set E (incl. E17)   results/p36_E_evaluation.json
  phase4   72 Stage A calibrations, where (C1'),(C2') fail       results/p4_stageA_all.json
Then two stress tests of the fallback chain on a few environments: pbar set below the hand design's
own p* (the hand design must not be accepted), and pbar = 0 (nothing should be certified).
Writes results/p37_method3_v3.json."""
import json
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import calib as CA      # noqa: E402
import common as C      # noqa: E402
import design_v3 as V3  # noqa: E402
import enf as E         # noqa: E402
import opt as O         # noqa: E402
import p4_stageA as PA  # noqa: E402

OUT = "p37_method3_v3.json"


def compact(v):
    keep = ("status", "method", "stage", "branch", "applicable", "conditions", "W", "p_exact", "hp_p_exact",
            "exactly_k", "margin_double", "cpu_s")
    out = {k: v.get(k) for k in keep if k in v}
    out["tiers"] = [[{k: c.get(k) for k in ("name", "certified", "reason", "stage", "W", "p_exact", "hp_p_exact",
                                            "exactly_k", "lp_t_rule", "lambda", "group_kinds", "rule_cpu_s")}
                     for c in tier] for tier in v["tiers"]]
    return out


def one(env, pbar, pi_h, v2):
    groups = E.env_groups(env)
    t0 = time.perf_counter()
    v = V3.method3_v3(env, pbar, pi_h, groups)
    wall = time.perf_counter() - t0
    r = compact(v)
    r["wall_s"] = wall
    if v2 is not None:
        r["v2"] = dict(status=v2.get("status"), stage=v2.get("stage"), W=v2.get("W"), p_exact=v2.get("p_exact"),
                       rule_wall_s=v2.get("rule_wall_s"), finish_wall_s=v2.get("finish_wall_s"),
                       branch=v2.get("info", {}).get("branch"))
        if v.get("status") == "ok" and v2.get("W") is not None:
            r["dW_v3_minus_v2"] = v["W"] - v2["W"]
    return r


def plain(rows_in, label):
    rows = []
    for r0 in rows_in:
        env = C.make_env(*r0["env"])
        pi_h, eh, _ = O.hand_design(env, C.FROZEN)
        pbar = C.cap_of(eh["p"])
        assert abs(pbar - r0["pbar"]) < 1e-12
        r = one(env, pbar, np.asarray(pi_h, float), r0["methods"]["M3"])
        r.update(set=r0.get("set", label), name=r0.get("name"), env=r0["env"], W_hand=eh["W"], pbar=pbar)
        rows.append(r)
        print(label, r["name"] or r["set"], r["env"][:2], r["status"], r.get("method"), r.get("stage"),
              "dW=%.2e" % r.get("dW_v3_minus_v2", np.nan), "%.2fs" % r["wall_s"], flush=True)
    return rows


def phase4(rows_in):
    rows = []
    for r0 in rows_in:
        P = PA.calib_params(r0["variant"], r0["season"])
        with CA.patched(P["ratio"], P["c_buy"]):
            env = CA.make_env(PA.N, r0["k"], r0["delta"], P["pL"], P["pH"], P["PZ"])
            pi_h, eh, _ = O.hand_design(env, C.FROZEN)
            pbar = C.cap_of(eh["p"])
            assert abs(pbar - r0["pbar"]) < 1e-12
            r = one(env, pbar, np.asarray(pi_h, float), r0["methods"]["M3"])
        r.update(set="phase4", variant=r0["variant"], season=r0["season"], delta=r0["delta"], kN=r0["kN"],
                 W_hand=eh["W"], pbar=pbar, W_F=r0["methods"]["F"].get("W"))
        rows.append(r)
        print("phase4", r0["variant"], r0["season"], r0["delta"], r0["kN"], r["status"], r.get("method"), r.get("stage"),
              "dW=%.2e" % r.get("dW_v3_minus_v2", np.nan), flush=True)
    return rows


def stress(rows_in):
    out = []
    for r0 in rows_in:
        env = C.make_env(*r0["env"])
        pi_h, eh, _ = O.hand_design(env, C.FROZEN)
        for lab, pbar in (("below_hand", eh["p"] - 0.01), ("zero", 0.0)):
            v = V3.method3_v3(env, pbar, np.asarray(pi_h, float))
            r = compact(v)
            r.update(case=lab, name=r0.get("name") or r0.get("set"), env=r0["env"], pbar=pbar, p_hand=eh["p"])
            # the hand design certified on its own at this pbar (whether or not the chain reached it)
            hv, _ = V3.certify(env, pi_h, np.asarray(pi_h, float), pbar)
            r["hand_certified"] = bool(hv["accepted"])
            r["hand_p_exact"] = hv["p_exact"]
            out.append(r)
            print("stress", lab, r["name"], r["status"], r.get("method"), r.get("p_exact"), "hand_certified", r["hand_certified"], flush=True)
    return out


if __name__ == "__main__":
    t0 = time.process_time()
    p35 = json.load(open(C.RES / "p35_numerics.json"))["rows"]
    pE = json.load(open(C.RES / "p36_E_evaluation.json"))["rows"]
    p4 = json.load(open(C.RES / "p4_stageA_all.json"))
    p4 = p4["rows"] if isinstance(p4, dict) else p4
    res = dict(pool=plain([r for r in p35 if r["set"] != "timing"], "pool"),
               timing=plain([r for r in p35 if r["set"] == "timing"], "timing"),
               E=plain(pE, "E"))
    res["phase4"] = phase4(p4)
    pick = [r for r in p35 if r["set"] == "val"][:2] + [r for r in pE if r["name"] in ("E01", "E17")]
    res["stress"] = stress(pick)
    res["cpu_seconds"] = time.process_time() - t0
    C.dump(res, OUT)
    print("cpu", res["cpu_seconds"])
