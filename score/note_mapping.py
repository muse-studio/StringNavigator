
"""元の音符と運指推定結果をsource_idで対応付ける。"""


def build_source_state_map(timeline_events, best_path):
    """各音符が最初に現れたイベントの運指状態を保存する。"""
    state_map = {}

    for event, music_state in zip(timeline_events, best_path):
        for item, state in zip(event["items"], music_state.states):
            state_map.setdefault(item["source_id"], state)

    return state_map


def build_source_item_map(timeline_events):
    """source_idごとに最初に現れた音符情報を保存する。"""
    item_map = {}

    for event in timeline_events:
        for item in event["items"]:
            item_map.setdefault(item["source_id"], item)

    return item_map
