
"""
演奏者の技術プロフィールと使用ポジションの管理

・ポジション番号とHPの対応関係の定義
・選択されたポジションに対応するHPの取得
・鈴木教本の巻数に基づく技術プロフィールの取得
"""

import math


# ==========================================
# ポジション番号とHPの対応
# ==========================================

# ポジション番号とHPの対応（暫定）
# 8は「第8ポジション以上」を表す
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


def get_allowed_hp(selected_positions):
    """
    選択したポジションに対応するHPを取得する。

    Parameters
    ----------
    selected_positions : iterable or None
        使用を許可するポジション番号。
        Noneの場合はポジション制限を行わない。

    Returns
    -------
    set or None
        使用可能なHPの集合。
    """

    if selected_positions is None:
        return None

    allowed_hp = set()

    for position in selected_positions:
        allowed_hp.update(POSITION_HP_MAP[position])

    return allowed_hp


# ==========================================
# 鈴木教本に基づく技術プロフィール
# ==========================================

def get_suzuki_skill_profile(volume):
    """
    鈴木教本の巻数から暫定的な技術プロフィールを返す。

    Parameters
    ----------
    volume : int
        鈴木教本の巻数（1〜8）。

    Returns
    -------
    dict
        教本の巻数、技術レベル、音符長に関する
        パラメータLを格納した辞書。
    """

    if not 1 <= volume <= 8:
        raise ValueError("教本の巻数は1〜8で指定してください。")

    if volume <= 3:
        skill_level = "basic"
        L = math.inf

    elif volume <= 5:
        skill_level = "intermediate"
        L = 0.5

    else:
        skill_level = "advanced"
        L = 0.1

    return {
        "volume": volume,
        "skill_level": skill_level,
        "L": L,
    }
