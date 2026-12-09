
"""単音・重音の演奏可能な運指候補を生成する。"""

from functools import lru_cache
from itertools import product

from models.state import MusicState, State


# 弦番号: (弦名, 開放弦のMIDI音高)
STRINGS = {
    0: ("G", 55),
    1: ("D", 62),
    2: ("A", 69),
    3: ("E", 76),
}

FINGERS = [0, 1, 2, 3, 4]

# 隣接する指間の半音数
FI_PATTERNS = [
    (1, 1, 1),
    (1, 1, 2),
    (1, 2, 1),
    (1, 2, 2),
    (2, 1, 1),
    (2, 1, 2),
    (2, 2, 1),
    (2, 2, 2),
]


def finger_offset(fn, fi):
    """1指を基準とした指の位置を半音数で返す。"""
    if fn in (0, 1):
        return 0

    if fn == 2:
        return fi[0]

    if fn == 3:
        return fi[0] + fi[1]

    if fn == 4:
        return fi[0] + fi[1] + fi[2]

    raise ValueError(f"対応していない指番号です: fn={fn}")


def generate_states(pitch):
    """指定されたMIDI音高の運指候補を生成する。"""
    states = []

    for sp, (_, open_pitch) in STRINGS.items():
        semitone = pitch - open_pitch

        if semitone < 0:
            continue

        for fi in FI_PATTERNS:
            for fn in FINGERS:
                # 開放弦
                if fn == 0:
                    if semitone == 0:
                        states.append(State(sp, fn, 0, fi))
                    continue

                # 押弦位置からHPを求める
                hp = semitone - finger_offset(fn, fi) - 1

                if 0 <= hp < 24:
                    states.append(State(sp, fn, hp, fi))

    return tuple(states)


@lru_cache(maxsize=None)
def generate_states_cached(pitch):
    """音高ごとの運指候補をキャッシュする。"""
    return generate_states(pitch)


def is_valid_combination(states):
    """複数音の運指の組合せが演奏可能か判定する。"""
    strings = [state.sp for state in states]

    # 同じ弦を重複して使用しない
    if len(set(strings)) != len(strings):
        return False

    # 低音から高音へ弦を割り当てる
    if strings != sorted(strings):
        return False

    # 使用する弦は隣接していること
    for i in range(len(strings) - 1):
        if strings[i + 1] - strings[i] != 1:
            return False

    # 押弦する音は同じHPを使用する
    pressed_hp = {
        state.hp for state in states if state.fn != 0
    }

    if len(pressed_hp) > 1:
        return False

    # 押弦する音は同じFIを使用する
    pressed_fi = {
        state.fi for state in states if state.fn != 0
    }

    if len(pressed_fi) > 1:
        return False

    # 同じ指を使用する運指状態をまとめる
    finger_groups = {}

    for state in states:
        if state.fn != 0:
            finger_groups.setdefault(state.fn, []).append(state)

    for group in finger_groups.values():
        if len(group) <= 1:
            continue

        # 同じ指で押さえる弦は最大2本
        if len(group) > 2:
            return False

        s1, s2 = group

        # 同じ指で押さえる弦は隣接していること
        if abs(s1.sp - s2.sp) != 1:
            return False

        # 開放弦からの押弦位置が一致すること
        pos1 = s1.hp + finger_offset(s1.fn, s1.fi) + 1
        pos2 = s2.hp + finger_offset(s2.fn, s2.fi) + 1

        if pos1 != pos2:
            return False

    return True


def generate_single_music_states(pitch, state_func):
    """単音の運指候補をMusicStateに変換する。"""
    return tuple(
        MusicState((state,))
        for state in state_func(pitch)
    )


def generate_multiple_music_states(pitches, state_func):
    """複数音の演奏可能な運指候補を生成する。"""
    groups = [state_func(pitch) for pitch in pitches]
    candidates = []

    for states in product(*groups):
        if is_valid_combination(states):
            candidates.append(MusicState(tuple(states)))

    return tuple(candidates)


def generate_event_music_states(
    event, state_func=generate_states_cached
):
    """1〜4音のイベントに対する運指候補を生成する。"""
    count = len(event)

    if count == 1:
        return generate_single_music_states(event[0], state_func)

    if 2 <= count <= 4:
        return generate_multiple_music_states(event, state_func)

    raise ValueError("１～４音に対応。")


if __name__ == "__main__":
    # 単音・重音・同音高の複数声部の候補生成テスト
    test_events = [
        [69],
        [62, 69],
        [55, 62, 69],
        [55, 62, 69, 76],
        [69, 69],
    ]

    for event in test_events:
        candidates = generate_event_music_states(event)

        print(f"\nevent={event}")
        print(f"音数={len(event)}")
        print(f"候補数={len(candidates)}")

        if candidates:
            print("候補を最大10個表示:")

            for candidate in candidates[:10]:
                print(candidate)
