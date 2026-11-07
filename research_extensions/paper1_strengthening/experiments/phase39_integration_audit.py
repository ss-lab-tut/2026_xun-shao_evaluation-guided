"""Phase 3.9 integration audit (2026-11-07): checks made before Proposition 9 entered the manuscript
(reports/phase39_integration_audit.md). Writes results/phase39_integration_audit.json; no saved result
is overwritten and no experiment of earlier phases is rerun.

  1. Symbolic identities (sympy): lambda_g = d w^ext / d pbar = zeta1 s (1 - chi/(1 - eps b))^2,
     its split into zeta1 s + dK/dpbar + (-dH/dpbar), and d sigma / d pbar = zeta1.
  2. Persistence of the regime in a neighbourhood: for the 96 pool environments at the Method 3 level,
     the regime of Theorem A / Proposition B at pbar + delta, delta in +-{1e-6, 1e-5, 1e-4, 1e-3}.
  3. tau-clipped cases: dU/dpbar > zeta1 k observed, and the a-priori sufficient condition
     sum_g n_g f_g >= |tau'| zeta1 max_g Psi_g chi_g^2 / u_g^2 (Proposition 9(i) of the manuscript)."""
import json
import pathlib
import sys
import time

import sympy as sp

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
import common as C              # noqa: E402
import enf as E                 # noqa: E402
import enforcement_value as V   # noqa: E402
import locus as LC              # noqa: E402

M3_MARGIN = 1e-6
DELTAS = (-1e-3, -1e-4, -1e-5, -1e-6, 1e-6, 1e-5, 1e-4, 1e-3)
T0 = time.process_time()


def symbolic():
    z1, cbd, eps, ge, c11, s, A0, A1, pbar = sp.symbols("zeta1 cbd eps ge c11 s A0 A1 pbar", positive=True)
    Psi = c11 - pbar
    gth = Psi / cbd                      # gamma * theta
    chi = 1 - eps / ge                   # ge = gamma * e
    b = 1 / ge - s / gth                 # binding locus
    Dn = 1 - eps * b
    w = A0 + A1 * s + cbd * z1 * s * (1 - eps * s / Dn)      # Lemma 3 + welfare decomposition
    lam = z1 * s * (1 - chi / Dn) ** 2
    f = 2 * z1 * Psi * (-chi) / (cbd * eps)
    R = z1 * chi ** 2 * (2 * Psi / (cbd * eps * Dn) + s / Dn ** 2)
    H = z1 * Psi ** 2 * chi ** 2 / (cbd * eps * Dn)
    K = A0 + z1 * Psi ** 2 * chi / (cbd * eps)
    slope = A1 + z1 * (cbd - Psi)
    z = lambda e: sp.simplify(e) == 0
    return {"dw_dpbar_equals_lambda": z(sp.diff(w, pbar) - lam),
            "lambda_equals_lead_first_rem": z(lam - (z1 * s + f + R)),
            "w_equals_K_plus_slope_s_minus_H": z(w - (K + slope * s - H)),
            "dK_dpbar_equals_f": z(sp.diff(K, pbar) - f),
            "minus_dH_dpbar_equals_R": z(-sp.diff(H, pbar) - R),
            "dslope_dpbar_equals_zeta1": z(sp.diff(slope, pbar) - z1)}


def pool():
    nu = [r for r in json.load(open(C.RES / "p35_numerics.json"))["rows"] if r["set"] != "timing"]
    rows = []
    for r in nu:
        env = C.make_env(*r["env"])
        groups = E.env_groups(env)
        pb = r["pbar"] - M3_MARGIN
        R0 = V.regime(env, pb, groups)
        tb, q = V.balance(env, groups)
        kinds = {str(d): V.regime(env, pb + d, groups)["kind"] for d in DELTAS}
        rec = dict(set=r["set"], env=r["env"], d_L=r["d_L"], pbar=pb, kind=R0["kind"], q=q,
                   q_minus_pbar=q - pb, kinds=kinds, C1p=R0["C1p"], C2p=R0["C2p"], L=R0["L"],
                   S_ok=R0.get("S_ok"), dU=R0["dU"], zeta1k=R0["zeta1k"],
                   persist={str(d): kinds[str(d)] == R0["kind"] for d in DELTAS})
        if R0["kind"] in ("both_bind_clip_tauL", "both_bind_clip_tauH"):
            g = 0 if R0["kind"].endswith("L") else 1
            tp = V.tau_prime(env, groups, g, R0["tauL"] if g == 0 else R0["tauH"])
            Ls = [LC.Locus(Gr, pb) for Gr in groups]
            cmax = max(L.z1 * L.Psi1 * L.kappa ** 2 / (1 - L.eps * (1 - L.p)) ** 2 for L in Ls)
            rec.update(first=R0["first"], clip_extra=R0["dU_extra"], tau_prime=tp,
                       clip_bound=abs(tp) * cmax, sufficient=R0["first"] >= abs(tp) * cmax,
                       above_zeta1k=R0["dU"] > R0["zeta1k"])
        rows.append(rec)
        print(r["set"], r["env"][:2], R0["kind"], all(rec["persist"].values()), flush=True)
    return rows


if __name__ == "__main__":
    out = dict(symbolic=symbolic())
    print(out["symbolic"])
    out["pool"] = pool()
    P = out["pool"]
    clip = [r for r in P if "clip_tau" in r["kind"]]
    out["summary"] = dict(
        n=len(P), kinds={k: sum(r["kind"] == k for r in P) for k in sorted({r["kind"] for r in P})},
        persist_all_deltas=sum(all(r["persist"].values()) for r in P),
        persist_pm1e5=sum(r["persist"]["-1e-05"] and r["persist"]["1e-05"] for r in P),
        not_persist=[(r["set"], r["env"][:2], r["kind"], {d: k for d, k in r["kinds"].items() if k != r["kind"]})
                     for r in P if not all(r["persist"].values())],
        conditions_all=all(r["C1p"] and r["C2p"] and r["L"] and r["S_ok"] for r in P),
        tau_clip_n=len(clip), tau_clip_above_zeta1k=sum(r["above_zeta1k"] for r in clip),
        tau_clip_sufficient=sum(r["sufficient"] for r in clip),
        tau_clip_max_bound_over_first=max((r["clip_bound"] / r["first"] for r in clip), default=None),
        cpu_s=time.process_time() - T0)
    print(json.dumps(out["summary"], indent=1, default=float))
    p = C.RES / "phase39_integration_audit.json"
    assert not p.exists(), "refusing to overwrite " + str(p)
    json.dump(out, open(p, "w"), indent=1, default=float)
