
"""
MusicState単位の運指コスト計算

・単音と重音の押弦コスト計算の振り分け
・MusicState間の遷移コスト計算
"""

from algorithms.cost_double_stop import multiple_pressing_cost


# ==========================================
# 単音・2～4重音の押弦コスト
# ==========================================

def music_state_pressing_cost(
    music_state,
    event,
    e,
    single_pressing_cost_func,
    C_HP_press,
    C_FI_press
):
    """音数に応じて押弦コスト計算を振り分ける。"""

    # 単音の場合
    if music_state.is_single():
        state = music_state.states[0]
        pitch = event[0]

        return single_pressing_cost_func(
            state,
            pitch,
            e
        )

    # 二重音・三重音・四重音の場合
    if (
        music_state.is_double()
        or music_state.is_triple()
        or music_state.is_quadruple()
    ):
        return multiple_pressing_cost(
            music_state,
            event,
            e,
            C_HP_press,
            C_FI_press
        )

    raise ValueError(
        "1音から4音までのMusicStateに対応しています。"
    )


# ==========================================
# MusicState間の遷移コスト
# ==========================================

def music_state_transition_cost(
    prev_music_state,
    next_music_state,
    single_transition_cost_func
):
    """前後のMusicState間の遷移コストを計算する。"""

    # 前のイベントで押弦しているState
    prev_pressed_states = [
        state
        for state in prev_music_state.states
        if state.fn != 0
    ]

    # 次のイベントで押弦しているState
    next_pressed_states = [
        state
        for state in next_music_state.states
        if state.fn != 0
    ]

    # どちらかが開放弦だけの場合、
    # 左手のポジション遷移は評価しない
    if not prev_pressed_states or not next_pressed_states:
        return 0.0

    # 同一重音内ではHPとFIを統一しているため、
    # 最初の押弦Stateを手全体の代表として使用する
    prev_representative = prev_pressed_states[0]
    next_representative = next_pressed_states[0]

    return single_transition_cost_func(
        prev_representative,
        next_representative
    )
