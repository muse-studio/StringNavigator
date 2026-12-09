
"""
単音の運指コスト計算

・音符長に応じた表現度の計算
・運指状態の妥当性判定
・遷移コストの計算
・押弦コストの計算
・コストパラメータの更新とキャッシュの管理
"""

import math
from functools import lru_cache

from algorithms.cost_parameters import PARAMS
from generators.state_generator import (
    Strings,
    Fingers,
    finger_offset,
)


# ==========================================
# コストパラメータの更新
# ==========================================

def update_cost_parameters(new_params):
    """評価パラメータを更新し、関連キャッシュを削除する。"""

    unknown_keys = set(new_params) - set(PARAMS)

    if unknown_keys:
        raise ValueError(
            f"不明なパラメータ: {sorted(unknown_keys)}"
        )

    for key, value in new_params.items():
        if not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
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


# ==========================================
# 共通計算
# ==========================================

def expression_degree(note_length, L):
    """音符長とパラメータLから表現度eを計算する。"""

    if L == math.inf:
        return 0.0

    return min(note_length / L, 1.0)


def normal_pdf(x, mu, sigma2):
    """正規分布の確率密度を計算する。"""

    return (
        1 / math.sqrt(2 * math.pi * sigma2)
    ) * math.exp(
        -((x - mu) ** 2) / (2 * sigma2)
    )


# ==========================================
# 運指状態の妥当性判定
# ==========================================

def is_valid_state(state, pitch):
    """指定された運指状態で対象の音高を演奏できるか判定する。"""

    sp = state.sp
    fn = state.fn
    hp = state.hp
    fi = state.fi

    open_pitch = Strings[sp][1]
    semitone = pitch - open_pitch

    if semitone < 0:
        return False

    if fn == 0:
        return semitone == 0

    # 開放弦のすぐ上の音は1の指に限定する場合はここを有効化
    # if semitone in [1, 2] and fn != 1:
    #     return False

    return semitone == hp + finger_offset(fn, fi) + 1


# ==========================================
# 遷移コスト
# ==========================================

# 式(4)
@lru_cache(maxsize=None)
def C_SP_transition(sp_i, sp_j):
    """弦の移動に関する遷移コストを計算する。"""

    sigma2_1 = PARAMS["sigma2_1"]
    x = abs(sp_i - sp_j)

    denom = 0.0

    for sp_p in Strings.keys():
        for sp_q in Strings.keys():
            xpq = abs(sp_p - sp_q)
            denom += normal_pdf(xpq, 0, sigma2_1)

    prob = normal_pdf(x, 0, sigma2_1) / denom

    return -math.log(prob)


# 式(5)
@lru_cache(maxsize=None)
def C_HP_transition(hp_i, hp_j):
    """左手の位置の移動に関する遷移コストを計算する。"""

    sigma2_2 = PARAMS["sigma2_2"]
    x = abs(hp_i - hp_j)

    denom = 0.0

    for hp_p in range(24):
        for hp_q in range(24):
            xpq = abs(hp_p - hp_q)
            denom += normal_pdf(xpq, 0, sigma2_2)

    prob = normal_pdf(x, 0, sigma2_2) / denom

    return -math.log(prob)


# 式(6)
@lru_cache(maxsize=None)
def C_FI_transition(fi_i, fi_j):
    """指の間隔パターンの変化に関する遷移コストを計算する。"""

    k1 = PARAMS["k1"]

    if fi_i == fi_j:
        x = 0
    else:
        x = 1

    prob = (k1 + (1 - k1) * x) / (k1 + 1)

    return -math.log(prob)


# 式(3)
@lru_cache(maxsize=None)
def transition_cost(state_i, state_j):
    """2つの単音運指状態間の総遷移コストを計算する。"""

    cost_sp = C_SP_transition(state_i.sp, state_j.sp)
    cost_hp = C_HP_transition(state_i.hp, state_j.hp)
    cost_fi = C_FI_transition(state_i.fi, state_j.fi)

    return cost_sp + cost_hp + cost_fi


# ==========================================
# 押弦コスト
# ==========================================

# 式(8)
def C_SP_press(sp_i, e):
    """使用する弦に関する押弦コストを計算する。"""

    sigma2_3 = PARAMS["sigma2_3"]

    denom = 0.0

    for sp_p in Strings.keys():
        denom += normal_pdf(sp_p, 0, sigma2_3)

    easy_part = (1 / 4) * (1 - e)

    expression_part = (
        normal_pdf(sp_i, 0, sigma2_3) / denom
    ) * e

    prob = easy_part + expression_part

    return -math.log(prob)


# 式(9)
def C_FN_press(fn_i, e):
    """使用する指番号に関する押弦コストを計算する。"""

    k2 = PARAMS["k2"]
    sigma2_4 = PARAMS["sigma2_4"]

    x1 = {0: 0, 1: 1, 2: 1, 3: 1, 4: 2}
    x2 = {3: 0, 2: 1, 1: 2, 4: 3, 0: 4}

    easy_part = (
        (2 * k2 + (1 - k2) * x1[fn_i])
        / (3 * (k2 + 1))
    ) * (1 - e)

    denom = 0.0

    for fn_p in Fingers:
        denom += normal_pdf(x2[fn_p], 0, sigma2_4)

    expression_part = (
        normal_pdf(x2[fn_i], 0, sigma2_4) / denom
    ) * e

    prob = easy_part + expression_part

    return -math.log(prob)


# 式(10)
def C_HP_press(hp_i):
    """左手の位置に関する押弦コストを計算する。"""

    sigma2_5 = PARAMS["sigma2_5"]

    hp_order = [1, 0, 4, 2, 3] + list(range(5, 24))

    hp_rank = {}

    for rank, hp in enumerate(hp_order):
        hp_rank[hp] = rank

    x = hp_rank[hp_i]

    denom = 0.0

    for hp_p in range(24):
        xp = hp_rank[hp_p]
        denom += normal_pdf(xp, 0, sigma2_5)

    prob = normal_pdf(x, 0, sigma2_5) / denom

    return -math.log(prob)


# 式(11)
def C_FI_press(fi_i):
    """指の間隔パターンに関する押弦コストを計算する。"""

    k3 = PARAMS["k3"]

    half_count = fi_i.count(1)

    if half_count == 0 or half_count == 1:
        x = 0
    elif half_count == 2:
        x = 1
    else:
        x = 2

    prob = (2 * k3 + (1 - k3) * x) / (3 * (k3 + 1))

    return -math.log(prob)


# 式(7)
@lru_cache(maxsize=None)
def pressing_cost(state_i, pitch, e):
    """単音の運指状態に対する総押弦コストを計算する。"""

    if not is_valid_state(state_i, pitch):
        return float("inf")

    return (
        C_SP_press(state_i.sp, e)
        + C_FN_press(state_i.fn, e)
        + C_HP_press(state_i.hp)
        + C_FI_press(state_i.fi)
    )
