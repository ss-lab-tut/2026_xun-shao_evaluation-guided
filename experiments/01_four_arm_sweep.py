"""step3(a) — 四腕 FIX/IND/UNI/ROT の全 k 走査（同質環境、§2 数値の再確認）

指示書 §2 の確定値:
  N=8 : FIX 4.173 / IND 4.525 (p*1.251) / UNI 4.593 (p*1.218) / ROT 4.532 (p*1.371)
  N=16: FIX 8.345 / IND 9.118 / UNI 9.187 / ROT 9.070
  UNI が両目的(W大・p*小)で IND を全 k で支配
  k=N/2 で ROT == UNI
これは再発見でなく再確認。数値が合うことを確かめる。
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import json
import time

import paths
import numpy as np

import four_arm as F

EXPECTED = {
    8:  dict(FIX=4.173, IND=4.525, UNI=4.593, ROT=4.532),
    16: dict(FIX=8.345, IND=9.118, UNI=9.187, ROT=9.070),
}
ARMS = [("FIX", F.arm_A), ("IND", F.arm_B), ("UNI", F.arm_C), ("ROT", F.arm_D)]


def sweep(N):
    rows = {}
    for name, fn in ARMS:
        rows[name] = {}
        for k in range(1, N):
            t0 = time.time()
            W, p = fn(N, k)
            rows[name][k] = dict(W=float(W), p=float(p), sec=time.time() - t0)
    return rows


def main():
    out = {}
    for N in (8, 16):
        print(f"\n{'='*78}\nN={N}: 四腕 全 k 走査\n{'='*78}")
        rows = sweep(N)
        out[N] = rows
        hdr = f"{'k':>3} | " + " | ".join(f"{n:>8}{'p*':>9}" for n, _ in ARMS)
        print(hdr)
        for k in range(1, N):
            print(f"{k:>3} | " + " | ".join(
                f"{rows[n][k]['W']:>8.4f}{rows[n][k]['p']:>9.4f}" for n, _ in ARMS))

        print(f"\n-- 族内最良 (W最大) と §2 確定値の突合 --")
        for name, _ in ARMS:
            kbest = max(rows[name], key=lambda k: rows[name][k]["W"])
            Wb, pb = rows[name][kbest]["W"], rows[name][kbest]["p"]
            exp = EXPECTED[N][name]
            d = abs(Wb - exp)
            flag = "OK" if d < 1e-3 else "MISMATCH"
            print(f"  {name}: k*={kbest}  W={Wb:.4f} p*={pb:.4f} "
                  f"| §2={exp} 差={d:.2e} [{flag}]")

        # UNI が IND を全 k で支配（W 大 かつ p* 小）
        dom = all(rows["UNI"][k]["W"] > rows["IND"][k]["W"] and
                  rows["UNI"][k]["p"] < rows["IND"][k]["p"] for k in range(1, N))
        worst_dW = min(rows["UNI"][k]["W"] - rows["IND"][k]["W"] for k in range(1, N))
        worst_dp = min(rows["IND"][k]["p"] - rows["UNI"][k]["p"] for k in range(1, N))
        print(f"  UNI が IND を全 k で支配: {dom}  "
              f"(最小 ΔW={worst_dW:.2e}, 最小 Δp*={worst_dp:.2e})")

        # k=N/2 で ROT == UNI
        kh = N // 2
        dW = abs(rows["ROT"][kh]["W"] - rows["UNI"][kh]["W"])
        dp = abs(rows["ROT"][kh]["p"] - rows["UNI"][kh]["p"])
        print(f"  k=N/2 で ROT==UNI: dW={dW:.2e} dp*={dp:.2e} "
              f"[{'OK' if max(dW, dp) < 1e-12 else 'MISMATCH'}]")

    with open(paths.RESULTS / "01_four_arm.json", "w") as f:
        json.dump(out, f, indent=1)
    print("\n-> 01_four_arm.json")


if __name__ == "__main__":
    main()
