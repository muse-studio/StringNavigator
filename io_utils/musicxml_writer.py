
"""元の楽譜への指番号・使用弦の書き込み。"""

from music21 import articulations, expressions, note, chord, stream

from generators.state_generator import STRINGS
from score.note_mapping import build_source_item_map


def clear_old_fingering_marks(score):
    """以前の指番号と使用弦の表記を削除する。"""
    for element in score.recurse().notes:
        if hasattr(element, "articulations"):
            element.articulations = [
                a for a in element.articulations
                if not isinstance(a, articulations.Fingering)
            ]

        if hasattr(element, "expressions"):
            element.expressions = [
                ex for ex in element.expressions
                if not (
                    isinstance(ex, expressions.TextExpression)
                    and str(ex.content).startswith("String:")
                )
            ]


def add_fingering_marks(element, states, placement="above"):
    """音符に指番号と使用弦を書き込む。"""
    # 指番号は高音側から表示する
    fingers = "\n".join(
        str(state.fn)
        for state in reversed(states)
    )

    fingering = articulations.Fingering(fingers)
    fingering.placement = placement
    element.articulations.append(fingering)

    # 使用弦は低音側から表示する
    strings = "-".join(
        STRINGS[state.sp][0]
        for state in states
    )

    text = expressions.TextExpression(f"String:{strings}")
    text.placement = "below"
    element.expressions.append(text)


def build_polyphonic_map(timeline_events):
    """各音符が最初に現れるイベントの重なりを記録する。"""
    polyphonic = {}

    for event in timeline_events:
        is_polyphonic = len(event["items"]) >= 2

        for item in event["items"]:
            polyphonic.setdefault(
                item["source_id"],
                is_polyphonic,
            )

    return polyphonic


def get_note_placement(element, is_polyphonic):
    """単音の指番号の表示位置を決定する。"""
    voice = element.getContextByClass(stream.Voice)

    if (
        is_polyphonic
        and voice is not None
        and str(voice.id) == "2"
    ):
        return "below"

    return "above"


def annotate_score_with_source_states(
    score,
    timeline_events,
    source_state_map,
):
    """source_idを使って元の音符に運指を書き込む。"""
    item_map = build_source_item_map(timeline_events)
    polyphonic = build_polyphonic_map(timeline_events)

    clear_old_fingering_marks(score)

    chord_groups = {}

    # 単音への書き込みと重音のグループ化
    for source_id, item in item_map.items():
        element = item["element"]

        if isinstance(element, note.Note):
            state = source_state_map[source_id]

            placement = get_note_placement(
                element,
                polyphonic[source_id],
            )

            add_fingering_marks(
                element,
                [state],
                placement,
            )

        elif isinstance(element, chord.Chord):
            group = chord_groups.setdefault(
                id(element),
                {
                    "element": element,
                    "states": [],
                },
            )

            group["states"].append((
                item["pitch_index"],
                source_state_map[source_id],
            ))

    # 重音ごとに運指をまとめて書き込む
    for group in chord_groups.values():
        indexed_states = sorted(
            group["states"],
            key=lambda pair: pair[0],
        )

        states = [
            state
            for _, state in indexed_states
        ]

        add_fingering_marks(group["element"], states)

    print("Note書き込み完了")
    print(f"Chord書き込み数: {len(chord_groups)}")
