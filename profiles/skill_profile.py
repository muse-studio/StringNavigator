
"""演奏者の習熟度と使用ポジションを管理する。"""

import math


# ポジション番号とHPの対応（暫定）
# 8は第8ポジション以上を表す
POSITION_HP_MAP = {
    1: {0, 1},
    2: {2, 3},
    3: {4, 5},
    4: {6},
    5: {7, 8},
    6: {9, 10},
    7: {11},
    8: set(range(12, 24)),
}


def get_allowed_hp(positions):
    """選択したポジションに対応するHPの集合を返す。

    Noneの場合はポジションを制限しない。
    """
    if positions is None:
        return None

    allowed_hp = set()

    for pos in positions:
        allowed_hp.update(POSITION_HP_MAP[pos])

    return allowed_hp


def get_suzuki_skill_profile(volume):
    """鈴木教本の巻数（1〜8）から暫定的な技術プロフィールを返す。"""
    if not 1 <= volume <= 8:
        raise ValueError("教本の巻数は1〜8で指定してください。")

    if volume <= 3:
        level = "basic"
        L = math.inf
    elif volume <= 5:
        level = "intermediate"
        L = 0.5
    else:
        level = "advanced"
        L = 0.1

    return {
        "volume": volume,
        "skill_level": level,
        "L": L,
    }
