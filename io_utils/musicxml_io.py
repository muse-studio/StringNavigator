
"""
MusicXMLファイルの読み込み処理

・MusicXMLファイルの解析
・テンポの取得
・単音・重音の音高の取得
・音符長の秒単位への変換
"""

from music21 import converter, tempo, note, chord


def load_musicxml(path):
    """
    MusicXMLファイルを読み込み、楽譜情報を取得する。

    Returns:
        score: music21の楽譜オブジェクト
        events: 各音符・重音のMIDI音高のリスト
        note_lengths: 各音符・重音の長さ（秒）
        bpm: 楽譜のテンポ
    """

    score = converter.parse(str(path))

    # ==========================================
    # テンポの取得
    # ==========================================

    tempos = score.flatten().getElementsByClass(
        tempo.MetronomeMark
    )

    if len(tempos) > 0 and tempos[0].number is not None:
        bpm = tempos[0].number
    else:
        bpm = 120

    seconds_per_quarter = 60 / bpm

    events = []
    note_lengths = []

    # ==========================================
    # 音高・音符長の取得
    # ==========================================

    for element in score.flatten().notes:

        # 単音
        if isinstance(element, note.Note):
            events.append(
                [element.pitch.midi]
            )

            note_lengths.append(
                float(element.quarterLength)
                * seconds_per_quarter
            )

        # 2～4重音
        elif isinstance(element, chord.Chord):
            pitches = sorted(
                p.midi
                for p in element.pitches
            )

            if len(pitches) < 2 or len(pitches) > 4:
                raise ValueError(
                    "1音から4音までに対応しています。"
                    f"{len(pitches)}音の重音があります。"
                )

            events.append(pitches)

            note_lengths.append(
                float(element.quarterLength)
                * seconds_per_quarter
            )

    print("BPM:", bpm)

    return score, events, note_lengths, bpm
