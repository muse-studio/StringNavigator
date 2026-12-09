"""
動的計画法による運指推定処理

・運指候補の生成と絞り込み
・固定運指と保持音の制約判定
・押弦コストと遷移コストの評価
・最適な運指経路の探索
・区間ごとの運指推定
"""

import math

from generators.state_generator import (
    STRINGS,
    generate_event_music_states,
    generate_states_cached,
)

from profiles.skill_profile import get_allowed_hp

from algorithms.fixed_fingering import (
    filter_music_states_by_fixed_fingers,
)

from algorithms.cost_single import (
    expression_degree,
    pressing_cost,
    transition_cost,
    C_HP_press,
    C_FI_press,
)

from algorithms.cost_music_state import (
    music_state_pressing_cost,
    music_state_transition_cost,
)

from algorithms.sustained_notes import (
    sustained_notes_are_valid,
)

from score.segmentation import (
    detect_timeline_segment_boundaries,
)


def estimate_fingering(
        events,
        note_lengths,
        L,
        timeline_events=None,
        selected_positions=None,
        fixed_fingers_by_event = None
):



    if len(events) != len(note_lengths):

        raise ValueError(

            "eventsとnote_lengthsの長さが一致していません"

        )



    if (

            timeline_events is not None
            and len(events) != len(timeline_events)

        ):

            raise ValueError(
                "events と timeline_events の長さが一致していません"
            )

    if (
        fixed_fingers_by_event is not None
        and len(events) != len(fixed_fingers_by_event)
    ):
        raise ValueError(
            "events と fixed_fingers_by_event の長さが一致していません"
        )



    # 単音・二重音・三重音・四重音を
    # MusicStateとして候補生成する

    all_music_states = [
        generate_event_music_states(event, generate_states_cached)
        for event in events
    ]

    # 選択したポジションに対応するHPを取得
    allowed_hp = get_allowed_hp(selected_positions)

    # 使用できないポジションの候補を除外
    if allowed_hp is not None:
        all_music_states = [
            [
                music_state
                for music_state in music_states
                if all(
                    state.fn == 0 or state.hp in allowed_hp
                    for state in music_state.states
                )
            ]
            for music_states in all_music_states
        ]

    # 固定指番号に一致する運指候補だけを残す
    if fixed_fingers_by_event is not None:
        all_music_states = [
            filter_music_states_by_fixed_fingers(
                music_states,
                events[i],
                fixed_fingers_by_event[i]
            )
            for i, music_states in enumerate(all_music_states)
        ]

    for i, music_states in enumerate(all_music_states):

        if len(music_states) == 0:

            raise ValueError(
                f"\n失敗したイベント番号（区間内・0始まり）: {i}"
                f"\n音高（MIDI）: {events[i]}"
                f"\n固定指番号: "
                f"{fixed_fingers_by_event[i] if fixed_fingers_by_event is not None else None}"
                f"\n選択ポジション: {selected_positions}"
                f"\n許可されたHP: {sorted(allowed_hp) if allowed_hp is not None else None}"
            )



    N = len(events)



    dp = []

    back = []



    # 1音目

    first_dp = {}

    first_back = {}



    e0 = expression_degree(note_lengths[0], L)



    for music_state in all_music_states[0]:

        first_dp[music_state] = (

            music_state_pressing_cost(

                music_state,

                events[0],

                e0,

                pressing_cost,

                C_HP_press,

                C_FI_press

            )

        )

        first_back[music_state] = None



    dp.append(first_dp)

    back.append(first_back)



    # 2音目以降

    for n in range(1, N):

        e = expression_degree(note_lengths[n], L)



        current_dp = {}

        current_back = {}



        for music_state_j in all_music_states[n]:

            best_cost = math.inf

            best_prev = None



            for music_state_i in all_music_states[n - 1]:



                if timeline_events is not None:



                    if not sustained_notes_are_valid(

                        music_state_i,

                        music_state_j,

                        timeline_events[n - 1],

                        timeline_events[n]

                    ):

                        continue



                cost = (

                    dp[n - 1][music_state_i]

                    + music_state_transition_cost(

                        music_state_i,

                        music_state_j,

                        transition_cost

                    )

                    + music_state_pressing_cost(

                        music_state_j,

                        events[n],

                        e,

                        pressing_cost,

                        C_HP_press,

                        C_FI_press

                    )

                )



                if cost < best_cost:

                    best_cost = cost

                    best_prev = music_state_i



            current_dp[music_state_j] = best_cost

            current_back[music_state_j] = best_prev



        reachable_states = [

            music_state

            for music_state, cost in current_dp.items()

            if cost < math.inf

        ]



        if not reachable_states:

            print("\n=== DP経路なし ===")

            print("event番号:", n)

            print("前event:", events[n - 1])

            print("現在event:", events[n])



            if timeline_events is not None:

                print(

                    "前source_ids:",

                    [

                        item["source_id"]

                        for item in timeline_events[n - 1]["items"]

                    ]

                )

                print(

                    "現在source_ids:",

                    [

                        item["source_id"]

                        for item in timeline_events[n]["items"]

                    ]

                )



            print("\n--- 継続音の候補確認 ---")



            common_ids = (

                {

                    item["source_id"]

                    for item in timeline_events[n - 1]["items"]

                }

                &

                {

                    item["source_id"]

                    for item in timeline_events[n]["items"]

                }

            )



            for source_id in common_ids:



                prev_index = next(

                    i

                    for i, item in enumerate(

                        timeline_events[n - 1]["items"]

                    )

                    if item["source_id"] == source_id

                )



                curr_index = next(

                    i

                    for i, item in enumerate(

                        timeline_events[n]["items"]

                    )

                    if item["source_id"] == source_id

                )



                print(

                    f"\nsource_id={source_id}"

                )



                print("前eventで到達可能なState:")



                prev_held_states = set()



                for music_state, cost in dp[n - 1].items():



                    if cost < math.inf:

                        state = music_state.states[prev_index]

                        prev_held_states.add(state)



                for state in prev_held_states:

                    print(

                        " ",

                        state_to_text(state)

                    )



                print("現在eventの候補State:")



                curr_held_states = set()



                for music_state in all_music_states[n]:

                    state = music_state.states[curr_index]

                    curr_held_states.add(state)



                for state in curr_held_states:

                    print(

                        " ",

                        state_to_text(state)

                    )



                print("共通State:")



                common_states = (

                    prev_held_states

                    & curr_held_states

                )



                for state in common_states:

                    print(

                        " ",

                        state_to_text(state)

                    )



                print(

                    "共通State数:",

                    len(common_states)

                )





            raise RuntimeError(

                f"event {n} に到達できるMusicStateがありません"

            )





        dp.append(current_dp)

        back.append(current_back)



    last_music_state = min(dp[-1], key=dp[-1].get)



    best_path = [last_music_state]



    for n in range(N - 1, 0, -1):

        last_music_state = back[n][last_music_state]

        best_path.append(last_music_state)



    best_path.reverse()

    return best_path



def estimate_fingering_segmented(
    score,
    events,
    note_lengths,
    timeline_events,
    bpm,
    L,
    long_note_threshold=2.0,
    selected_positions=None,
    fixed_fingers_by_event=None
):



    boundaries = detect_timeline_segment_boundaries(

        score,

        timeline_events,

        bpm,

        long_note_threshold

    )



    segments = []



    start = 0



    for end in boundaries:

        segments.append((start, end))

        start = end



    segments.append((start, len(events)))



    print(f"\n{len(segments)}個の区間に分割しました")



    best_path = []



    for seg_no, (s, e) in enumerate(segments):



        print(

            f"\r[{seg_no+1}/{len(segments)}] "

            f"{e-s}音 DP実行中...",

            end="",

            flush=True

        )



        segment_path = estimate_fingering(
        events[s:e],
        note_lengths[s:e],
        L,
        timeline_events[s:e],
        selected_positions=selected_positions,
        fixed_fingers_by_event=(
            fixed_fingers_by_event[s:e]
            if fixed_fingers_by_event is not None
            else None
        )
    )



        best_path.extend(segment_path)



    print()



    return best_path

# MusicXML読み込み関数

# MusicXML読み込み関数

def state_to_text(state):

    string_name = STRINGS[state.sp][0]

    return f"{string_name}線, {state.fn}指, HP={state.hp}, FI={state.fi}"



