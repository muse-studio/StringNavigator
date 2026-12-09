
"""
楽譜のタイムラインイベント生成処理

・各音符の開始時刻、終了時刻、音高の取得
・音符ごとのsource_idの付与
・同時に鳴っている音符のグループ化
・動的計画法で使用するデータ形式への変換
"""

from music21 import note, chord


# ==========================================
# タイムラインイベントの生成
# ==========================================

def build_timeline_events(score):
    """
    楽譜を時間区間に分割し、
    各区間で実際に鳴っている音高を取得する。
    """

    elements = list(score.flatten().notes)

    note_infos = []

    # 各音の開始時刻・終了時刻・pitchを保存
    source_id = 0

    for element in elements:
        start = float(element.offset)
        end = start + float(element.quarterLength)

        # 単音
        if isinstance(element, note.Note):

            note_infos.append({
                "source_id": source_id,
                "start": start,
                "end": end,
                "pitch": element.pitch.midi,
                "element": element,
                "pitch_index": 0
            })

            source_id += 1

        # 重音
        elif isinstance(element, chord.Chord):

            for pitch_index, pitch in enumerate(element.pitches):

                note_infos.append({
                    "source_id": source_id,
                    "start": start,
                    "end": end,
                    "pitch": pitch.midi,
                    "element": element,
                    "pitch_index": pitch_index
                })

                source_id += 1

    # 音の開始・終了時刻をすべて集める
    time_points = set()

    for info in note_infos:
        time_points.add(info["start"])
        time_points.add(info["end"])

    time_points = sorted(time_points)

    timeline_events = []

    # 隣り合う時刻の間で鳴っている音を調べる
    for i in range(len(time_points) - 1):
        start = time_points[i]
        end = time_points[i + 1]

        active_items = []

        for info in note_infos:
            if info["start"] <= start < info["end"]:

                active_items.append({
                    "source_id": info["source_id"],
                    "start": info["start"],
                    "end": info["end"],
                    "pitch": info["pitch"],
                    "element": info["element"],
                    "pitch_index": info["pitch_index"]
                })

        if active_items:

            # pitchの低い順に並べる
            active_items.sort(
                key=lambda item: item["pitch"]
            )

            active_pitches = [
                item["pitch"]
                for item in active_items
            ]

            timeline_events.append({
                "start": start,
                "end": end,
                "pitches": active_pitches,
                "items": active_items
            })

    return timeline_events


# ==========================================
# DP用データへの変換
# ==========================================

def timeline_to_events(timeline_events, bpm):
    """
    timeline_eventsを
    DPで使用するeventsとnote_lengthsに変換する。
    """

    seconds_per_quarter = 60 / bpm

    events = []
    note_lengths = []

    for timeline_event in timeline_events:
        pitches = timeline_event["pitches"]

        start = timeline_event["start"]
        end = timeline_event["end"]

        quarter_length = end - start
        length_seconds = quarter_length * seconds_per_quarter

        events.append(pitches)
        note_lengths.append(length_seconds)

    return events, note_lengths
