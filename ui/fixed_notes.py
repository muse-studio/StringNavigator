
# 固定指番号の表示・解除・運指の再提案

import streamlit as st

from services.fingering_service import run_refingering
from ui.session import save_updated_score


# 固定指番号の一覧データの生成
def build_fixed_table(notes):

    return [
        {
            "番号": i + 1,
            "小節": note.get("measureNumber"),
            "声部": note.get("voiceId"),
            "MIDI": note.get("midi"),
            "固定指番号": note.get("fingering"),
        }
        for i, note in enumerate(notes)
    ]


# 固定指番号の選択肢の生成
def format_fixed_note(note):

    return (
        f"小節{note.get('measureNumber')} / "
        f"声部{note.get('voiceId')} / "
        f"MIDI{note.get('midi')} / "
        f"指番号{note.get('fingering')}"
    )


# 固定指番号の個別解除
def show_remove_control(notes):

    st.markdown("**固定指番号の個別解除**")

    # 解除する固定指番号の選択
    selected = st.selectbox(
        "解除する固定指番号を選択",
        options=list(range(len(notes))),
        format_func=lambda i: format_fixed_note(notes[i]),
        key="selected_fixed_to_remove",
    )

    # 固定条件の解除ボタン
    if st.button(
        "選択した固定条件を解除",
        key="remove_selected_fixed",
    ):

        # 選択された固定指番号の削除
        st.session_state["fixed_notes"].pop(selected)

        # 画面の再実行
        st.rerun()


# 現在の固定条件に基づく運指の再提案
def recalculate(settings, notes):

    # 楽譜ファイルの取得
    uploaded_file = settings["uploaded_file"]

    # 演奏技術プロフィールの取得
    profile = settings["profile"]

    # 固定条件の有無に応じたメッセージ
    if notes:
        message = "残りの固定条件で運指を再計算しています..."
        error_message = "残りの固定条件による再提案に失敗しました。"
    else:
        message = "固定条件なしで運指を再計算しています..."
        error_message = "固定条件なしの再提案に失敗しました。"

    try:

        # 運指再計算中のメッセージ表示
        with st.spinner(message):

            # 現在の固定条件と演奏条件による再提案
            xml_data, pdf_data = run_refingering(
                uploaded_file=uploaded_file,
                fixed_notes=notes,
                L=profile["L"],
                long_note_threshold=settings["threshold"],
                selected_positions=settings["positions"],
            )

        # 再提案結果の保存
        save_updated_score(xml_data, pdf_data)

        # 修正履歴を保持したまま画面を再実行
        st.rerun()

    # 再提案失敗時のエラー表示
    except Exception as error:
        st.error(error_message)
        st.exception(error)


# 固定条件に応じた再提案ボタンの表示
def show_recalculate_control(settings, notes):

    # 固定指番号が存在する場合
    if notes:

        st.markdown("**固定条件を反映した運指の再提案**")

        # 残りの固定条件による再提案ボタン
        label = "残りの固定条件で再提案"
        key = "refingering_after_removal"

    # 固定指番号が存在しない場合
    else:

        # 推定結果が存在しない場合は処理を終了
        if "result_musicxml" not in st.session_state:
            return

        # 固定条件なしの再提案ボタン
        label = "固定条件なしで再提案"
        key = "refingering_without_fixed"

    # 再提案ボタンの表示
    execute = st.button(
        label,
        key=key,
        disabled=(settings["uploaded_file"] is None),
    )

    # ボタン押下時の運指再提案
    if execute:

        # 固定指番号のコピー
        remaining = [
            note.copy()
            for note in notes
        ]

        # 現在の固定条件による再提案
        recalculate(settings, remaining)


# 固定指番号管理画面の表示
def show_fixed_notes(settings):

    st.subheader("現在の固定指番号")

    # 保存済み固定指番号の取得
    notes = st.session_state.get("fixed_notes", [])

    # 固定されている音符数の表示
    st.write("固定されている音符数:", len(notes))

    # 固定指番号が存在する場合
    if notes:

        # 固定指番号の一覧表示
        st.dataframe(
            build_fixed_table(notes),
            use_container_width=True,
            hide_index=True,
        )

        # 固定指番号の個別解除
        show_remove_control(notes)

    # 固定指番号が存在しない場合
    else:
        st.info("現在、固定されている指番号はありません。")

    # 現在の固定条件による再提案ボタンの表示
    show_recalculate_control(settings, notes)
