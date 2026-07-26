"""step4b(c) — 拘束点分析: なぜ y 条件は p* を悪化させるのか

p* は「一段逸脱利得の最大値」なので、必ずどこかの
    (群 g, 蓄電 x, レジーム z, 自分の発電 y, 推薦 rec, 逸脱先 a=1-rec)
の組で決まっている。その組を、
    - 手設計代表（y 非依存、π_{g,0} = π_{g,1}）
    - 無制約上限 U を達成する π（y 条件あり、π_{g,0} >> π_{g,1}）
の両方で特定して比較し、「y=0 優先がどの状態の誰の誘惑を跳ね上げるのか」を示す。

test は触らない。validation 環境のみ。
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import json

import paths
import numpy as np

import environments as ES
import evaluator as H
import synthesis as S

LBL_X = {0: "空", 1: "充電済"}
LBL_A = {H.HOLD: "HOLD", H.SELL: "SELL"}


def deviation_table(N, k, degr_i, py_i, pi0, pi1, pz=None):
    """1 台の DER について、全 (x,z,y,rec) の一段逸脱利得を列挙して返す。"""
    pz = S.PZ if pz is None else pz
    rp = np.array([[0.0, 0.0], [pi0, pi1]])

    def base(a, x, z, C):
        if a == H.SELL:
            return S.PI[z] - 2 * S.KAPPA * (C / N) - (degr_i if x == 1 else S.C_BUY)
        return S.V_HOLD

    # C_{-i}: z=1 では rec=SELL -> k-1, rec=HOLD -> k。z=0 では 0
    ER = {}
    for z in range(2):
        for rec in (H.HOLD, H.SELL):
            cmi = (k - 1 if rec == H.SELL else k) if z == 1 else 0
            for a in (H.HOLD, H.SELL):
                C = cmi + (1 if a == H.SELL else 0)
                for x in range(2):
                    ER[(z, rec, x, a)] = base(a, x, z, C) - S.charge(C, N)

    def wt(z, y, rec):
        py = py_i if y == 1 else 1 - py_i
        return py * (rp[z, y] if rec == H.SELL else 1 - rp[z, y])

    idx = lambda x, z: 2 * x + z
    A = np.eye(4)
    b = np.zeros(4)
    for x in range(2):
        for z in range(2):
            r = idx(x, z)
            for y in (0, 1):
                for rec in (H.HOLD, H.SELL):
                    w = wt(z, y, rec)
                    if w < 1e-15:
                        continue
                    b[r] += w * ER[(z, rec, x, rec)]
                    x2 = S.next_x(rec, x, y)
                    for z2 in range(2):
                        A[r, idx(x2, z2)] -= w * S.GAMMA_D * pz[z, z2]
    Vf = np.linalg.solve(A, b).reshape(2, 2)

    rows = []
    for x in range(2):
        for z in range(2):
            for y in (0, 1):
                for rec in (H.HOLD, H.SELL):
                    if wt(z, y, rec) < 1e-15:
                        continue

                    def val(a):
                        x2 = S.next_x(a, x, y)
                        return ER[(z, rec, x, a)] + S.GAMMA_D * float(pz[z] @ Vf[x2])
                    gain = val(1 - rec) - val(rec)
                    rows.append(dict(x=x, z=z, y=y, rec=rec, dev=1 - rec, gain=gain,
                                     prob=wt(z, y, rec)))
    rows.sort(key=lambda r: -r["gain"])
    return rows


def describe(rows, top=2):
    out = []
    for r in rows[:top]:
        out.append(f"[{LBL_X[r['x']]}, z={r['z']}, y={r['y']}, 推薦={LBL_A[r['rec']]}"
                   f" → 逸脱={LBL_A[r['dev']]}] 利得={r['gain']:.5f}")
    return out


def main():
    res4a = json.load(open(paths.RESULTS / "03_class_ceiling.json"))
    res4a2 = json.load(open(paths.RESULTS / "04_certified_ceiling.json"))
    frozen = json.load(open(paths.ARTIFACTS / "frozen_hand_design.json"))
    beta_star = frozen["beta_star"]

    print("=" * 100)
    print("step4b(c) — 拘束点分析: p* を決めている (群, 蓄電, z, y, 推薦, 逸脱) の組")
    print("=" * 100)

    summary = {"hd": {}, "U": {}}
    for r4a, r4a2 in zip(res4a, res4a2):
        e = r4a["env"]
        N, k, d, dy = e["N"], e["k"], e["delta"], e["delta_y"]
        degr, py, group = ES.attributes(N, d, dy)
        nL, nH = N // 2, N - N // 2
        pz = S.PZ if e["pz"] is None else e["pz"]

        pia = H.pi_attribute_weighted(N, k, degr, beta_star)
        hd_pi = np.array([pia[0], pia[0], pia[-1], pia[-1]])
        u_pi = np.array(r4a["pi_u"])

        print(f"\n  N={N} k={k} Δ={d:.2f}")
        for tag, pi in (("手設計代表", hd_pi), ("上限 U (y条件)", u_pi)):
            best = None
            for gi, (nm, dg, pg) in enumerate([("L", degr[0], py[0]),
                                               ("H", degr[-1], py[-1])]):
                rows = deviation_table(N, k, dg, pg, pi[2 * gi], pi[2 * gi + 1], pz)
                if best is None or rows[0]["gain"] > best[1][0]["gain"]:
                    best = (nm, rows)
            g, rows = best
            key = "hd" if tag == "手設計代表" else "U"
            summary[key].setdefault((rows[0]["x"], rows[0]["z"], rows[0]["y"],
                                     rows[0]["rec"]), 0)
            summary[key][(rows[0]["x"], rows[0]["z"], rows[0]["y"], rows[0]["rec"])] += 1
            print(f"    {tag:<14} π=({pi[0]:.3f},{pi[1]:.3f},{pi[2]:.3f},{pi[3]:.3f})"
                  f"  p*={rows[0]['gain']:.5f}  拘束点: 群{g} "
                  + describe(rows, 1)[0])
            print(f"      次点: 群{g} " + describe(rows, 2)[1])

    print("\n" + "=" * 100)
    print("拘束点の分布（8 validation 環境）")
    print("=" * 100)
    for key, nm in (("hd", "手設計代表"), ("U", "上限 U（y 条件あり）")):
        print(f"  {nm}:")
        for (x, z, y, rec), c in sorted(summary[key].items(), key=lambda kv: -kv[1]):
            print(f"    [{LBL_X[x]}, z={z}, y={y}, 推薦={LBL_A[rec]} "
                  f"→ 逸脱={LBL_A[1-rec]}] : {c}/8 環境")


if __name__ == "__main__":
    main()
