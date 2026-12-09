
"""MusicState単位の押弦コスト・遷移コストを計算する。"""

from algorithms.cost_double_stop import chord_pressing_cost


def music_state_pressing_cost(
    music_state,
    event,
    e,
    press_func,
    C_HP_press,
    C_FI_press,
):
    """音数に応じて押弦コスト計算を振り分ける。"""
    count = music_state.note_count()

    if count == 1:
        return press_func(music_state.states[0], event[0], e)

    if 2 <= count <= 4:
        return chord_pressing_cost(
            music_state, event, C_HP_press, C_FI_press
        )

    raise ValueError(
        "1音から4音までのMusicStateに対応しています。"
    )


def music_state_transition_cost(prev_state, next_state, transition_func):
    """前後のMusicState間の遷移コストを計算する。"""
    prev_pressed = [
        state for state in prev_state.states if state.fn != 0
    ]
    next_pressed = [
        state for state in next_state.states if state.fn != 0
    ]

    # どちらかが開放弦のみの場合は遷移コストを課さない
    if not prev_pressed or not next_pressed:
        return 0.0

    # 最初の押弦状態を左手全体の代表として使用する
    return transition_func(prev_pressed[0], next_pressed[0])
