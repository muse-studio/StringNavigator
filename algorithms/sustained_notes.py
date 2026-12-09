
"""
保持音に関する運指制約の判定

・継続中の音符の運指状態の比較
・前後のタイムラインイベント間の保持音の妥当性判定
"""


# ==========================================
# 保持音の運指状態の比較
# ==========================================

def is_same_held_state(prev_state, curr_state):
    """
    継続中の同じ音符について、
    前後で同じ押さえ方になっているか確認する。
    """

    # 開放弦の場合
    # FIは実際の押弦には関係しないので、
    # 同じ弦の開放弦なら同じ状態として扱う
    if prev_state.fn == 0 and curr_state.fn == 0:
        return prev_state.sp == curr_state.sp

    # 弦・指番号・左手の位置が異なる場合
    if (
        prev_state.sp != curr_state.sp
        or prev_state.fn != curr_state.fn
        or prev_state.hp != curr_state.hp
    ):
        return False

    # 1の指：FIの一致は不要
    if prev_state.fn == 1:
        return True

    # 2の指：1の指と2の指の間隔を比較
    if prev_state.fn == 2:
        return prev_state.fi[0] == curr_state.fi[0]

    # 3の指：1～3の指の間隔を比較
    if prev_state.fn == 3:
        return prev_state.fi[:2] == curr_state.fi[:2]

    # 4の指：すべての指の間隔を比較
    if prev_state.fn == 4:
        return prev_state.fi == curr_state.fi

    return False


# ==========================================
# 保持音の制約判定
# ==========================================

def sustained_notes_are_valid(
    prev_music_state,
    curr_music_state,
    prev_timeline_event,
    curr_timeline_event
):
    """
    前後のtimeline eventに同じsource_idがある場合、
    その音のStateが維持されているか確認する。
    """

    # 前のイベントの音符と運指状態の対応
    prev_states = {
        item["source_id"]: state
        for item, state in zip(
            prev_timeline_event["items"],
            prev_music_state.states
        )
    }

    # 現在のイベントの音符と運指状態の対応
    curr_states = {
        item["source_id"]: state
        for item, state in zip(
            curr_timeline_event["items"],
            curr_music_state.states
        )
    }

    # 前後のイベントに共通する音符を取得
    common_source_ids = (
        prev_states.keys()
        & curr_states.keys()
    )

    # 継続中の音符の運指状態を確認
    for source_id in common_source_ids:
        if not is_same_held_state(
            prev_states[source_id],
            curr_states[source_id]
        ):
            return False

    return True
