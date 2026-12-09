
"""MusicXMLの読み込みと音高・音符長・テンポの取得。"""

from music21 import converter, tempo, note, chord


def load_musicxml(path):
    """楽譜、音高列、音符長（秒）、BPMを取得する。"""
    score = converter.parse(str(path))

    tempos = score.flatten().getElementsByClass(
        tempo.MetronomeMark
    )

    bpm = (
        tempos[0].number
        if tempos and tempos[0].number is not None
        else 120
    )

    sec_per_beat = 60 / bpm

    events = []
    lengths = []

    for element in score.flatten().notes:
        if isinstance(element, note.Note):
            pitches = [element.pitch.midi]

        elif isinstance(element, chord.Chord):
            pitches = sorted(p.midi for p in element.pitches)

            if not 2 <= len(pitches) <= 4:
                raise ValueError(
                    "1音から4音までに対応しています。"
                    f"{len(pitches)}音の重音があります。"
                )
        else:
            continue

        events.append(pitches)
        lengths.append(
            float(element.quarterLength) * sec_per_beat
        )

    print("BPM:", bpm)

    return score, events, lengths, bpm
