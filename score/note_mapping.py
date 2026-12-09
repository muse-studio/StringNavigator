
"""
元の楽譜の音符と運指推定結果の対応付け

・source_idと運指状態の対応付け
・source_idと元の音符情報の対応付け
"""


# ==========================================
# 音符と運指状態の対応付け
# ==========================================

def build_source_state_map(
    timeline_events,
    best_path
):
    """
    source_idごとに、
    その音が最初に現れたtimeline eventでの
    Stateを保存する。
    """

    source_state_map = {}

    for timeline_event, music_state in zip(
        timeline_events,
        best_path
    ):

        for item, state in zip(
            timeline_event["items"],
            music_state.states
        ):

            source_id = item["source_id"]

            # 同じsource_idが複数のtimeline eventに
            # 現れても、最初のStateだけ保存する
            if source_id not in source_state_map:
                source_state_map[source_id] = state

    return source_state_map


# ==========================================
# 音符の識別番号と元の音符情報の対応付け
# ==========================================

def build_source_item_map(timeline_events):
    """
    source_idごとに元の音符情報を保存する。
    """

    source_item_map = {}

    for timeline_event in timeline_events:

        for item in timeline_event["items"]:

            source_id = item["source_id"]

            if source_id not in source_item_map:
                source_item_map[source_id] = item

    return source_item_map
