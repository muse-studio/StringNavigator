
"""継続中の音符の運指が維持されているか判定する。"""


def is_same_held_state(prev_state, curr_state):
    """同じ音符について、前後の押さえ方が一致するか判定する。"""

    # 開放弦は弦番号のみを比較する
    if prev_state.fn == 0 and curr_state.fn == 0:
        return prev_state.sp == curr_state.sp

    # 弦・指番号・左手の位置を比較する
    if (
        prev_state.sp != curr_state.sp
        or prev_state.fn != curr_state.fn
        or prev_state.hp != curr_state.hp
    ):
        return False

    fn = prev_state.fn

    # 1の指はFIの比較が不要
    if fn == 1:
        return True

    # 2・3の指は押弦位置に関係するFIのみを比較する
    if fn in (2, 3):
        return prev_state.fi[:fn - 1] == curr_state.fi[:fn - 1]

    # 4の指はすべてのFIを比較する
    if fn == 4:
        return prev_state.fi == curr_state.fi

    return False


def sustained_notes_are_valid(
    prev_music_state,
    curr_music_state,
    prev_timeline_event,
    curr_timeline_event,
):
    """前後のイベントで継続する音符の運指を確認する。"""

    # source_idと運指状態の対応
    prev_states = {
        item["source_id"]: state
        for item, state in zip(
            prev_timeline_event["items"],
            prev_music_state.states,
        )
    }

    curr_states = {
        item["source_id"]: state
        for item, state in zip(
            curr_timeline_event["items"],
            curr_music_state.states,
        )
    }

    common_ids = prev_states.keys() & curr_states.keys()

    return all(
        is_same_held_state(prev_states[sid], curr_states[sid])
        for sid in common_ids
    )
