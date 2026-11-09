"""例題6：事前登録した test の判定結果（凍結済み）を読む。新しい計算はしない。

research/paper1/inputs/results_step5.json（旧研究の test の結果）から、各 test 環境の手設計・許容値・学習した方式（diagnosis）・U_c を表示する。
k/N ≈ 0.70 の環境では、U_c が手設計を 3% 以上上回り（+3.13〜+3.46%）、
学習した方式は許容値を大きく超えている。
"""
import json

import _path

rows = json.load(open(_path.ROOT / "research" / "paper1" / "inputs" / "results_step5.json"))
print(" N  k     Δ  手設計 W   手設計 p*   許容値   学習 W    学習 p*   U_c の改善")
for r in rows:
    d = r["diagnosis"]
    gain_c = (r["W_c"] / r["W_hd"] - 1) * 100
    print(f"{r['N']:2d} {r['k']:2d}  {r['delta']:.2f}  {r['W_hd']:8.4f}  {r['p_hd']:8.4f}  "
          f"{r['cap']:7.4f}  {d['W']:8.4f}  {d['p']:8.4f}   {gain_c:+.2f}%")
