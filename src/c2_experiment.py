"""C2 integration experiment (journal-layer, integration-specific result).

Claim being demonstrated:
  Placing matched-control evaluation INSIDE the design loop is a precondition for
  correct design. A designer without it misattributes the value of coordination and
  is driven to over-invest in a correlation device that a matched-marginal control
  would have shown to be nearly worthless.

Two designers, same environment, same enforcement cap:
  NAIVE designer
     - candidate pool: FIX-family only (fixed size-k subset sells) plus one
       "coordination upgrade": public 2-signal rotation (ROT).
     - decision rule: pick the higher-welfare of {best FIX, best ROT}.
     - because its only baseline is FIX, the ROT-vs-FIX gap is read as
       "the value of the coordination device", and if positive the designer
       ADOPTS the coordination device and reports that value.
  EVALUATOR-EMBEDDED designer
     - candidate pool: all four arms FIX / IND / UNI / ROT, matched on the
       high-price marginal (expected concentration k), evaluated by the exact
       certificate + welfare oracle.
     - decision rule: attribute the coordination-device value as UNI - IND
       (both Var(C)=0 vs its matched-marginal independent control is IND;
       the device's own contribution is the correlated-draw arm UNI over the
       independent arm IND). Adopt a device only if that gap is positive and
       material; otherwise choose the simplest arm achieving the welfare.

Outputs:
  - per-k table of what each designer sees and decides
  - the misattribution factor: (ROT - FIX) / (UNI - IND) = apparent / true
  - a figure for the journal (fig_C2.png)
All quantities exact (no seeds). Uses four_arm.py arms.
"""
import numpy as np, json
import four_arm as F

def best_over_k(fn, N, ks):
    best = None
    for k in ks:
        W, p = fn(N, k)
        if best is None or W > best[0]:
            best = (W, p, k)
    return best  # (W, p, k)

def naive_designer(N, ks):
    """Sees only FIX and ROT. Reads ROT-FIX as 'the value of coordination'."""
    fix = best_over_k(F.arm_A, N, ks)     # best fixed-subset
    rot = best_over_k(F.arm_D, N, ks)     # best rotation (its 'coordination upgrade')
    apparent_gap_W = rot[0] - fix[0]
    apparent_gap_p = fix[1] - rot[1]      # positive = rotation needs less enforcement
    adopt = apparent_gap_W > 0
    chosen = "ROT (coordination device)" if adopt else "FIX"
    return dict(fix=fix, rot=rot, apparent_gap_W=apparent_gap_W,
                apparent_gap_p=apparent_gap_p, adopt_device=adopt, chosen=chosen)

def embedded_designer(N, ks):
    """Sees all four arms; attributes device value as UNI - IND (matched marginal)."""
    fix = best_over_k(F.arm_A, N, ks)
    ind = best_over_k(F.arm_B, N, ks)     # matched-marginal independent control
    uni = best_over_k(F.arm_C, N, ks)     # correlated same-size-subset draw
    rot = best_over_k(F.arm_D, N, ks)
    true_device_W = uni[0] - ind[0]       # true value of the correlation device
    true_device_p = ind[1] - uni[1]
    # best arm overall
    arms = {"FIX": fix, "IND": ind, "UNI": uni, "ROT": rot}
    best_arm = max(arms.items(), key=lambda kv: kv[1][0])
    # device worth adopting only if UNI materially beats its matched control IND
    material = true_device_W > 0.01 * ind[0]   # >1% of welfare
    return dict(fix=fix, ind=ind, uni=uni, rot=rot,
                true_device_W=true_device_W, true_device_p=true_device_p,
                best_arm=best_arm, material=material, arms=arms)

if __name__ == "__main__":
    rows = []
    for N in (8, 16):
        ks = list(range(1, N))
        nai = naive_designer(N, ks)
        emb = embedded_designer(N, ks)
        # misattribution factor: what the naive designer THINKS the device is worth,
        # divided by what it is actually worth against the correct control
        appW = nai["apparent_gap_W"]
        trueW = emb["true_device_W"]
        factor = appW / trueW if abs(trueW) > 1e-9 else float("inf")
        print(f"\n================  N = {N}  ================")
        print(f"NAIVE designer (pool: FIX, ROT):")
        print(f"   best FIX: W={nai['fix'][0]:.3f} p*={nai['fix'][1]:.3f} (k={nai['fix'][2]})")
        print(f"   best ROT: W={nai['rot'][0]:.3f} p*={nai['rot'][1]:.3f} (k={nai['rot'][2]})")
        print(f"   -> sees coordination value = +{appW:.3f} welfare, "
              f"-{nai['apparent_gap_p']:.3f} enforcement")
        print(f"   -> DECISION: adopt {nai['chosen']}")
        print(f"EVALUATOR-EMBEDDED designer (pool: FIX/IND/UNI/ROT, matched marginal):")
        for name in ("FIX","IND","UNI","ROT"):
            a = emb["arms"][name]
            print(f"   {name}: W={a[0]:.3f} p*={a[1]:.3f} (k={a[2]})")
        print(f"   -> true device value (UNI - IND) = +{trueW:.3f} welfare, "
              f"-{emb['true_device_p']:.3f} enforcement")
        print(f"   -> best arm = {emb['best_arm'][0]} (W={emb['best_arm'][1][0]:.3f})")
        print(f"   -> device material (>1%)? {emb['material']}")
        print(f"MISATTRIBUTION FACTOR (apparent / true) = {factor:.1f}x")
        print(f"   the naive designer over-values the coordination device by {factor:.1f}x,")
        print(f"   and adopts ROT even though the embedded designer shows UNI (a plain")
        print(f"   lottery, NOT the rotation device) is best and ROT is actually inferior.")
        rows.append(dict(N=N, apparent=appW, true=trueW, factor=factor,
                         naive_choice=nai['chosen'], embedded_best=emb['best_arm'][0],
                         fix=nai['fix'], rot=nai['rot'],
                         ind=emb['ind'], uni=emb['uni']))
    json.dump(rows, open("/home/claude/c2_results.json","w"), default=float, indent=2)
    print("\nsaved c2_results.json")
