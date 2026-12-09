
"""
楽譜の区間分割処理

・二重線・終止線の位置の取得
・複縦線に基づく区間境界の取得
・長音符に基づく区間境界の取得
・区間分割位置の決定
"""


# ==========================================
# 二重線・終止線の位置の取得
# ==========================================

def get_double_barline_offsets(score):
    """
    二重線・終止線がある位置を
    楽譜全体のoffsetとして取得する。
    """

    offsets = []

    for measure in score.parts[0].getElementsByClass("Measure"):

        right_barline = measure.rightBarline

        if right_barline is None:
            continue

        if right_barline.type in [
            "double",
            "final",
            "light-light",
            "light-heavy"
        ]:
            # 小節の開始位置 + 小節の長さ
            barline_offset = (
                float(measure.offset)
                + float(measure.barDuration.quarterLength)
            )

            offsets.append(barline_offset)

    return offsets


# ==========================================
# 複縦線に基づく区間境界の取得
# ==========================================

def get_timeline_barline_boundaries(
    timeline_events,
    double_barline_offsets
):
    """
    二重線のoffsetを、
    timeline eventの区切り位置に変換する。
    """

    boundaries = []

    for offset in double_barline_offsets:

        for i, event in enumerate(timeline_events):

            if event["end"] == offset:

                boundary = i + 1

                # 最後のeventの後は区切る必要がない
                if boundary < len(timeline_events):
                    boundaries.append(boundary)

                break

    return boundaries


# ==========================================
# 長音符に基づく区間境界の取得
# ==========================================

def get_timeline_long_note_boundaries(
    timeline_events,
    bpm,
    long_note_threshold
):
    """
    元の音符の長さを使って、
    長い音符が終わる位置をtimeline境界に変換する。
    """

    boundaries = []

    if long_note_threshold is None:
        return boundaries

    seconds_per_quarter = 60 / bpm

    # source_idごとに1回だけ確認する
    source_items = {}

    for event in timeline_events:
        for item in event["items"]:
            source_items[item["source_id"]] = item

    # 長い音符の終了位置を集める
    long_note_end_offsets = set()

    for item in source_items.values():

        quarter_length = (
            item["end"] - item["start"]
        )

        length_seconds = (
            quarter_length
            * seconds_per_quarter
        )

        if length_seconds >= long_note_threshold:
            long_note_end_offsets.add(
                item["end"]
            )

    # 音符の終了位置を
    # timeline eventの境界番号に変換する
    for end_offset in sorted(long_note_end_offsets):

        for i, event in enumerate(timeline_events):

            if event["end"] == end_offset:

                boundary = i + 1

                if boundary < len(timeline_events):
                    boundaries.append(boundary)

                break

    return sorted(set(boundaries))


# ==========================================
# 区間分割位置の決定
# ==========================================

def detect_timeline_segment_boundaries(
    score,
    timeline_events,
    bpm,
    long_note_threshold=2.0
):
    """
    複縦線と長音符に基づく区間境界を統合し、
    楽譜の分割位置を決定する。
    """

    double_barline_offsets = get_double_barline_offsets(score)

    barline_boundaries = get_timeline_barline_boundaries(
        timeline_events,
        double_barline_offsets
    )

    long_note_boundaries = get_timeline_long_note_boundaries(
        timeline_events,
        bpm,
        long_note_threshold
    )

    boundaries = sorted(
        set(barline_boundaries + long_note_boundaries)
    )

    return boundaries
