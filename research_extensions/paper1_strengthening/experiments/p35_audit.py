"""Phase 3.5, Secs. 4-5: audit of the degradation cost d_L = 0.10 - Delta over the 96 environments
of Phase 3, re-aggregation of the Phase 3 results (unchanged files) by physical class, and the
separation of rule improvement from fallback / repair. Optional: the same aggregation of the
version-2 results (p35_numerics.json) if present. Writes results/p35_audit.json."""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import common as C      # noqa: E402

RES = C.RES
P3 = {s: json.load(open(RES / f"p3_compare_{s}.json"))["rows"] for s in ("val", "d70", "e2", "e3kN", "c")}
P3["d"] = [r["compare"] for r in json.load(open(RES / "p3_d_evaluation.json"))["rows"]]
TH = json.load(open(RES / "p35_locus_theory.json"))["rows"]


def cls(dL):
    return "pos" if dL > 1e-12 else ("zero" if abs(dL) <= 1e-12 else "neg")


def rows_p3():
    out, i = [], 0
    for s in ("val", "d70", "e2", "e3kN", "c", "d"):
        for r in P3[s]:
            th = TH[i]
            assert th["env"][:2] == [r["N"], r["k"]] and abs(th["env"][2] - r["delta"]) < 1e-12
            i += 1
            M = r["levels"]["cap"]["methods"]
            out.append(dict(set=s, env=th["env"], d_L=0.10 - r["delta"], cls=cls(0.10 - r["delta"]),
                            B=th["B_nonempty"], kN=r["kN"], W_hand=r["W_hand"], M=M))
    return out


def summ(rows, names=("M1", "M2", "R1D", "F")):
    o = dict(n=len(rows))
    for m in names:
        ok = [r["M"][m] for r in rows if r["M"].get(m, {}).get("status") == "ok"]
        if not ok:
            continue
        G = np.array([x["G_vs_hand"] for x in ok]) * 100
        cap = [x["capture"] for x in ok if x.get("capture") is not None]
        o[m] = dict(mean_G_pct=float(G.mean()), min_G_pct=float(G.min()), max_G_pct=float(G.max()),
                    meets=int(sum(x["meets"] for x in ok)), n=len(ok),
                    capture_mean=float(np.mean(cap)) if cap else None, capture_min=float(np.min(cap)) if cap else None,
                    n_capture=len(cap), n_capture_lt_099=int(sum(c < 0.99 for c in cap)))
    return o


def fallback(rows):
    """Is 'never worse than hand' produced by the rule or by repair / fallback?"""
    o = {}
    for m in ("M1", "M2"):
        rep = [r for r in rows if r["M"][m]["repaired"]]
        fb = [r for r in rows if r["M"][m]["info"].get("fell_back_to_M1")]
        raw_ge = 0      # rule point itself (pre-repair) >= hand in W
        raw_W = []
        for r in rows:
            x = r["M"][m]
            Wr = x["rule_point"]["W"] if x["repaired"] else x["W"]
            raw_W.append(Wr / r["W_hand"] - 1)
            raw_ge += Wr >= r["W_hand"] * (1 - 1e-12)
        lam = [r["M"][m]["lambda"] for r in rep]
        loss = [(r["M"][m]["rule_point"]["W"] - r["M"][m]["W"]) / r["W_hand"] * 100 for r in rep]
        o[m] = dict(n=len(rows), repaired=len(rep), repaired_envs=[[r["set"]] + r["env"][:4] for r in rep],
                    lambda_min=float(min(lam)) if lam else None, repair_loss_pp_max=float(max(loss)) if loss else None,
                    fell_back_to_M1=len(fb), rule_point_ge_hand=int(raw_ge),
                    rule_point_G_min_pct=float(100 * min(raw_W)),
                    final_lt_hand=int(sum(r["M"][m]["W"] < r["W_hand"] * (1 - 1e-12) for r in rows)),
                    final_equals_hand=int(sum(abs(r["M"][m]["W"] - r["W_hand"]) <= 1e-12 * r["W_hand"] for r in rows)))
    return o


def by(rows, key):
    out = {}
    for r in rows:
        out.setdefault(key(r), []).append(r)
    return out


if __name__ == "__main__":
    R = rows_p3()
    res = dict(classification={})
    for s, rr in by(R, lambda r: r["set"]).items():
        res["classification"][s] = {c: len(v) for c, v in by(rr, lambda r: r["cls"]).items()}
    res["classification"]["all"] = {c: len(v) for c, v in by(R, lambda r: r["cls"]).items()}
    res["neg_envs"] = [[r["set"]] + r["env"][:4] + [r["d_L"]] for r in R if r["cls"] == "neg"]
    res["phase3"] = dict(
        all=summ(R),
        physical_pos=summ([r for r in R if r["cls"] == "pos"]),
        boundary_zero=summ([r for r in R if r["cls"] == "zero"]),
        stress_neg=summ([r for r in R if r["cls"] == "neg"]),
        nonneg=summ([r for r in R if r["cls"] != "neg"]))
    res["phase3_by_class_and_B"] = {f"{c}|{'B' if b else 'empty'}": summ(v)
                                    for (c, b), v in by(R, lambda r: (r["cls"], r["B"])).items()}
    res["phase3_by_set_pos"] = {s: summ(v) for s, v in by([r for r in R if r["cls"] == "pos"], lambda r: r["set"]).items()}
    res["B_counts_by_class"] = {c: dict(B=sum(r["B"] for r in v), empty=sum(not r["B"] for r in v))
                                for c, v in by(R, lambda r: r["cls"]).items()}
    res["empty_envs"] = [[r["set"]] + r["env"][:4] + [r["cls"], round(r["kN"], 2)] for r in R if not r["B"]]
    res["fallback_phase3"] = dict(all=fallback(R), B=fallback([r for r in R if r["B"]]),
                                  empty=fallback([r for r in R if not r["B"]]))
    p = RES / "p35_numerics.json"
    if p.exists():
        V = [r for r in json.load(open(p))["rows"] if r["set"] != "timing"]
        for r, th in zip(V, TH):
            assert r["env"][:2] == th["env"][:2]
            r["cls"], r["B"] = cls(r["d_L"]), th["B_nonempty"]
            r["M"] = r["methods"]
            for m in r["M"].values():
                m.setdefault("meets", m.get("status") == "ok")
        names = ("M1", "M2", "M3", "M3opt", "F")
        res["v2"] = dict(all=summ(V, names), physical_pos=summ([r for r in V if r["cls"] == "pos"], names),
                         boundary_zero=summ([r for r in V if r["cls"] == "zero"], names),
                         stress_neg=summ([r for r in V if r["cls"] == "neg"], names))
        res["v2_by_class_and_B"] = {f"{c}|{'B' if b else 'empty'}": summ(v, names)
                                    for (c, b), v in by(V, lambda r: (r["cls"], r["B"])).items()}
        res["v2_by_B"] = {("B" if b else "empty"): summ(v, names) for b, v in by(V, lambda r: r["B"]).items()}
        st = {}
        for m in names:
            st[m] = {}
            for r in V:
                k = r["M"][m].get("stage", r["M"][m].get("status"))
                st[m][k] = st[m].get(k, 0) + 1
        res["v2_stages"] = st
    C.dump(res, "p35_audit.json")
    print(json.dumps({k: res[k] for k in ("classification", "neg_envs", "B_counts_by_class")}, indent=1))
    for k in ("physical_pos", "boundary_zero", "stress_neg", "all"):
        print(k, json.dumps(res["phase3"][k]))
    print(json.dumps(res["fallback_phase3"], indent=1))
