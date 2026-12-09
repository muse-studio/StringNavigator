
"""動的計画法による運指推定と区間ごとの運指提案を行う。"""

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
from algorithms.sustained_notes import sustained_notes_are_valid
from score.segmentation import detect_timeline_segment_boundaries


# 入力確認・候補生成

def validate_inputs(events, lengths, timeline, fixed):
    """イベント数と各入力データの長さを確認する。"""
    count = len(events)

    if count != len(lengths):
        raise ValueError(
            "eventsとnote_lengthsの長さが一致していません"
        )

    if timeline is not None and count != len(timeline):
        raise ValueError(
            "eventsとtimeline_eventsの長さが一致していません"
        )

    if fixed is not None and count != len(fixed):
        raise ValueError(
            "eventsとfixed_fingers_by_eventの長さが一致していません"
        )


def build_candidates(events, positions, fixed):
    """運指候補を生成し、ポジションと固定指番号で絞り込む。"""
    candidates = [
        generate_event_music_states(event, generate_states_cached)
        for event in events
    ]

    allowed_hp = get_allowed_hp(positions)

    # 使用ポジションによる制限
    if allowed_hp is not None:
        candidates = [
            [
                candidate
                for candidate in states
                if all(
                    state.fn == 0 or state.hp in allowed_hp
                    for state in candidate.states
                )
            ]
            for states in candidates
        ]

    # 固定指番号による制限
    if fixed is not None:
        candidates = [
            filter_music_states_by_fixed_fingers(states, fixed[i])
            for i, states in enumerate(candidates)
        ]

    # 候補が存在しないイベントを確認する
    for i, states in enumerate(candidates):
        if not states:
            raise ValueError(
                f"\n失敗したイベント番号（区間内・0始まり）: {i}"
                f"\n音高（MIDI）: {events[i]}"
                f"\n固定指番号: "
                f"{fixed[i] if fixed is not None else None}"
                f"\n選択ポジション: {positions}"
                f"\n許可されたHP: "
                f"{sorted(allowed_hp) if allowed_hp is not None else None}"
            )

    return candidates


# 動的計画法

def estimate_fingering(
    events,
    note_lengths,
    L,
    timeline_events=None,
    selected_positions=None,
    fixed_fingers_by_event=None,
):
    """総コストが最小となる運指経路をDPで求める。"""
    validate_inputs(
        events,
        note_lengths,
        timeline_events,
        fixed_fingers_by_event,
    )

    if not events:
        return []

    candidates = build_candidates(
        events,
        selected_positions,
        fixed_fingers_by_event,
    )

    count = len(events)
    dp = []
    back = []

    # 最初のイベントの初期化
    e = expression_degree(note_lengths[0], L)
    first_dp = {}
    first_back = {}

    for state in candidates[0]:
        first_dp[state] = music_state_pressing_cost(
            state,
            events[0],
            e,
            pressing_cost,
            C_HP_press,
            C_FI_press,
        )
        first_back[state] = None

    dp.append(first_dp)
    back.append(first_back)

    # 2番目以降のイベントの最適経路を探索する
    for n in range(1, count):
        e = expression_degree(note_lengths[n], L)

        curr_dp = {}
        curr_back = {}

        for curr_state in candidates[n]:
            best_cost = math.inf
            best_prev = None

            for prev_state in candidates[n - 1]:

                # 継続中の音符の運指を維持する
                if timeline_events is not None:
                    if not sustained_notes_are_valid(
                        prev_state,
                        curr_state,
                        timeline_events[n - 1],
                        timeline_events[n],
                    ):
                        continue

                # 累積コスト + 遷移コスト + 押弦コスト
                cost = (
                    dp[n - 1][prev_state]
                    + music_state_transition_cost(
                        prev_state,
                        curr_state,
                        transition_cost,
                    )
                    + music_state_pressing_cost(
                        curr_state,
                        events[n],
                        e,
                        pressing_cost,
                        C_HP_press,
                        C_FI_press,
                    )
                )

                if cost < best_cost:
                    best_cost = cost
                    best_prev = prev_state

            curr_dp[curr_state] = best_cost
            curr_back[curr_state] = best_prev

        # 到達可能な候補が存在するか確認する
        if not any(cost < math.inf for cost in curr_dp.values()):
            print_dp_error(
                n,
                events,
                timeline_events,
                dp[n - 1],
                candidates[n],
            )

            raise RuntimeError(
                f"event {n} に到達できるMusicStateがありません"
            )

        dp.append(curr_dp)
        back.append(curr_back)

    return restore_path(dp, back)


def restore_path(dp, back):
    """DPの記録から最小コストの運指経路を復元する。"""
    state = min(dp[-1], key=dp[-1].get)
    path = [state]

    for n in range(len(dp) - 1, 0, -1):
        state = back[n][state]
        path.append(state)

    path.reverse()

    return path


# 区間ごとの運指推定

def estimate_fingering_segmented(
    score,
    events,
    note_lengths,
    timeline_events,
    bpm,
    L,
    long_note_threshold=2.0,
    selected_positions=None,
    fixed_fingers_by_event=None,
):
    """楽譜を区間に分割し、区間ごとに運指を推定する。"""
    boundaries = detect_timeline_segment_boundaries(
        score,
        timeline_events,
        bpm,
        long_note_threshold,
    )

    segments = []
    start = 0

    for end in boundaries:
        segments.append((start, end))
        start = end

    segments.append((start, len(events)))

    print(f"\n{len(segments)}個の区間に分割しました")

    path = []

    for i, (start, end) in enumerate(segments):
        print(
            f"\r[{i + 1}/{len(segments)}] "
            f"{end - start}音 DP実行中...",
            end="",
            flush=True,
        )

        fixed = (
            fixed_fingers_by_event[start:end]
            if fixed_fingers_by_event is not None
            else None
        )

        segment_path = estimate_fingering(
            events[start:end],
            note_lengths[start:end],
            L,
            timeline_events[start:end],
            selected_positions=selected_positions,
            fixed_fingers_by_event=fixed,
        )

        path.extend(segment_path)

    print()

    return path


# デバッグ情報

def state_to_text(state):
    """運指状態を確認用の文字列に変換する。"""
    string_name = STRINGS[state.sp][0]

    return (
        f"{string_name}線, {state.fn}指, "
        f"HP={state.hp}, FI={state.fi}"
    )


def print_dp_error(n, events, timeline, prev_dp, curr_candidates):
    """DP経路が存在しない場合の原因調査用情報を表示する。"""
    print("\n=== DP経路なし ===")
    print("event番号:", n)
    print("前event:", events[n - 1])
    print("現在event:", events[n])

    if timeline is None:
        return

    prev_items = timeline[n - 1]["items"]
    curr_items = timeline[n]["items"]

    prev_ids = [item["source_id"] for item in prev_items]
    curr_ids = [item["source_id"] for item in curr_items]

    print("前source_ids:", prev_ids)
    print("現在source_ids:", curr_ids)
    print("\n--- 継続音の候補確認 ---")

    common_ids = set(prev_ids) & set(curr_ids)

    for sid in common_ids:
        prev_idx = prev_ids.index(sid)
        curr_idx = curr_ids.index(sid)

        prev_states = {
            state.states[prev_idx]
            for state, cost in prev_dp.items()
            if cost < math.inf
        }

        curr_states = {
            state.states[curr_idx]
            for state in curr_candidates
        }

        common_states = prev_states & curr_states

        print(f"\nsource_id={sid}")

        print("前eventで到達可能なState:")
        for state in prev_states:
            print(" ", state_to_text(state))

        print("現在eventの候補State:")
        for state in curr_states:
            print(" ", state_to_text(state))

        print("共通State:")
        for state in common_states:
            print(" ", state_to_text(state))

        print("共通State数:", len(common_states))
