"""Phase 3.5 summary of the version-2 run (p35_numerics.json) against Phase 3 (unchanged files):
numerical guarantees (margins in both evaluators, LP residuals, construction error, fallback
stages), welfare cost of the safety margin, Method 3 vs Method 2 vs F by physical class and by B,
and timing. Writes results/analysis_p35.json."""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import common as C      # noqa: E402

RES = C.RES
V = json.load(open(RES / "p35_numerics.json"))
assert not V["partial"], "p35_numerics.json is partial"
rows = V["rows"]
TH = {i: r for i, r in enumerate(json.load(open(RES / "p35_locus_theory.json"))["rows"])}
P3 = {s: json.load(open(RES / f"p3_compare_{s}.json"))["rows"] for s in ("val", "d70", "e2", "e3kN", "c")}
P3["d"] = [r["compare"] for r in json.load(open(RES / "p3_d_evaluation.json"))["rows"]]
p3_flat = [r for s in ("val", "d70", "e2", "e3kN", "c", "d") for r in P3[s]]
main = [r for r in rows if r["set"] != "timing"]
timing = [r for r in rows if r["set"] == "timing"]
for i, r in enumerate(main):
    assert r["env"][:2] == TH[i]["env"][:2] == [p3_flat[i]["N"], p3_flat[i]["k"]]
    r["B"] = TH[i]["B_nonempty"]
    r["cls"] = "pos" if r["d_L"] > 1e-12 else ("zero" if abs(r["d_L"]) <= 1e-12 else "neg")
    r["p3"] = p3_flat[i]["levels"]["cap"]["methods"]
NAMES = ("M1", "M2", "M3", "M3opt", "F")


def agg(rs, names=NAMES):
    o = dict(n=len(rs))
    for m in names:
        ok = [r["methods"][m] for r in rs if r["methods"].get(m, {}).get("status") == "ok"]
        if not ok:
            continue
        G = 100 * np.array([x["G_vs_hand"] for x in ok])
        cap = [x["capture"] for x in ok if x.get("capture") is not None]
        o[m] = dict(mean_G_pct=float(G.mean()), min_G_pct=float(G.min()),
                    capture_mean=float(np.mean(cap)) if cap else None, capture_min=float(min(cap)) if cap else None,
                    n_cap_lt_099=int(sum(c < 0.99 for c in cap)), n_ok=len(ok),
                    stages={s: sum(x["stage"] == s for x in ok) for s in ("rule", "repair", "hand")},
                    worse_than_hand=int(sum(x["G_vs_hand"] < -1e-12 for x in ok)))
    return o


out = {}
# ---------- numerical guarantees over every accepted mechanism and every attempt
att = [a for r in rows for m in r["methods"].values() if m.get("status") == "ok" for a in m["attempts"]]
fin = [m for r in rows for m in r["methods"].values() if m.get("status") == "ok"]
out["guarantees"] = dict(
    n_mechanisms=len(fin), n_attempts=len(att),
    no_verified=sum(m.get("status") == "no_verified_mechanism" for r in rows for m in r["methods"].values()),
    rejected_attempts=[dict(stage=a["stage"], margin_double=a["margin_double"], hp_margin=a.get("hp_margin"),
                            exactly_k=a["exactly_k"], lp_t=a["lp_t"]) for a in att if not a["accepted"]],
    min_margin_double=float(min(m["margin_double"] for m in fin)),
    min_margin_hp=float(min(m["hp_margin"] for m in fin)),
    max_abs_hp_minus_double_p=float(max(abs(a["hp_vs_double_p"]) for a in att)),
    max_abs_hp_minus_double_W=float(max(abs(a["hp_vs_double_W"]) for a in att)),
    max_hp_induced_vs_double=float(max(a["hp_induced_vs_double"] for a in att)),
    max_lp_t_accepted=float(max(m["lp_t"] for m in fin)),
    max_eq_resid=float(max(a["eq_resid"] for a in att)),
    max_marg_err=float(max(a["marg_err"] for a in att)),
    max_induced_err=float(max(m["induced_err"] for m in fin)),
    all_exactly_k=bool(all(m["exactly_k"] for m in fin)),
    p_limit_minus_p_exact_max=float(max(m["p_limit"] - m["p_exact"] for m in fin)),
    n_p_limit_above_pbar=sum(m["p_limit"] > r["pbar"] for r in rows for m in r["methods"].values() if m.get("status") == "ok"))
by_N = {}
for r in timing:
    by_N[r["env"][0]] = {m: dict(margin_double=x["margin_double"], hp_margin=x["hp_margin"], stage=x["stage"],
                                 lp_t=x["lp_t"], eq_resid=x["eq_resid"], induced_err=x["induced_err"],
                                 rule_wall_s=x["rule_wall_s"], finish_wall_s=x["finish_wall_s"],
                                 G_vs_hand=x["G_vs_hand"]) for m, x in r["methods"].items() if x.get("status") == "ok"}
out["timing_envs"] = by_N
# ---------- welfare cost of the margin: v2 vs Phase 3 for the same rule
cost = {}
for m in ("M1", "M2", "F"):
    d = [(r["methods"][m]["W"] - r["p3"][m]["W"]) / r["W_hand"] for r in main
         if r["methods"][m].get("status") == "ok" and r["p3"][m].get("status") == "ok"]
    cost[m] = dict(mean=float(np.mean(d)), min=float(np.min(d)), max=float(np.max(d)))
out["margin_cost_rel"] = cost
out["p3_violations_vs_v2"] = dict(
    p3_any_violation=sum((not r["p3"][m]["meets"]) or r["p3"][m]["violation"] > 0 for r in main for m in ("M1", "M2", "F")),
    p3_positive_violation_count=sum(r["p3"][m]["violation"] > 0 for r in main for m in ("M1", "M2", "F")))
# ---------- performance by class and by B
out["by_class"] = {c: agg([r for r in main if r["cls"] == c]) for c in ("pos", "zero", "neg")}
out["all"] = agg(main)
out["by_class_B"] = {f"{c}|{'B' if b else 'empty'}": agg([r for r in main if r["cls"] == c and r["B"] == b])
                     for c in ("pos", "zero", "neg") for b in (True, False)
                     if any(r["cls"] == c and r["B"] == b for r in main)}
out["by_B"] = {("B" if b else "empty"): agg([r for r in main if r["B"] == b]) for b in (True, False)}
emp = [r for r in main if not r["B"]]
out["empty_rows"] = [dict(env=r["env"][:4], cls=r["cls"], M2=r["methods"]["M2"]["G_vs_hand"], M3=r["methods"]["M3"]["G_vs_hand"],
                          F=r["methods"]["F"]["G_vs_hand"], M2_cap=r["methods"]["M2"].get("capture"),
                          M3_cap=r["methods"]["M3"].get("capture"), M3_stage=r["methods"]["M3"]["stage"],
                          M3_lambda=r["methods"]["M3"]["lambda"], M2_stage=r["methods"]["M2"]["stage"]) for r in emp]
# ---------- rule improvement vs fallback / repair (v2)
fb = {}
for m in NAMES:
    xs = [r["methods"][m] for r in main if r["methods"][m].get("status") == "ok"]
    rule_ge = 0
    for r in main:
        x = r["methods"][m]
        a0 = x["attempts"][0]
        rule_ge += a0["W"] >= r["W_hand"] * (1 - 1e-12)
    fb[m] = dict(n=len(xs), stage_rule=sum(x["stage"] == "rule" for x in xs), stage_repair=sum(x["stage"] == "repair" for x in xs),
                 stage_hand=sum(x["stage"] == "hand" for x in xs), first_attempt_ge_hand=int(rule_ge),
                 lambda_min=float(min(x["lambda"] for x in xs)))
out["fallback_v2"] = fb
# ---------- timing
tm = {}
for m in NAMES:
    rw = [r["methods"][m]["rule_wall_s"] for r in main if r["methods"][m].get("status") == "ok"]
    fw = [r["methods"][m]["finish_wall_s"] for r in main if r["methods"][m].get("status") == "ok"]
    tm[m] = dict(rule_median_s=float(np.median(rw)), rule_max_s=float(np.max(rw)),
                 finish_median_s=float(np.median(fw)), finish_max_s=float(np.max(fw)))
out["timing_main"] = tm
out["cpu_seconds_v2_run"] = V["cpu_seconds"]
C.dump(out, "analysis_p35.json")
print(json.dumps({k: out[k] for k in ("guarantees", "margin_cost_rel", "p3_violations_vs_v2", "fallback_v2", "timing_main")}, indent=1)[:6000])
for k in ("by_class", "by_B"):
    for c, v in out[k].items():
        print(k, c, v["n"], {m: (round(v[m]["mean_G_pct"], 3), v[m]["capture_mean"] and round(v[m]["capture_mean"], 4),
                                v[m]["capture_min"] and round(v[m]["capture_min"], 4), v[m]["stages"]) for m in NAMES if m in v})
for c, v in out["by_class_B"].items():
    print("class_B", c, v["n"], {m: (round(v[m]["mean_G_pct"], 3), v[m]["capture_min"] and round(v[m]["capture_min"], 4)) for m in NAMES if m in v})
for e in out["empty_rows"]:
    print(e)
for N, v in by_N.items():
    print(N, {m: (x["stage"], "%.2e" % x["margin_double"], "%.2e" % x["hp_margin"], round(x["rule_wall_s"], 4), round(x["finish_wall_s"], 2)) for m, x in v.items()})
