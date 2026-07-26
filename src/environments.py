"""環境パラメータ単位の分割（spec §4）— **凍結**

異質性の型（凍結・step5 まで変更しない）:
  二群構造。低費用群 L と高費用群 H を等分（n_L = n_H = N/2）。
    DEGR_L = DEGR0 - Δ,  DEGR_H = DEGR0 + Δ      （Δ = 異質性強度）
    P_Y,L  = PY0  + δ_y, P_Y,H  = PY0  - δ_y
  DEGR0 = synthesis.DEGR = 0.10, PY0 = synthesis.PY = 0.5

分割（spec §4「主判定 OOD = 同一の問題構造を保った外挿」）:
  train      : 学習に使う環境
  validation : 手設計代表（β, (k_L,k_H)）と DL のハイパラを決める唯一の環境
  test       : **完全未見。step5 で一度だけ開封**。未見 N・未見 k/N・強度外挿・
               価格遷移変更を同時に含む

運用上の縛り: test 環境は step3 の手設計チューニングでも覗かない。
本モジュールは test 環境の取得に明示的なゲート（unseal=True）を要求し、
既定では例外を投げる。
"""
import numpy as np

import seal
import synthesis as S

DEGR0 = S.DEGR
PY0 = S.PY

# ---- 凍結された分割（結果を見て変更しない） ----
TRAIN = dict(
    Nk=[(8, 2), (8, 4), (8, 6), (12, 3), (12, 6), (12, 9)],
    delta=[0.02, 0.04, 0.06],
    delta_y=[0.0, 0.05],
    pz=None,                      # 既定 S.PZ
)
VALIDATION = dict(
    Nk=[(10, 4), (10, 6), (14, 5), (14, 9)],     # 未見 N と未見 k/N
    delta=[0.03, 0.05],
    delta_y=[0.025],
    pz=None,
)
_TEST = dict(
    Nk=[(20, 6), (20, 14), (24, 7), (24, 17)],   # 未見 N・未見 k/N
    delta=[0.08, 0.10],                          # 強度の範囲外（外挿）
    delta_y=[0.075],
    pz=np.array([[0.75, 0.25], [0.30, 0.70]]),   # 価格遷移の変更
)

_TEST_OPENED = False


def attributes(N, delta, delta_y):
    """二群の属性ベクトルを返す。i < N/2 が低費用群 L。"""
    seal.check("env_split.attributes", N=N, delta=delta, delta_y=delta_y)
    assert N % 2 == 0, "二群等分のため N は偶数"
    nL = N // 2
    degr = np.array([DEGR0 - delta] * nL + [DEGR0 + delta] * (N - nL))
    py = np.array([PY0 + delta_y] * nL + [PY0 - delta_y] * (N - nL))
    assert (degr >= 0).all() and (0 < py).all() and (py < 1).all()
    group = np.array([0] * nL + [1] * (N - nL))     # 0=L, 1=H
    return degr, py, group


def _expand(spec):
    out = []
    for (N, k) in spec["Nk"]:
        for d in spec["delta"]:
            for dy in spec["delta_y"]:
                out.append(dict(N=N, k=k, delta=d, delta_y=dy, pz=spec["pz"]))
    return out


def train_envs():
    return _expand(TRAIN)


def validation_envs():
    return _expand(VALIDATION)


def test_envs(unseal=False, reason=""):
    """test 環境。step5 の最終評価でのみ unseal=True で開封する。

    ここは「環境リストの取得口」であり、値レベルの封緘は seal.py が担う。
    正規の開封はこの関数経由のみで、両方のゲートを同時に解除する。
    """
    global _TEST_OPENED
    if not unseal:
        raise PermissionError(
            "test 環境は封緘中です。spec §4 / 指示書 §5-2 により step5 の最終評価まで "
            "参照できません。開封は unseal=True と理由の明示が必要です。")
    if not reason:
        raise ValueError("開封には理由の明示が必要です（reason=...）。")
    _TEST_OPENED = True
    seal.unseal(reason)                      # 値レベルのゲートも同時に解除
    print(f"[!!] test 環境を開封しました: {reason}")
    return _expand(_TEST)


def describe():
    tr, va = train_envs(), validation_envs()
    print("環境分割（凍結）")
    print(f"  train      : {len(tr):3d} 環境  N={sorted({e['N'] for e in tr})} "
          f"Δ={TRAIN['delta']} δy={TRAIN['delta_y']}")
    print(f"  validation : {len(va):3d} 環境  N={sorted({e['N'] for e in va})} "
          f"Δ={VALIDATION['delta']} δy={VALIDATION['delta_y']}")
    print(f"  test       : 封緘中（step5 で開封）")


if __name__ == "__main__":
    describe()
