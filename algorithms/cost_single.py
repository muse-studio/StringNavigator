
"""単音の押弦コスト・遷移コストを計算する。"""

import math
from functools import lru_cache

from algorithms.cost_parameters import PARAMS
from generators.state_generator import STRINGS, FINGERS, finger_offset


# コストパラメータの更新

def update_cost_parameters(new_params):
    """パラメータを更新し、関連するキャッシュを削除する。"""
    unknown_keys = set(new_params) - set(PARAMS)

    if unknown_keys:
        raise ValueError(f"不明なパラメータ: {sorted(unknown_keys)}")

    for key, value in new_params.items():
        if (
            not isinstance(value, (int, float))
            or not math.isfinite(value)
            or value <= 0
        ):
            raise ValueError(
                f"{key} は0より大きい有限の数値にしてください。"
            )

    if all(PARAMS[key] == value for key, value in new_params.items()):
        return

    PARAMS.update(new_params)

    C_SP_transition.cache_clear()
    C_HP_transition.cache_clear()
    C_FI_transition.cache_clear()
    transition_cost.cache_clear()
    pressing_cost.cache_clear()


# 共通計算

def expression_degree(note_length, L):
    """音符長とLから表現度eを求める。"""
    if L == math.inf:
        return 0.0

    return min(note_length / L, 1.0)


def normal_pdf(x, mu, sigma2):
    """正規分布の確率密度を求める。"""
    return (
        1 / math.sqrt(2 * math.pi * sigma2)
        * math.exp(-((x - mu) ** 2) / (2 * sigma2))
    )


def is_valid_state(state, pitch):
    """指定された運指状態で対象の音高を演奏できるか判定する。"""
    sp, fn, hp, fi = state.sp, state.fn, state.hp, state.fi
    semitone = pitch - STRINGS[sp][1]

    if semitone < 0:
        return False

    if fn == 0:
        return semitone == 0

    return semitone == hp + finger_offset(fn, fi) + 1


# 遷移コスト

@lru_cache(maxsize=None)
def C_SP_transition(sp_i, sp_j):
    """式(4): 弦の移動コスト。"""
    sigma2 = PARAMS["sigma2_1"]
    x = abs(sp_i - sp_j)
    denom = 0.0

    for sp_p in STRINGS:
        for sp_q in STRINGS:
            denom += normal_pdf(abs(sp_p - sp_q), 0, sigma2)

    prob = normal_pdf(x, 0, sigma2) / denom

    return -math.log(prob)


@lru_cache(maxsize=None)
def C_HP_transition(hp_i, hp_j):
    """式(5): 左手の位置の移動コスト。"""
    sigma2 = PARAMS["sigma2_2"]
    x = abs(hp_i - hp_j)
    denom = 0.0

    for hp_p in range(24):
        for hp_q in range(24):
            denom += normal_pdf(abs(hp_p - hp_q), 0, sigma2)

    prob = normal_pdf(x, 0, sigma2) / denom

    return -math.log(prob)


@lru_cache(maxsize=None)
def C_FI_transition(fi_i, fi_j):
    """式(6): 指の間隔パターンの変化コスト。"""
    k1 = PARAMS["k1"]
    x = 0 if fi_i == fi_j else 1
    prob = (k1 + (1 - k1) * x) / (k1 + 1)

    return -math.log(prob)


@lru_cache(maxsize=None)
def transition_cost(state_i, state_j):
    """式(3): 単音間の総遷移コスト。"""
    return (
        C_SP_transition(state_i.sp, state_j.sp)
        + C_HP_transition(state_i.hp, state_j.hp)
        + C_FI_transition(state_i.fi, state_j.fi)
    )


# 押弦コスト

def C_SP_press(sp_i, e):
    """式(8): 使用する弦の押弦コスト。"""
    sigma2 = PARAMS["sigma2_3"]
    denom = 0.0

    for sp in STRINGS:
        denom += normal_pdf(sp, 0, sigma2)

    easy = (1 / 4) * (1 - e)
    expressive = (normal_pdf(sp_i, 0, sigma2) / denom) * e
    prob = easy + expressive

    return -math.log(prob)


def C_FN_press(fn_i, e):
    """式(9): 使用する指番号の押弦コスト。"""
    k2 = PARAMS["k2"]
    sigma2 = PARAMS["sigma2_4"]

    # 弾きやすさと表現度に応じた指番号の評価順
    x1 = {0: 0, 1: 1, 2: 1, 3: 1, 4: 2}
    x2 = {3: 0, 2: 1, 1: 2, 4: 3, 0: 4}

    easy = (
        (2 * k2 + (1 - k2) * x1[fn_i])
        / (3 * (k2 + 1))
    ) * (1 - e)

    denom = 0.0

    for fn in FINGERS:
        denom += normal_pdf(x2[fn], 0, sigma2)

    expressive = (normal_pdf(x2[fn_i], 0, sigma2) / denom) * e
    prob = easy + expressive

    return -math.log(prob)


def C_HP_press(hp_i):
    """式(10): 左手の位置の押弦コスト。"""
    sigma2 = PARAMS["sigma2_5"]

    # 弾きやすさに基づくHPの評価順
    hp_order = [1, 0, 4, 2, 3] + list(range(5, 24))
    hp_rank = {hp: rank for rank, hp in enumerate(hp_order)}

    x = hp_rank[hp_i]
    denom = 0.0

    for hp in range(24):
        denom += normal_pdf(hp_rank[hp], 0, sigma2)

    prob = normal_pdf(x, 0, sigma2) / denom

    return -math.log(prob)


def C_FI_press(fi_i):
    """式(11): 指の間隔パターンの押弦コスト。"""
    k3 = PARAMS["k3"]
    half_count = fi_i.count(1)

    if half_count <= 1:
        x = 0
    elif half_count == 2:
        x = 1
    else:
        x = 2

    prob = (2 * k3 + (1 - k3) * x) / (3 * (k3 + 1))

    return -math.log(prob)


@lru_cache(maxsize=None)
def pressing_cost(state_i, pitch, e):
    """式(7): 単音の総押弦コスト。"""
    if not is_valid_state(state_i, pitch):
        return math.inf

    return (
        C_SP_press(state_i.sp, e)
        + C_FN_press(state_i.fn, e)
        + C_HP_press(state_i.hp)
        + C_FI_press(state_i.fi)
    )
