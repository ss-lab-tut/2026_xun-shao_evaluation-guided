"""封緘ゲートの検証 — 穴を塞げたか、既存パイプラインを壊していないか

検証項目:
  A. 2026-07-26 の slip（firstbest.solve_two_group へのパラメータ直渡し）が遮断されるか
  B. 他のパラメータ直渡し経路も遮断されるか
  C. 環境リスト取得口（env_split.test_envs）は従来どおり遮断されるか
  D. train / validation の値では一切遮断されないか（誤検知がないか）
  E. 正規の開封手順でのみ通るか（開封は別プロセスで確認し、本検証では開封しない）
"""
import numpy as np

import env_split as ES
import firstbest as FB
import hetero as H
import seal
import step4a_diagnosis as D4
import step4b_deepsets as D4B

ok = True


def expect_blocked(desc, fn):
    global ok
    try:
        fn()
    except seal.SealError as e:
        print(f"  [遮断 OK] {desc}")
        return
    except (PermissionError, ValueError):
        print(f"  [遮断 OK] {desc}（環境リスト側ゲート）")
        return
    ok = False
    print(f"  [!! 素通り] {desc}  ← 穴が残っている")


def expect_allowed(desc, fn):
    global ok
    try:
        fn()
        print(f"  [通過 OK] {desc}")
    except seal.SealError as e:
        ok = False
        print(f"  [!! 誤検知] {desc}\n      {str(e).splitlines()[0]}")


print("=" * 88)
print("封緘ゲート検証")
print("=" * 88)
print(f"\ntest 専用の値（env_split._TEST から自動導出）:")
mf = seal.manifest()
print(f"  N   : {sorted(mf['N'])}")
print(f"  DEGR: {sorted(mf['degr'])}")
print(f"  P_Y : {sorted(mf['py'])}")
print(f"  PZ  : {mf['pz'].tolist()}")

print("\nA. 2026-07-26 の slip を再現して遮断されるか")
expect_blocked("firstbest.solve_two_group(10,10, 0.02,0.18, 0.575,0.425)  ← 当時の呼び出し",
               lambda: FB.solve_two_group(10, 10, 0.02, 0.18, 0.575, 0.425))
expect_blocked("firstbest.solve_two_group(12,12, 0.02,0.18, 0.575,0.425)",
               lambda: FB.solve_two_group(12, 12, 0.02, 0.18, 0.575, 0.425))

print("\nB. その他のパラメータ直渡し経路")
expect_blocked("env_split.attributes(20, 0.08, 0.075)",
               lambda: ES.attributes(20, 0.08, 0.075))
expect_blocked("env_split.attributes(10, 0.10, 0.025)  ← Δ だけ test",
               lambda: ES.attributes(10, 0.10, 0.025))
expect_blocked("hetero.eval_sizek（degr に test 値）",
               lambda: H.eval_sizek(10, 4, np.full(10, 0.4),
                                    np.full(10, 0.18), np.full(10, 0.5)))
expect_blocked("hetero.eval_independent（P_Y に test 値）",
               lambda: H.eval_independent(10, np.full(10, 0.4),
                                          np.full(10, 0.1), np.full(10, 0.575)))
expect_blocked("hetero.eval_fixed（N が test 値）",
               lambda: H.eval_fixed(20, 6, np.full(20, 0.1), np.full(20, 0.5)))
expect_blocked("step4a.group_eval（test の PZ）",
               lambda: D4.group_eval(10, 4, 0.1, 0.5, 0.4, 0.4,
                                     pz=np.array([[0.75, 0.25], [0.30, 0.70]])))
expect_blocked("firstbest.solve_homogeneous(20)",
               lambda: FB.solve_homogeneous(20))
expect_blocked("step4b.torch_group_eval（degr に test 値）",
               lambda: D4B.torch_group_eval(10, 4, 0.02, 0.5,
                                            __import__("torch").tensor(0.4),
                                            __import__("torch").tensor(0.4)))

print("\nC. 環境リスト取得口")
expect_blocked("env_split.test_envs()", lambda: ES.test_envs())
expect_blocked("env_split.test_envs(unseal=True) 理由なし",
               lambda: ES.test_envs(unseal=True))

print("\nD. train / validation の値では遮断されないこと（誤検知チェック）")
for e in ES.train_envs()[:4] + ES.validation_envs():
    expect_allowed(f"attributes(N={e['N']}, Δ={e['delta']}, δy={e['delta_y']})",
                   (lambda ee: (lambda: ES.attributes(ee["N"], ee["delta"], ee["delta_y"])))(e))
expect_allowed("四腕の同質評価 hetero.eval_sizek(N=16)",
               lambda: H.eval_sizek(16, 8, H.pi_uniform(16, 8),
                                    np.full(16, 0.1), np.full(16, 0.5)))
expect_allowed("first-best 同質 N=16", lambda: FB.solve_homogeneous(16))
expect_allowed("first-best 二群 N=14（validation 値）",
               lambda: FB.solve_two_group(7, 7, 0.05, 0.15, 0.525, 0.475))
expect_allowed("実行時間計測に使うべき test 領域外の値（N=18, Δ=0.05, δy=0.025）",
               lambda: FB.solve_two_group(9, 9, 0.05, 0.15, 0.525, 0.475))

print("\n" + "=" * 88)
print(f"封緘ゲート検証: {'すべて期待どおり' if ok else '!! 問題あり'}")
print(f"現在の封緘状態: {'封緘中' if seal.is_sealed() else '!! 開封済み'}")
print("=" * 88)
