
"""複縦線と長音符に基づいて楽譜の区間分割位置を決定する。"""

BARLINE_TYPES = (
    "double",
    "final",
    "light-light",
    "light-heavy",
)


def get_double_barline_offsets(score):
    """複縦線・終止線の位置を楽譜全体のoffsetで取得する。"""
    offsets = []

    for measure in score.parts[0].getElementsByClass("Measure"):
        barline = measure.rightBarline

        if barline is None:
            continue

        if barline.type in BARLINE_TYPES:
            offset = (
                float(measure.offset)
                + float(measure.barDuration.quarterLength)
            )
            offsets.append(offset)

    return offsets


def offsets_to_boundaries(timeline, offsets):
    """終了時刻をタイムラインの区間境界番号に変換する。"""
    boundaries = []

    for offset in offsets:
        for i, event in enumerate(timeline):
            if event["end"] == offset:
                boundary = i + 1

                # 最後のイベントの後は分割しない
                if boundary < len(timeline):
                    boundaries.append(boundary)

                break

    return boundaries


def get_timeline_barline_boundaries(
    timeline_events,
    double_barline_offsets,
):
    """複縦線に対応する区間境界を取得する。"""
    return offsets_to_boundaries(
        timeline_events,
        double_barline_offsets,
    )


def get_timeline_long_note_boundaries(
    timeline_events,
    bpm,
    long_note_threshold,
):
    """長音符の終了位置に対応する区間境界を取得する。"""
    if long_note_threshold is None:
        return []

    sec_per_beat = 60 / bpm

    # source_idごとに元の音符情報を取得する
    source_items = {
        item["source_id"]: item
        for event in timeline_events
        for item in event["items"]
    }

    # 閾値以上の長さを持つ音符の終了位置を取得する
    offsets = {
        item["end"]
        for item in source_items.values()
        if (
            (item["end"] - item["start"]) * sec_per_beat
            >= long_note_threshold
        )
    }

    boundaries = offsets_to_boundaries(
        timeline_events,
        sorted(offsets),
    )

    return sorted(set(boundaries))


def detect_timeline_segment_boundaries(
    score,
    timeline_events,
    bpm,
    long_note_threshold=2.0,
):
    """複縦線と長音符による区間境界を統合する。"""
    offsets = get_double_barline_offsets(score)

    barline_bounds = get_timeline_barline_boundaries(
        timeline_events,
        offsets,
    )

    long_note_bounds = get_timeline_long_note_boundaries(
        timeline_events,
        bpm,
        long_note_threshold,
    )

    return sorted(set(barline_bounds + long_note_bounds))
