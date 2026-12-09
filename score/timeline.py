
"""楽譜から時系列イベントを生成し、DP用データに変換する。"""

from music21 import note, chord


def build_timeline_events(score):
    """各時間区間で同時に鳴っている音符を取得する。"""
    notes = []

    # 単音・重音から音符情報を取得する
    for element in score.flatten().notes:
        start = float(element.offset)
        end = start + float(element.quarterLength)

        if isinstance(element, note.Note):
            pitches = [element.pitch]
        elif isinstance(element, chord.Chord):
            pitches = element.pitches
        else:
            continue

        for pitch_idx, pitch in enumerate(pitches):
            notes.append({
                "source_id": len(notes),
                "start": start,
                "end": end,
                "pitch": pitch.midi,
                "element": element,
                "pitch_index": pitch_idx,
            })

    # すべての音符の開始・終了時刻を取得する
    times = sorted({
        time
        for item in notes
        for time in (item["start"], item["end"])
    })

    timeline = []

    # 各時間区間で鳴っている音符を取得する
    for start, end in zip(times, times[1:]):
        items = [
            item.copy()
            for item in notes
            if item["start"] <= start < item["end"]
        ]

        if not items:
            continue

        # 音高の低い順に並べる
        items.sort(key=lambda item: item["pitch"])

        timeline.append({
            "start": start,
            "end": end,
            "pitches": [item["pitch"] for item in items],
            "items": items,
        })

    return timeline


def timeline_to_events(timeline_events, bpm):
    """タイムラインを音高列と音符長（秒）に変換する。"""
    sec_per_beat = 60 / bpm

    events = [
        event["pitches"]
        for event in timeline_events
    ]

    lengths = [
        (event["end"] - event["start"]) * sec_per_beat
        for event in timeline_events
    ]

    return events, lengths
