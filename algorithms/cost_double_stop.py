
"""二重音・三重音・四重音の押弦コストを計算する。"""


def pair_shape_cost(low_state, high_state, pitch_low, pitch_high):
    """2音間の音程と指の組合せを評価する。"""
    interval = pitch_high - pitch_low
    fingers = (low_state.fn, high_state.fn)

    # 開放弦を含む場合
    if 0 in fingers:
        return 0.0

    # 3度
    if interval in (3, 4):
        return 0.0 if fingers in ((1, 3), (2, 4)) else 4.0

    # 5度
    if interval == 7:
        return 0.0 if fingers[0] == fingers[1] else 4.0

    # 6度
    if interval in (8, 9):
        return 0.0 if fingers in ((1, 2), (2, 3), (3, 4)) else 4.0

    # オクターブ
    if interval == 12:
        return 0.0 if fingers == (1, 4) else 6.0

    # その他の音程
    return 1.0


def chord_shape_cost(music_state, event):
    """重音を構成する隣接音間の指の形を評価する。"""
    states = music_state.states

    if len(states) != len(event):
        raise ValueError(
            "MusicStateのState数とeventの音数が一致していません。"
        )

    cost = 0.0

    for i in range(len(states) - 1):
        cost += pair_shape_cost(
            states[i],
            states[i + 1],
            event[i],
            event[i + 1],
        )

    return cost


def chord_pressing_cost(music_state, event, C_HP_press, C_FI_press):
    """2〜4重音の総押弦コストを計算する。"""
    count = music_state.note_count()

    if not 2 <= count <= 4:
        raise ValueError(
            "二重音・三重音・四重音のMusicStateを渡してください。"
        )

    if count != len(event):
        raise ValueError(
            "MusicStateのState数とeventの音数が一致していません。"
        )

    states = music_state.states

    # 指の組合せ
    cost = chord_shape_cost(music_state, event)

    # 開放弦を含まない場合
    if not any(state.fn == 0 for state in states):
        cost += 1.0

    # 小指を含む場合
    if any(state.fn == 4 for state in states):
        cost += 1.0

    pressed = [state for state in states if state.fn != 0]

    # 左手の位置
    if pressed:
        cost += C_HP_press(pressed[0].hp)

    # 指の間隔パターン
    for state in pressed:
        cost += C_FI_press(state.fi)

    return cost
