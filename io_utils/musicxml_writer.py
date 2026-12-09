"""
楽譜への運指の書き込み・出力処理

・運指の表示文字列の生成
・既存の運指表記の削除
・元の音符への運指の書き込み
・MusicXMLおよびPDFの出力
"""

from music21 import (
    articulations,
    expressions,
    note,
    chord,
    stream,
)

from generators.state_generator import Strings
from score.note_mapping import build_source_item_map


def fingering_label(state):

    string_name = Strings[state.sp][0]

    return f"{string_name}線-{state.fn}"





def clear_old_fingering_marks(score):

    # 同じファイルを何度も処理したとき、前回の運指表示が重ならないようにする

    for element in score.recurse().notes:

        if hasattr(element, "articulations"):

            element.articulations = [

                a for a in element.articulations

                if not isinstance(a, articulations.Fingering)

            ]

        if hasattr(element, "expressions"):

            element.expressions = [

                ex for ex in element.expressions

                if not (isinstance(ex, expressions.TextExpression) and str(ex.content).startswith("String:"))

            ]





def annotate_score_with_source_states(

        score,

        timeline_events,

        source_state_map):



    """

    source_idを使って、

    元のNote・Chordに運指を書き込む。

    """



    source_item_map = build_source_item_map(

        timeline_events

    )



    # 以前の運指表示を削除

    clear_old_fingering_marks(score)



    # =========================

    # 通常のNote

    # =========================

    for source_id, item in source_item_map.items():



        element = item["element"]



        if not isinstance(element, note.Note):

            continue



        state = source_state_map[source_id]



        # 指番号

        fingering = articulations.Fingering(

            str(state.fn)

        )

        voice = element.getContextByClass(stream.Voice)



        # このsource_idが現れるtimeline eventを探す

        is_polyphonic = False



        for timeline_event in timeline_events:

            source_ids = [

                event_item["source_id"]

                for event_item in timeline_event["items"]

            ]



            if source_id in source_ids:

                # 同時に2音以上鳴っている場合だけ二声部分として扱う

                if len(timeline_event["items"]) >= 2:

                    is_polyphonic = True

                break



        # 二声部分のVoice 2だけ下に表示

        if (

            is_polyphonic

            and voice is not None

            and str(voice.id) == "2"

        ):

            fingering.placement = "below"

        else:

            fingering.placement = "above"



        element.articulations.append(fingering)



        # 弦名

        text = expressions.TextExpression(

            f"String:{Strings[state.sp][0]}"

        )

        text.placement = "below"

        element.expressions.append(text)



    # =========================

    # Chord

    # =========================

    chord_groups = {}



    for source_id, item in source_item_map.items():



        element = item["element"]



        if not isinstance(element, chord.Chord):

            continue



        key = id(element)



        if key not in chord_groups:

            chord_groups[key] = {

                "element": element,

                "states": []

            }



        chord_groups[key]["states"].append(

            (

                item["pitch_index"],

                source_state_map[source_id]

            )

        )



    # Chordごとにまとめて書き込む

    for chord_data in chord_groups.values():



        element = chord_data["element"]



        # Chord内の低音→高音の順

        indexed_states = sorted(

            chord_data["states"],

            key=lambda x: x[0]

        )



        states = [

            state

            for pitch_index, state in indexed_states

        ]



        # 指番号は楽譜上で高音→低音の順に表示

        fingering_text = "\n".join(

            str(state.fn)

            for state in reversed(states)

        )



        fingering = articulations.Fingering(

            fingering_text

        )

        fingering.placement = "above"

        element.articulations.append(fingering)



        # 使用弦は低音→高音

        string_names = [

            Strings[state.sp][0]

            for state in states

        ]



        text = expressions.TextExpression(

            "String:" + "-".join(string_names)

        )

        text.placement = "below"

        element.expressions.append(text)



    print(

        f"Note書き込み完了"

    )

    print(

        f"Chord書き込み数: {len(chord_groups)}"

    )



def annotate_score_with_fingering(

        score,

        best_path,

        mode_name

):

    notes_in_score = list(

        score.recurse().notes

    )



    if len(notes_in_score) != len(best_path):

        raise ValueError(

            f"楽譜中の音数({len(notes_in_score)})と"

            f"推定結果({len(best_path)})が一致しません"

        )



    clear_old_fingering_marks(score)



    for element, music_state in zip(

        notes_in_score,

        best_path

    ):

        states = music_state.states

        state_count = len(states)



        # =========================

        # 単音の場合

        # =========================

        if state_count == 1:

            state = states[0]



            element.articulations.append(

                articulations.Fingering(

                    str(state.fn)

                )

            )



            text = expressions.TextExpression(

                f"String:{Strings[state.sp][0]}"

            )

            text.placement = "below"

            element.expressions.append(text)



        # =========================

        # 2～4重音の場合

        # =========================

        elif 2 <= state_count <= 4:

            # statesは低音から高音の順で入っている。

            # 楽譜上では高音から低音の順に表示する。

            fingering_text = "\n".join(

                str(state.fn)

                for state in reversed(states)

            )



            fingering = articulations.Fingering(

                fingering_text

            )

            fingering.placement = "above"

            element.articulations.append(fingering)



            # 使用弦は低音側から表示する

            # 例：String:G-D-A

            string_names = [

                Strings[state.sp][0]

                for state in states

            ]



            string_text = (

                "String:"

                + "-".join(string_names)

            )



            text = expressions.TextExpression(

                string_text

            )

            text.placement = "below"

            element.expressions.append(text)



        else:

            raise ValueError(

                "1音から4音までに対応しています。"

            )



    if score.metadata is None:

        from music21 import metadata

        score.metadata = metadata.Metadata()



    score.metadata.title = (

        f"Fingering Result - {mode_name}"

    )



    return score





def write_annotated_outputs(score, output_base):

    musicxml_path = output_base + ".musicxml"

    pdf_path = output_base + ".pdf"



    # MusicXMLはほぼ確実に出力できる

    written_musicxml = score.write("musicxml", fp=musicxml_path)

    print("\nMusicXML出力:", written_musicxml)



    # PDF出力は MuseScore など、music21が使う楽譜レンダラー設定が必要

    try:

        written_pdf = score.write("musicxml.pdf", fp=pdf_path)

        print("PDF出力:", written_pdf)

    except Exception as e:

        print("\nPDF出力に失敗しました。")

        print("原因: music21からPDFを書き出すには MuseScore の設定が必要な場合があります。")

        print("先に出力された .musicxml を MuseScore で開くとPDF保存できます。")

        print("エラー内容:", e)







# キャッシュ確認用

