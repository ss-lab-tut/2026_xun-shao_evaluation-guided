"""Phase 4.2, Step 3: rules compared in the exact Markov evaluator (reports/phase42_comparative_results.md).

Environments: N = 20, Delta = 0.03, k/N in {0.3, 0.5, 0.7}; stationary p_g and P_Z from the Ausgrid /
AEMO calibration; two price / cost settings (phase4: pi_1/pi_0 = 1.29, c_b = 1.4; model_prices:
pi = (1, 2.6), c_b = 1.4); lag-1 autocorrelation rho_g = lam * rho_hat_g, lam in {0, 0.5, 1, 1.5}
(lam = 0: independent; lam = 1: estimated, rho_hat = (0.31, 0.46)).
Rules:
  original class (no history): UNI, HAND, M2, M3, F = the Stage A mechanisms (designed for
      independent y with the same p_g);
  history refinements: X+H1 (X+H0) = the same per-type lottery, within each type (g, y) households
      with y_prev = 1 (0) first;
  priority rules: all lexicographic orders over subsets of (g, y_prev, y) (78; the 12 that do not use
      y_prev are the same-information comparison).
Enforcement level in the Markov model: pbar_M = cap(p*_HAND) with p* from the Markov evaluator.
Reference = best evaluated rule meeting pbar_M (a restricted search, not a proven optimum).
Writes results/p42_compare.json."""
import json
import pathlib
import sys
import time
from itertools import product

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import calib as CA      # noqa: E402
import common as C      # noqa: E402
import markov_eval as ME  # noqa: E402
from p42_validate import RHO, load_mechs  # noqa: E402

PRICES = {"phase4": C.RES / "p4_mechs_all.json", "model_prices": C.RES / "p41_mechs_model_prices.json"}
LAMS = (0.0, 0.5, 1.0, 1.5)


def run_env(E_, ms, lam):
    P = E_["env"]["params"]
    rows = {}
    with CA.patched(P["ratio"], P["c_buy"]):
        env = CA.make_env(20, E_["env"]["k"], E_["env"]["delta"], P["pL"], P["pH"], P["PZ"])
        a, b = zip(*(ME.markov_params(p, lam * r) for p, r in zip((P["pL"], P["pH"]), RHO)))
        me = ME.MarkovEnv(env, a, b)
        cands = {}
        for name in ("UNI", "HAND", "M2", "M3", "F"):
            cands[name] = ("original", ME.Lottery4(me, ms[name]))
            if name != "UNI":
                cands[name + "+H1"] = ("refined", ME.Lottery4History(me, ms[name], 1))
                cands[name + "+H0"] = ("refined", ME.Lottery4History(me, ms[name], 0))
        hist = ME.lexicographic_rules(True)
        nohist = {r.label for r in ME.lexicographic_rules(False)}
        for r in hist:
            cands["prio:" + r.label] = ("prio_nohist" if r.label in nohist else "prio_hist", r)
        for name, (cls, M) in cands.items():
            t0 = time.perf_counter()
            ev = ME.evaluate(me, M)
            rows[name] = dict(cls=cls, W=ev["W"], p=ev["p"], binding=list(map(str, ev["binding"])),
                              P_empty_given_sell=ev["P_empty_given_sell"], P_charged=ev["P_charged"],
                              w_L=ev["L"]["w"], w_H=ev["H"]["w"], seconds=time.perf_counter() - t0)
    hand = rows["HAND"]
    pbar = C.cap_of(hand["p"])
    for r in rows.values():
        r["meets"] = bool(r["p"] <= pbar + 1e-12)
        r["G_vs_hand"] = (r["W"] - hand["W"]) / abs(hand["W"])
        r["dW_per_DER"] = (r["W"] - hand["W"]) / 20

    def best(pred):
        ok = [(n, r) for n, r in rows.items() if pred(n, r) and r["meets"]]
        return max(ok, key=lambda t: t[1]["W"])[0] if ok else None
    sel = dict(best_original=best(lambda n, r: r["cls"] == "original"),
               best_refined=best(lambda n, r: r["cls"] == "refined"),
               best_prio_nohist=best(lambda n, r: r["cls"] == "prio_nohist"),
               best_prio_hist=best(lambda n, r: r["cls"] in ("prio_hist", "prio_nohist")),
               reference=best(lambda n, r: True),
               best_unconstrained=max(rows, key=lambda n: rows[n]["W"]))
    return dict(a=a, b=b, rho=[lam * r for r in RHO], pbar_M=pbar, p_hand_iid_pbar=E_["pbar"], rows=rows, selected=sel)


if __name__ == "__main__":
    t0 = time.process_time()
    out = {}
    for pname, path in PRICES.items():
        mechs = load_mechs(path)
        for key, (E_, ms) in mechs.items():
            for lam in LAMS:
                r = run_env(E_, ms, lam)
                out[f"{pname}|{key}|lam={lam}"] = r
                R, s = r["rows"], r["selected"]
                f = lambda n: "%s %+.4f%s" % (n, 100 * R[n]["G_vs_hand"], "" if R[n]["meets"] else "!") if n else "None"
                print(pname, key, lam, "| M3", f("M3"), "| M3+H1", f("M3+H1"), "| best_orig", f(s["best_original"]),
                      "| best_ref", f(s["best_refined"]), "| prio_nohist", f(s["best_prio_nohist"]), "| prio_hist", f(s["best_prio_hist"]),
                      "| REF", f(s["reference"]), "| emptySELL M3 %.2f M3+H1 %.2f" % (R["M3"]["P_empty_given_sell"], R["M3+H1"]["P_empty_given_sell"]), flush=True)
    C.dump(dict(rows=out, cpu_seconds=time.process_time() - t0), "p42_compare.json")
