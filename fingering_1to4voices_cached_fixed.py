import math
import tkinter as tk
from tkinter import filedialog
from pathlib import Path
from functools import lru_cache
from algorithms.fixed_fingering import filter_music_states_by_fixed_fingers
from algorithms.cost_parameters import PARAMS
from io_utils.musicxml_io import load_musicxml

from algorithms.dp import (
    estimate_fingering,
    estimate_fingering_segmented,
    state_to_text,
)

from score.note_mapping import (
    build_source_state_map,
    build_source_item_map,
)

from score.segmentation import (
    get_double_barline_offsets,
    get_timeline_barline_boundaries,
    get_timeline_long_note_boundaries,
    detect_timeline_segment_boundaries,
)

from score.timeline import (
    build_timeline_events,
    timeline_to_events,
)

from algorithms.sustained_notes import (
    is_same_held_state,
    sustained_notes_are_valid,
)

from algorithms.cost_single import (
    update_cost_parameters,
    expression_degree,
    normal_pdf,
    is_valid_state,
    C_SP_transition,
    C_HP_transition,
    C_FI_transition,
    transition_cost,
    C_SP_press,
    C_FN_press,
    C_HP_press,
    C_FI_press,
    pressing_cost,
)

from profiles.skill_profile import (
    POSITION_HP_MAP,
    get_allowed_hp,
    get_suzuki_skill_profile,
)

from music21 import (
    articulations,
    chord,
    converter,
    expressions,
    note,
    stream,
    tempo,
)

from generators.state_generator import (
    Fingers,
    FI_PATTERNS,
    Strings,
    finger_offset,
    generate_event_music_states,
    generate_states_cached,
)

from generators.state_generator import Strings, Fingers



from algorithms.cost_music_state import (
    music_state_pressing_cost,
    music_state_transition_cost,
)

def select_musicxml_file_dialog():
    root = tk.Tk()
    root.withdraw()



    file_path = filedialog.askopenfilename(

        title = "MusicXMLファイルを選択してください",

        filetypes = [

            ("MusicXML files", "*.musicxml *.xml *.mxl" ),

            ("Compressed MusicXML files", "*.mxl"),

            ("All files", "*.*"),

        ]

    )



    root.destroy()



    if not file_path:

        raise FileNotFoundError("MusicXMLファイルが選択されませんでした。")



    return Path(file_path)



def select_output_folder_dialog():

    root = tk.Tk()

    root.withdraw()



    folder_path = filedialog.askdirectory(

        title="PDFの保存先フォルダを選択してください"

    )



    root.destroy()



    if not folder_path:

        raise FileNotFoundError("保存先フォルダが選択されませんでした。")



    return Path(folder_path)







def input_float_with_default(label, default, positive=True):

    while True:

        text = input(f"{label} [{default}]: ").strip()



        if text == "":

            return float(default)



        try:

            value = float(text)

        except ValueError:

            print("数値で入力してください。例：1, 0.5, 3")

            continue



        if positive and value <= 0:

            print("0より大きい値を入力してください。")

            continue



        return value





def input_parameters():

    print("\n--- パラメータ設定 ---")

    print("何も入力せずEnterを押すと、[]内の値を使います。")

    print("sigma は σ ではなく σ^2（分散）の値として入力してください。")

    PARAMS["sigma2_1"] = input_float_with_default("sigma2_1 式(4) 弦移動", PARAMS["sigma2_1"])
    PARAMS["sigma2_2"] = input_float_with_default("sigma2_2 式(5) HP移動", PARAMS["sigma2_2"])
    PARAMS["k1"] = input_float_with_default("k1 式(6) FI移動", PARAMS["k1"])
    PARAMS["sigma2_3"] = input_float_with_default("sigma2_3 式(8) 弦押弦", PARAMS["sigma2_3"])
    PARAMS["k2"] = input_float_with_default("k2 式(9) 指番号", PARAMS["k2"])
    PARAMS["sigma2_4"] = input_float_with_default("sigma2_4 式(9) 指番号 表現側", PARAMS["sigma2_4"])
    PARAMS["sigma2_5"] = input_float_with_default("sigma2_5 式(10) HP押弦", PARAMS["sigma2_5"])
    PARAMS["k3"] = input_float_with_default("k3 式(11) FI押弦", PARAMS["k3"])


    # k や σ^2 を変えた後に、古いコスト計算結果が残らないようにする
    C_SP_transition.cache_clear()
    C_HP_transition.cache_clear()
    C_FI_transition.cache_clear()

    transition_cost.cache_clear()
    pressing_cost.cache_clear()

    print("\n設定されたパラメータ:")

    for key, value in PARAMS.items():
        print(f"{key} = {value}")


# 式(12)

def print_music_state_candidates(events):

    print("\n=== 1～4音の候補確認 ===")



    event_names = {

        1: "単音",

        2: "二重音",

        3: "三重音",

        4: "四重音",

    }



    for i, event in enumerate(events, start=1):

        candidates = generate_event_music_states(

            event,

            generate_states_cached

        )



        event_name = event_names[len(event)]



        print(

            f"\n{i}音目："

            f"{event_name} pitches={event}"

        )



        print(f"候補数：{len(candidates)}")



        for j, music_state in enumerate(

            candidates[:10],

            start=1

        ):

            print(f"候補{j}")



            states = music_state.states

            state_count = len(states)



            for state_index, state in enumerate(

                states,

                start=1

            ):

                if state_count == 1:

                    label = "単音"



                elif state_index == 1:

                    label = "最低音"



                elif state_index == state_count:

                    label = "最高音"



                else:

                    label = f"中間音{state_index - 1}"



                print(

                    f"  {label}："

                    + state_to_text(state)

                )



        if len(candidates) > 10:

            print(

                f"... 他 {len(candidates) - 10} 個"

            )





# 結果表示関数

def print_result(best_path):

    event_names = {

        1: "単音",

        2: "二重音",

        3: "三重音",

        4: "四重音",

    }



    for i, music_state in enumerate(

        best_path,

        start=1

    ):

        states = music_state.states

        state_count = len(states)

        event_name = event_names[state_count]



        print(f"{i}音目：{event_name}")



        for state_index, state in enumerate(

            states,

            start=1

        ):

            if state_count == 1:

                label = "単音"



            elif state_index == 1:

                label = "最低音"



            elif state_index == state_count:

                label = "最高音"



            else:

                label = f"中間音{state_index - 1}"



            print(

                f"  {label}："

                + state_to_text(state)

            )





def input_mode_and_L():

    print("\n--- 出力する運指の種類 ---")

    print("1: Beginner（初心者） L = infinity, e = 0")

    print("2: Intermediate（中級者） L を指定")



    while True:

        choice = input("どちらを楽譜に書き込みますか？ [1/2]: ").strip()

        if choice == "1":

            return "Beginner", math.inf

        if choice == "2":

            L_mid = input_float_with_default("Intermediate の L", 0.1)

            return "Intermediate", L_mid

        print("1 か 2 を入力してください。")





def input_long_note_threshold():

    print("\n--- 区切る長い音符の設定 ---")

    print("1: 長い音符でも区切る")

    print("2: 長い音符では区切らない（二重線のみ）")



    while True:

        choice = input("選んでください [1/2]: ").strip()



        if choice == "1":

            return input_float_with_default(

                "何秒以上の音符で区切りますか？",

                1.0

            )



        if choice == "2":

            return None



        print("1 か 2 を入力してください。")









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

def print_cache_info():

    print("\n--- cache info ---")

    print("generate_states_cached:", generate_states_cached.cache_info())

    print("transition_cost:", transition_cost.cache_info())

    print("pressing_cost:", pressing_cost.cache_info())





# 実行部分

if __name__ == "__main__":



    # MusicXMLを選択

    xml_path = select_musicxml_file_dialog()



    print("\n選択されたMusicXMLファイル：")

    print(xml_path)



    # MusicXML読み込み

    score, _, _, bpm = load_musicxml(xml_path)



    # 二声を含め、時間軸に沿ったeventを作成

    timeline_events = build_timeline_events(score)



    events, note_lengths = timeline_to_events(

        timeline_events,

        bpm

    )



    # パラメータ設定

    input_parameters()



    # Beginner / Intermediate

    mode_name, L = input_mode_and_L()



    print(f"\n{mode_name}")



    # 長い音符で区切るか設定

    long_note_threshold = input_long_note_threshold()



    # DP実行

    best_path = estimate_fingering_segmented(

        score,

        events,

        note_lengths,

        timeline_events,

        bpm,

        L,

        long_note_threshold=long_note_threshold

    )



    # timeline上の結果を

    # 元の音符のsource_idに対応させる

    source_state_map = build_source_state_map(

        timeline_events,

        best_path

    )



    # 楽譜へ運指を書き込む

    annotate_score_with_source_states(

        score,

        timeline_events,

        source_state_map

    )



    # 保存先を選択

    output_dir = select_output_folder_dialog()



    print("\nPDF保存先フォルダ：")

    print(output_dir)



    output_name = input(

        "\n出力ファイル名（拡張子なし、未入力なら fingering_result）:"

    ).strip()



    if output_name == "":

        output_name = "fingering_result"



    output_base = str(

        output_dir / output_name

    )



    # MusicXML / PDF出力

    write_annotated_outputs(

        score,

        output_base

    )



    # キャッシュ情報

    print_cache_info()