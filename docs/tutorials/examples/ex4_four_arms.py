"""例題4：同質環境（N = 8, k = 5）で FIX・IND・UNI・ROT を比べる。

値は research/paper1/inputs/results_step3a_four_arm.json と一致する
（FIX 4.126 / 1.839、IND 4.525 / 1.251、UNI 4.593 / 1.218、ROT 4.520 / 1.317）。
"""
import _path  # noqa: F401
import json

import numpy as np

import evaluator as H

N, k = 8, 5
degr = np.full(N, 0.10)
py = np.full(N, 0.5)

rows = {
    "FIX": H.eval_fixed(N, k, degr, py),                          # いつも同じ 5 軒
    "IND": H.eval_independent(N, np.full(N, k / N), degr, py),     # 各家庭が独立に確率 5/8
    "UNI": H.eval_sizek(N, k, H.pi_uniform(N, k), degr, py),       # 毎期くじ引きでちょうど 5 軒
}
for name, (W, p_star) in rows.items():
    print(f"{name}:  W = {W:.3f}   p* = {p_star:.3f}")

# ROT は、公開の当番信号（毎期独立に 0 か 1）で 2 組の当番を交替させる方式。
# 毎期ちょうど k 軒を選ぶので、四方式と同じく周辺確率だけで W と p* が決まる。
W, p_star = H.eval_sizek(N, k, H.pi_rotation(N, k), degr, py)
print(f"ROT:  W = {W:.3f}   p* = {p_star:.3f}")

# 保存済みの結果（research/paper1/inputs/results_step3a_four_arm.json）と照合する
d = json.load(open(_path.ROOT / "research" / "paper1" / "inputs" / "results_step3a_four_arm.json"))["8"]
print("保存値:", {a: (round(d[a][str(k)]["W"], 3), round(d[a][str(k)]["p"], 3))
                  for a in ("FIX", "IND", "UNI", "ROT")})
