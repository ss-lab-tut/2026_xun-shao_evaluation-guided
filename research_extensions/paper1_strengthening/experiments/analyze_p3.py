"""Summaries of the Phase 3 comparison (p3_compare_*.json) for reports/phase3_*.md.
Writes results/analysis_p3.json and prints the tables."""
import json
import pathlib
from collections import Counter, defaultdict

import numpy as np

RES = pathlib.Path(__file__).resolve().parent / "results"
ORDER = ["UNI", "HAND", "ATTR", "YONLY", "F", "DEEPSETS", "M1", "M2", "R1D"]
out = {}


def fails(m, name):
    f = []
    if m.get("status") != "ok":
        return ["no_point:" + str(m.get("status"))]
    if not m["meets"]:
        f.append("F1")
    kinds = [g["kind"] for g in m["info"].get("groups", [])]
    if any(k in ("bisection", "infeasible_keep_hand") for k in kinds):
        f.append("F2")
    if m["repaired"]:
        f.append("F3")
    if m["G_vs_hand"] < -1e-9:
        f.append("F4")
    if m.get("capture") is not None and m["capture"] < 0.5:
        f.append("F5")
    return f


for name in ("val", "d70", "e2", "e3kN", "c", "sens"):
    f = RES / f"p3_compare_{name}.json"
    if not f.exists():
        continue
    rows = json.load(open(f))["rows"]
    per = defaultdict(lambda: defaultdict(list))
    fail_list, kinds, m2 = [], defaultdict(Counter), []
    for r in rows:
        for lev, L in r["levels"].items():
            key = lev
            for mname, m in L["methods"].items():
                d = per[(key, mname)]
                if m.get("status") != "ok":
                    d["status"].append(m.get("status"))
                    continue
                d["G"].append(m["G_vs_hand"])
                d["meets"].append(m["meets"])
                d["viol"].append(m["violation"])
                d["cap"].append(m.get("capture"))
                d["gapF"].append(m.get("gap_to_F"))
                d["exk"].append(m["exactly_k"])
                d["rep"].append(m["repaired"])
                d["slack_unused"].append(max(m["unused_slack"]))
                fl = fails(m, mname)
                if fl and mname in ("M1", "M2"):
                    fail_list.append(dict(set=name, level=lev, env=[r["N"], r["k"], r["delta"], r["delta_y"], r["pz"][1][1]],
                                          kN=round(r["kN"], 2), branch=r["hand_branch"], method=mname, fails=fl,
                                          G=m["G_vs_hand"], capture=m.get("capture"), G_F=L["methods"]["F"].get("G_vs_hand")))
                for g in m["info"].get("groups", []):
                    kinds[(lev, mname)][g["kind"]] += 1
                if mname == "M2":
                    m2.append(dict(lev=lev, root=m["info"]["root"], fb=m["info"]["fell_back_to_M1"],
                                   tb=m["info"]["t_balance"], tF=L["methods"]["F"]["info"].get("t") if L["methods"]["F"].get("status") == "ok" else None,
                                   tM1=L["methods"]["M1"]["info"]["t"], kN=r["kN"], dW12=(m["W"] - L["methods"]["M1"]["W"]) / r["W_hand"]))
    summ = {}
    for (lev, mname), d in per.items():
        G = np.array(d["G"]) if d["G"] else np.array([np.nan])
        caps = [c for c in d["cap"] if c is not None]
        summ[f"{lev}|{mname}"] = dict(
            n_ok=len(d["G"]), n_not_evaluated=len(d["status"]), status=dict(Counter(map(str, d["status"]))),
            meets=int(sum(d["meets"])), max_violation=float(max(d["viol"])) if d["viol"] else None,
            G_mean=float(np.nanmean(G)), G_min=float(np.nanmin(G)), G_max=float(np.nanmax(G)),
            n_G_negative=int((G < -1e-9).sum()),
            capture_mean=float(np.mean(caps)) if caps else None, capture_min=float(np.min(caps)) if caps else None,
            n_capture=len(caps),
            gapF_max=float(np.nanmax([g for g in d["gapF"] if g is not None])) if any(g is not None for g in d["gapF"]) else None,
            all_exactly_k=bool(all(d["exk"])), n_repaired=int(sum(d["rep"])),
            kinds=dict(kinds[(lev, mname)]))
    out[name] = dict(summary=summ, failures=fail_list,
                     m2=dict(n=len(m2), roots=dict(Counter(x["root"] for x in m2)), fell_back=sum(x["fb"] for x in m2),
                             n_dW12_gt_1e4=sum(x["dW12"] > 1e-4 for x in m2), n_dW12_neg=sum(x["dW12"] < -1e-9 for x in m2),
                             mean_abs_tb_minus_tF=float(np.mean([abs(x["tb"] - x["tF"]) for x in m2 if x["tF"] is not None]))),
                     m2_rows=m2)
json.dump(out, open(RES / "analysis_p3.json", "w"), indent=1)
for name, v in out.items():
    print(f"\n=== {name}")
    for key in sorted(v["summary"], key=lambda s: (s.split("|")[0], ORDER.index(s.split("|")[1]))):
        s = v["summary"][key]
        if s["n_ok"] == 0:
            print(f"  {key:16s} not evaluated {s['status']}")
            continue
        print(f"  {key:16s} n={s['n_ok']:3d} meets={s['meets']:3d} maxviol={s['max_violation']:.4f} "
              f"G mean {100*s['G_mean']:+.3f} min {100*s['G_min']:+.3f} max {100*s['G_max']:+.3f} neg={s['n_G_negative']} "
              f"capture mean {s['capture_mean'] if s['capture_mean'] is None else round(s['capture_mean'],3)} "
              f"min {s['capture_min'] if s['capture_min'] is None else round(s['capture_min'],3)} (n={s['n_capture']}) "
              f"gapF max {s['gapF_max'] if s['gapF_max'] is None else round(100*s['gapF_max'],3)} rep={s['n_repaired']} exk={s['all_exactly_k']} {s['kinds']}")
    print("  M2:", {k: v["m2"][k] for k in v["m2"]})
    print("  failures (M1/M2):", len(v["failures"]))
    for x in v["failures"]:
        print("   ", x["level"], x["method"], x["env"], "kN", x["kN"], x["branch"], x["fails"], "G %+.3f%% G_F %+.3f%% cap %s" % (
            100 * x["G"], 100 * (x["G_F"] or np.nan), x["capture"] if x["capture"] is None else round(x["capture"], 3)))
