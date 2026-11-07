"""Phase 4 summary: Stage A by variant and season, Stage B by scenario. Writes results/analysis_p4.json."""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import common as C      # noqa: E402

A = json.load(open(C.RES / "p4_stageA_all.json"))
B = json.load(open(C.RES / "p4_stageB_all.json"))
MS = ("UNI", "HAND", "M2", "M3", "F")


def aggA(rows):
    neg = [r for r in rows if r["W_hand"] <= 0]
    rows_pct = [r for r in rows if r["W_hand"] > 0]       # relative changes only where W_hand > 0
    o = dict(n=len(rows), n_W_hand_nonpositive=len(neg), B_nonempty=sum(r["B_nonempty"] for r in rows),
             C1p=sum(r["conditions"]["C1p"] for r in rows), C2p=sum(r["conditions"]["C2p"] for r in rows),
             L=sum(r["conditions"]["L"] for r in rows), GRP=sum(r["branch"] == "GRP" for r in rows),
             hand_binding={}, M3_binding={})
    for r in rows:
        hb = "".join(r["hand_binding"])
        o["hand_binding"][hb] = o["hand_binding"].get(hb, 0) + 1
        mb = "".join(r["methods"]["M3"].get("binding", []))
        o["M3_binding"][mb] = o["M3_binding"].get(mb, 0) + 1
    for m in MS:
        xs = [r["methods"][m] for r in rows if r["methods"][m].get("status") == "ok"]
        G = [100 * r["methods"][m]["G_vs_hand"] for r in rows_pct] or [np.nan]
        dW = [(r["methods"][m]["W"] - r["W_hand"]) / r["N"] for r in rows]
        cap = [x["capture"] for x in xs if x.get("capture") is not None]
        gap = [x["gap_rel"] for x in xs]
        o[m] = dict(n=len(xs), mean_G_pct=float(np.mean(G)), min_G_pct=float(np.min(G)), max_G_pct=float(np.max(G)),
                    mean_dW_per_DER=float(np.mean(dW)), min_dW_per_DER=float(np.min(dW)),
                    meets=int(sum(x.get("meets", x.get("status") == "ok") for x in xs)),
                    capture_min=float(min(cap)) if cap else None, gap_max=float(max(gap)), gap_median=float(np.median(gap)),
                    n_gap_gt_1e4=int(sum(g > 1e-4 for g in gap)),
                    stages={s: sum(x.get("stage") == s for x in xs) for s in ("rule", "repair", "hand")},
                    lambda_min=float(min(x.get("lambda", 1.0) for x in xs)),
                    penalty_over_high_rev_mean=float(np.mean([r["penalty_over_high_revenue"][m] for r in rows])))
    o["VoI_inf_pct_mean"] = float(np.mean([100 * r["VoI_inf_rel"] for r in rows_pct])) if rows_pct else None
    o["VoI_inf_pct_range"] = [float(np.min([100 * r["VoI_inf_rel"] for r in rows_pct])), float(np.max([100 * r["VoI_inf_rel"] for r in rows_pct]))] if rows_pct else None
    o["VoI_inf_per_DER_mean"] = float(np.mean([r["VoI_inf_rel"] * r["W_hand"] / r["N"] for r in rows]))
    ret = [r["VoI_retained"] for r in rows if r.get("VoI_retained") is not None]
    o["VoI_retained_mean"] = float(np.mean(ret)) if ret else None
    o["VoI_retained_min"] = float(np.min(ret)) if ret else None
    o["G_inf_pct_mean"] = float(np.mean([100 * r["G_inf_rel"] for r in rows_pct])) if rows_pct else None
    o["pbar_over_high_rev_mean"] = float(np.mean([r["pbar"] / r["params"]["ratio"] for r in rows]))
    o["M3_minus_M2_pct_mean"] = float(np.mean([100 * (r["methods"]["M3"]["W"] - r["methods"]["M2"]["W"]) / r["W_hand"] for r in rows_pct])) if rows_pct else None
    o["M3_minus_M2_per_DER_mean"] = float(np.mean([(r["methods"]["M3"]["W"] - r["methods"]["M2"]["W"]) / r["N"] for r in rows]))
    o["M3_lt_M2"] = int(sum(r["methods"]["M3"]["W"] < r["methods"]["M2"]["W"] - 1e-9 * abs(r["W_hand"]) for r in rows))
    o["M3_lt_hand"] = int(sum(r["methods"]["M3"]["W"] < r["W_hand"] - 1e-9 * abs(r["W_hand"]) for r in rows))
    o["M3_hand_fallback_envs"] = [[r["variant"], r["season"], r["delta"], r["kN"]] for r in rows if r["methods"]["M3"].get("stage") == "hand"]
    o["M3_penalty_over_high_rev_mean"] = float(np.mean([r["penalty_over_high_revenue"]["M3"] for r in rows]))
    o["hand_penalty_over_high_rev_mean"] = float(np.mean([r["penalty_over_high_revenue"]["HAND"] for r in rows]))
    return o


rows = A["rows"]
out = dict(stageA={}, stageA_by_kN={}, stageA_by_delta={}, seasons={}, stageB={})
for v in ("main", "y_low", "y_high", "z_high", "cb_unit"):
    out["stageA"][v] = aggA([r for r in rows if r["variant"] == v and r["season"] is None])
for kn in (0.3, 0.5, 0.7):
    out["stageA_by_kN"][str(kn)] = aggA([r for r in rows if r["season"] is None and r["kN"] == kn])
for d in (0.01, 0.03, 0.05, 0.08):
    out["stageA_by_delta"][str(d)] = aggA([r for r in rows if r["season"] is None and r["delta"] == d])
for s in ("winter", "spring", "summer", "autumn"):
    out["seasons"][s] = aggA([r for r in rows if r["season"] == s])
out["stageA_all"] = aggA([r for r in rows if r["season"] is None])
for scen, envs in B["envs"].items():
    out["stageB"][scen] = {}
    for key, res in envs.items():
        o = {}
        for m, x in res.items():
            emp = x["empirical"]
            # empirical value on the model's binding information set
            mb = max(((e["group"], e["x"], e["z"], e["y"], e["rec"]) for e in emp if e["season"] == "all" and e["model"] is not None),
                     key=lambda k: next(e["model"] for e in emp if (e["group"], e["x"], e["z"], e["y"], e["rec"]) == k and e["season"] == "all"),
                     default=None)
            eb = next((e for e in emp if mb and (e["group"], e["x"], e["z"], e["y"], e["rec"]) == mb and e["season"] == "all"), None)
            o[m] = dict(W_day=x["W_day"], W_day_sd=x["W_day_sd"], stageA_W=x["stageA_W_per_day"],
                        rel_to_stageA=x["W_day"] / x["stageA_W_per_day"] - 1, soc=x["soc"], sells_L=x["sells_L"], sells_H=x["sells_H"],
                        sells_empty=x["sells_empty"], W_day_L=x["W_day_L"], W_day_H=x["W_day_H"],
                        degr_cost_L=x["degr_cost_L"], degr_cost_H=x["degr_cost_H"], ok_k=x["ok_k"],
                        missing_profiles=x["missing_profiles"], model_p=x["model_p"], pbar=x["pbar"],
                        emp_p_all=x["emp_p_all"], emp_p_season=x["emp_p_season"],
                        emp_p_season_argmax=x["emp_p_season_argmax"], emp_p_all_argmax=x["emp_p_all_argmax"],
                        model_binding=mb, emp_on_model_binding=None if eb is None else dict(mean=eb["mean"], n=eb["n"], model=eb["model"]),
                        real_P_sell_given_y=x["real_P_sell_given_y"], design_pi=x["design_pi"])
        hand = o["HAND"]["W_day"]
        hr = np.array(res["HAND"]["W_day_reps"])
        for m in o:
            o[m]["vs_hand_pct"] = 100 * (o[m]["W_day"] / hand - 1)
            d = (np.array(res[m]["W_day_reps"]) - hr) / 20
            o[m]["paired_diff_vs_hand_per_DER"] = [float(d.mean()), float(d.std(ddof=1) / np.sqrt(len(d))) if len(d) > 1 else None]
        d = (np.array(res["M3"]["W_day_reps"]) - np.array(res["M2"]["W_day_reps"])) / 20
        o["M3_minus_M2_per_DER"] = [float(d.mean()), float(d.std(ddof=1) / np.sqrt(len(d)))]
        out["stageB"][scen][key] = o
out["cpu_seconds"] = dict(stageA=A["cpu_seconds"], stageB=B["cpu_seconds"])
C.dump(out, "analysis_p4.json")
for k in ("stageA", "seasons"):
    for v, o in out[k].items():
        print(k, v, "n", o["n"], "B", o["B_nonempty"], "C1p", o["C1p"], "C2p", o["C2p"], "GRP", o["GRP"], "hand_bind", o["hand_binding"], "M3_bind", o["M3_binding"])
        print("   nonpos W_hand", o["n_W_hand_nonpositive"], "M3<M2", o["M3_lt_M2"], "M3<hand", o["M3_lt_hand"], "fallback", o["M3_hand_fallback_envs"],
              "pen M3/hand %.2f/%.2f" % (o["M3_penalty_over_high_rev_mean"], o["hand_penalty_over_high_rev_mean"]), "dW/DER M3 %.4f" % o["M3"]["mean_dW_per_DER"])
        print("   ", {m: (round(o[m]["mean_G_pct"], 3), o[m]["capture_min"] and round(o[m]["capture_min"], 4), "%.1e" % o[m]["gap_max"], o[m]["n_gap_gt_1e4"], o[m]["stages"], o[m]["meets"]) for m in MS},
              "VoI %.2f%% ret %s M3-M2 %.4f%% pbar/pi1 %.2f" % (o["VoI_inf_pct_mean"], o["VoI_retained_min"], o["M3_minus_M2_pct_mean"], o["pbar_over_high_rev_mean"]))
for scen, envs in out["stageB"].items():
    for key, o in envs.items():
        print("B", scen, key, {m: (round(x["W_day"], 3), "%+.1f%%" % (100 * x["rel_to_stageA"]), "%+.2f%%" % x["vs_hand_pct"],
                                   "d %.4f±%.4f" % tuple(x["paired_diff_vs_hand_per_DER"])) for m, x in o.items() if isinstance(x, dict)},
              "M3-M2 %.4f±%.4f" % tuple(o["M3_minus_M2_per_DER"]))
