"""Phase 3.6, step 2: evaluate confirmation set E once (phase36_protocol.md). Refuses unless E, the
predictions, the hypotheses and the method code are committed and unchanged, and E was not yet
evaluated. Writes results/p36_E_evaluation.json."""
import hashlib
import json
import pathlib
import subprocess
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common as C      # noqa: E402
import design as D      # noqa: E402
import design35 as D3   # noqa: E402
import enf as E         # noqa: E402
import hp_eval as HP    # noqa: E402
import locus as LC      # noqa: E402
import opt as O         # noqa: E402

J = C.J
SRC = pathlib.Path(__file__).resolve().parents[1] / "src"
FIXED = [C.RES / "p36_E_envs.json", C.RES / "p36_predictions.json", C.RES / "p36_hypotheses.json",
         SRC / "design.py", SRC / "design35.py", SRC / "locus.py", SRC / "hp_eval.py", SRC / "enf.py", SRC / "opt.py",
         pathlib.Path(__file__).resolve()]
OUT = C.RES / "p36_E_evaluation.json"


def committed(path):
    rel = path.relative_to(C.REPO)
    st = subprocess.run(["git", "-C", str(C.REPO), "status", "--porcelain", "--", str(rel)], capture_output=True, text=True).stdout.strip()
    tracked = subprocess.run(["git", "-C", str(C.REPO), "ls-files", "--error-unmatch", str(rel)], capture_output=True).returncode == 0
    return tracked and not st


def run(e, pred):
    env = C.make_env(*e)
    groups = E.env_groups(env)
    pi_h, eh, which = O.hand_design(env, C.FROZEN)
    pi_h = np.asarray(pi_h, float)
    pbar = C.cap_of(eh["p"])
    pd = pbar - D3.MARGIN_V2
    Wh = eh["W"]
    rec = dict(W_hand=Wh, p_hand=eh["p"], pbar=pbar, branch=which, methods={})
    # baselines: evaluated as given (no fallback), constructed and checked in both evaluators
    for name, pi in (("UNI", np.full(4, env.k / env.N)), ("HAND", pi_h)):
        v = D3.verify(env, pi, pbar)
        v.pop("_mech")
        rec["methods"][name] = dict(status="ok", W=v["W"], p_exact=v["p_exact"], hp_p_exact=v["hp_p_exact"],
                                    meets=bool(v["accepted"]), violation=max(0.0, v["p_exact"] - pbar), lp_t=v["lp_t"],
                                    G_vs_hand=v["W"] / Wh - 1)
    rules = {"M2": lambda: D.method2(env, pd, pi_h, groups),
             "M3": lambda: D3.method3(env, pd, pi_h, groups),
             "F": lambda: D.solve_f(env, pd)}
    for name, f in rules.items():
        t0 = time.perf_counter()
        pi, info = f()
        t_rule = time.perf_counter() - t0
        if pi is None:
            rec["methods"][name] = dict(status="no_feasible_point")
            continue
        t1 = time.perf_counter()
        out = D3.finish_v2(env, np.asarray(pi, float), pi_h, pbar, keep_mech=True)
        out["finish_wall_s"] = time.perf_counter() - t1
        out["rule_wall_s"] = t_rule
        mech = out.pop("_mech", None)
        if name == "M3" and mech is not None:
            profs = J.profiles(env)
            cum = np.cumsum([pm for _, pm, _ in profs])
            rng = np.random.default_rng(1)
            t2 = time.perf_counter()
            for _ in range(2000):
                D.sample_once(env, mech, profs, cum, rng)
            out["online_per_period_s"] = (time.perf_counter() - t2) / 2000
        out["info"] = {k: v for k, v in info.items() if k != "groups"}
        out["group_kinds"] = [g["kind"] for g in info.get("groups", [])]
        if out["status"] == "ok":
            out["G_vs_hand"] = out["W"] / Wh - 1
        rec["methods"][name] = out
    WF = rec["methods"]["F"]["W"]
    for m in rec["methods"].values():
        m["gap_rel"] = (WF - m["W"]) / Wh
        m["capture"] = (m["W"] - Wh) / (WF - Wh) if WF - Wh >= 1e-3 * Wh else None
    # relaxed-problem checks (H1a, H6)
    r = O.solve_R_fine(env, pbar)
    rec["U_R"] = r["W"]
    Ftb = O.W_of_t(env, pred["t_b"], pbar, groups)[0]
    rec["F_tb"] = Ftb
    if pred["B"]:
        pb = pbar - D.MARGIN
        LL, LH = LC.Locus(groups[0], pb), LC.Locus(groups[1], pb)
        tlo, thi = O.t_range(env)
        tauL, tauH = pred["tau"]
        t_pred = float(np.clip(LC.t_ext_closed(env, LL, LH), max(tauH, tlo), min(tauL, thi)))
    else:
        t_pred = pred["t_M3"]
    rec["t_pred"] = t_pred
    rec["F_tpred"] = O.W_of_t(env, t_pred, pbar, groups)[0]
    return rec


if __name__ == "__main__":
    bad = [str(p) for p in FIXED if not committed(p)]
    if bad:
        sys.exit("not committed or modified: " + ", ".join(bad))
    if OUT.exists():
        sys.exit("E has been evaluated; it is evaluated once")
    H = json.load(open(C.RES / "p36_hypotheses.json"))
    Es = json.load(open(C.RES / "p36_E_envs.json"))["envs"]
    Ps = {p["name"]: p for p in json.load(open(C.RES / "p36_predictions.json"))["preds"]}
    t0 = time.process_time()
    rows = []
    for x in Es:
        e = tuple(x["env"][:4]) + (x["env"][4],)
        p = Ps[x["name"]]
        try:
            r = run(e, p)
            r["status"] = "ok"
        except Exception as ex:            # recorded, never dropped
            r = dict(status="error", error=repr(ex))
        r.update(name=x["name"], stratum=x["stratum"], env=x["env"], pred=p)
        rows.append(r)
        M = r.get("methods", {})
        print(x["name"], x["stratum"], r["status"], " ".join(
            "%s:%s %+.4f%%" % (k, m.get("stage", "-"), 100 * m.get("G_vs_hand", np.nan)) for k, m in M.items()), flush=True)
    # ---------------- hypotheses, exactly as fixed
    ok = [r for r in rows if r["status"] == "ok"]
    g = lambda r, m: r["methods"][m]["gap_rel"]
    Wd = lambda r, a, b: (r["methods"][a]["W"] - r["methods"][b]["W"]) / r["W_hand"]
    res = {}
    B = [r for r in rows if r["pred"]["B"]]
    Em = [r for r in rows if not r["pred"]["B"]]
    h1a = [r["status"] == "ok" and (r["U_R"] - r["F_tb"]) <= r["pred"]["Gamma_abs"] + 1e-12 * r["W_hand"] for r in B]
    h1b = [r["status"] == "ok" and r["methods"]["M2"].get("status") == "ok" and
           (r["methods"]["F"]["W"] - r["methods"]["M2"]["W"]) <= r["pred"]["Gamma_abs"] + 1e-6 * r["W_hand"] for r in B]
    res["H1"] = dict(a=sum(h1a), b=sum(h1b), n=len(B), passed=bool(all(h1a) and all(h1b)),
                     failed=[r["name"] for r, x, y in zip(B, h1a, h1b) if not (x and y)],
                     detail=[dict(name=r["name"], gap_R_rel=(r["U_R"] - r["F_tb"]) / r["W_hand"], gap_F_M2_rel=g(r, "M2"),
                                  Gamma_rel=r["pred"]["Gamma_abs"] / r["W_hand"]) for r in B if r["status"] == "ok"])
    a = [r["status"] == "ok" and Wd(r, "M3", "M2") >= -1e-9 for r in Em]
    b = [r["status"] == "ok" and Wd(r, "M3", "M2") >= 1e-5 for r in Em]
    c1 = [r["status"] == "ok" and g(r, "M3") <= 1e-4 for r in Em]
    c2 = bool(ok) and max(g(r, "M3") for r in Em if r["status"] == "ok") < max(g(r, "M2") for r in Em if r["status"] == "ok")
    res["H2"] = dict(a=sum(a), b=sum(b), c_gap=sum(c1), c_max_lower=c2, n=len(Em),
                     passed=bool(all(a) and sum(b) >= 11 and sum(c1) >= 13 and c2),
                     detail=[dict(name=r["name"], M3_minus_M2_rel=Wd(r, "M3", "M2"), gap_M2=g(r, "M2"), gap_M3=g(r, "M3"),
                                  cap_M2=r["methods"]["M2"]["capture"], cap_M3=r["methods"]["M3"]["capture"],
                                  stage_M3=r["methods"]["M3"].get("stage"), lambda_M3=r["methods"]["M3"].get("lambda"))
                             for r in Em if r["status"] == "ok"])
    h3 = [r["status"] == "ok" and r["methods"]["M3"].get("status") == "ok" and r["methods"]["M3"]["stage"] in ("rule", "repair")
          and r["methods"]["M3"]["exactly_k"] and r["methods"]["M3"]["p_exact"] <= r["pbar"] and r["methods"]["M3"]["hp_p_exact"] <= r["pbar"]
          for r in rows]
    res["H3"] = dict(held=sum(h3), n=len(rows), passed=bool(all(h3)), failed=[r["name"] for r, x in zip(rows, h3) if not x])
    h4 = {}
    for br in ("ATTR", "GRP"):
        rr = [r for r in ok if r["branch"] == br]
        gaps = [g(r, "M3") for r in rr]
        caps = [r["methods"]["M3"]["capture"] for r in rr if r["methods"]["M3"]["capture"] is not None]
        h4[br] = dict(n=len(rr), max_gap=max(gaps) if gaps else None, median_gap=float(np.median(gaps)) if gaps else None,
                      min_capture=min(caps) if caps else None,
                      ok=bool(rr and max(gaps) <= 1e-4 and all(cp >= 0.99 for cp in caps)))
    med_diff = abs(h4["ATTR"]["median_gap"] - h4["GRP"]["median_gap"]) if h4["ATTR"]["n"] and h4["GRP"]["n"] else None
    res["H4"] = dict(by_branch=h4, median_diff=med_diff,
                     passed=bool(h4["ATTR"]["ok"] and h4["GRP"]["ok"] and med_diff is not None and med_diff <= 1e-4))
    GM3 = [r["methods"]["M3"]["G_vs_hand"] for r in ok]
    GM2 = [r["methods"]["M2"]["G_vs_hand"] for r in ok]
    nonworse = [r["status"] == "ok" and r["methods"]["M3"]["W"] >= r["W_hand"] * (1 - 1e-9) for r in rows]
    res["H5"] = dict(nonworse=sum(nonworse), n=len(rows), mean_G_M3=float(np.mean(GM3)), mean_G_M2=float(np.mean(GM2)),
                     mean_gap_M3=float(np.mean([g(r, "M3") for r in ok])),
                     all_dL_positive=bool(all(r["env"][2] < 0.10 for r in rows)),
                     passed=bool(all(nonworse) and np.mean(GM3) >= np.mean(GM2) and np.mean([g(r, "M3") for r in ok]) <= 1e-4
                                 and res["H3"]["passed"] and all(r["env"][2] < 0.10 for r in rows)))
    cond = [r for r in ok if r["pred"]["C1p"] and r["pred"]["C2p"] and r["pred"]["L"] and r["pred"]["S"]]
    h6 = [np.isfinite(r["F_tpred"]) and r["F_tpred"] >= r["U_R"] - 1e-9 * r["W_hand"] for r in cond]
    res["H6_theory"] = dict(held=int(sum(h6)), n=len(cond), passed=bool(all(h6)),
                            failed=[r["name"] for r, x in zip(cond, h6) if not x],
                            max_shortfall_rel=float(max((r["U_R"] - r["F_tpred"]) / r["W_hand"] for r in cond)))
    C.dump(dict(hashes={str(p.name): hashlib.sha256(p.read_bytes()).hexdigest() for p in FIXED},
                rows=rows, hypotheses=res, cpu_seconds=time.process_time() - t0), OUT.name)
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk not in ("detail",)} for k, v in res.items()}, indent=1))
