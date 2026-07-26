"""test 封緘ゲート（値レベル）

背景: 従来の封緘は env_split.test_envs() という「環境リストの取得口」にしか掛かって
おらず、firstbest.solve_two_group 等へパラメータを直接渡す経路が空いていた。
実際 2026-07-26 に、実行時間計測の際にその経路で test 領域の first-best 値を
偶発的に観測した（CHANGELOG_spec.md に自己申告済み）。

設計方針: **manifest との完全一致ではなく、test 専用の「値」への接触を検査する。**
理由: 当該 slip は N=20/24・Δ=0.08・δy=0.075 を使いつつ価格遷移 PZ は train のもの
だったため、環境の完全一致照合では捕捉できなかった。したがって

    N ∈ {20, 24} / DEGR ∈ {0.00, 0.02, 0.18, 0.20} / P_Y ∈ {0.425, 0.575} / PZ = test PZ

のいずれか一つにでも触れたら遮断する（保守側に倒す）。train/validation で使う値とは
一切衝突しない（train: DEGR∈{0.04..0.16}, P_Y∈{0.45,0.55}; validation: DEGR∈{0.05,0.15},
P_Y∈{0.475,0.525}）。

開封は step5 で env_split.test_envs(unseal=True, reason=...) を呼んだときのみ。
"""
import numpy as np

_UNSEALED = False
_ROUND = 12


class SealError(PermissionError):
    """test 領域の値に触れようとしたときに送出される。"""


def _mk(vals):
    return frozenset(round(float(v), _ROUND) for v in vals)


# --- test 専用の値（env_split._TEST から導出。ここが単一の真実） ---
def _manifest():
    import environments as ES
    t = ES._TEST
    degr, py = set(), set()
    for d in t["delta"]:
        degr.add(ES.DEGR0 - d)
        degr.add(ES.DEGR0 + d)
    for dy in t["delta_y"]:
        py.add(ES.PY0 + dy)
        py.add(ES.PY0 - dy)
    return dict(N=_mk({n for n, _ in t["Nk"]}),
                degr=_mk(degr), py=_mk(py),
                delta=_mk(t["delta"]), delta_y=_mk(t["delta_y"]),
                pz=np.asarray(t["pz"], dtype=float))


_MF = None


def manifest():
    global _MF
    if _MF is None:
        _MF = _manifest()
    return _MF


def unseal(reason):
    global _UNSEALED
    _UNSEALED = True
    print(f"[!! SEAL] test 領域を開封しました: {reason}")


def is_sealed():
    return not _UNSEALED


def _hits(vals, allowed):
    if vals is None:
        return []
    arr = np.atleast_1d(np.asarray(vals, dtype=float)).ravel()
    return [float(v) for v in arr if round(float(v), _ROUND) in allowed]


def check(where="", N=None, degr=None, py=None, pz=None,
          delta=None, delta_y=None):
    """test 専用の値に触れていないか検査する。触れていれば SealError。"""
    if _UNSEALED:
        return
    mf = manifest()
    bad = []
    for nm, vals, allowed in (("N", N, mf["N"]), ("DEGR", degr, mf["degr"]),
                              ("P_Y", py, mf["py"]), ("Δ", delta, mf["delta"]),
                              ("δy", delta_y, mf["delta_y"])):
        h = _hits(vals, allowed)
        if h:
            bad.append(f"{nm}={sorted(set(h))}")
    if pz is not None:
        a = np.asarray(pz, dtype=float)
        if a.shape == mf["pz"].shape and np.allclose(a, mf["pz"], atol=1e-12):
            bad.append("PZ=test の価格遷移")
    if bad:
        raise SealError(
            f"test 領域の値に触れました（{where}）: {', '.join(bad)}。\n"
            "  spec §4 / 指示書 §5-2 により step5 の最終評価まで参照できません。\n"
            "  実行時間計測などは test 領域外の値（例 N=18, Δ=0.05, δy=0.025）を使ってください。\n"
            "  正規の開封は env_split.test_envs(unseal=True, reason=...) の 1 回のみです。")


def check_two_group(nL, nH, degr_L, degr_H, py_L, py_H, where=""):
    check(where=where, N=nL + nH, degr=[degr_L, degr_H], py=[py_L, py_H])
