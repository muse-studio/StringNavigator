import hashlib
import base64
import tempfile
import time
from components.editor import score_editor
from algorithms.fixed_fingering import build_fixed_fingers_by_event

from services.fingering_service import (
    run_fingering,
    run_refingering,
)

from pathlib import Path

import streamlit as st

from io_utils.musicxml_io import load_musicxml
from score.timeline import build_timeline_events


from io_utils.score_preview import create_score_preview

from services.edit_service import (
    merge_edits,
    build_edit_history,
)

from ui.settings import show_settings

from ui.session import (
    init_session,
    clear_results,
    save_results,
    save_updated_score,
)













# ==========================================
# ページの基本設定
# ==========================================

st.set_page_config(
    page_title="StringNavigator",
    page_icon="🎻",
    layout="wide"
)

init_session()


# ==========================================
# primaryボタンだけ赤色にする
# ==========================================

st.markdown(
    """
    <style>
    /* 通常のprimaryボタン */
    div[data-testid="stButton"] button[kind="primary"] {
        background-color: #ff4b4b !important;
        border-color: #ff4b4b !important;
        color: white !important;
    }

    div[data-testid="stButton"] button[kind="primary"]:hover {
        background-color: #e84343 !important;
        border-color: #e84343 !important;
        color: white !important;
    }

    /* ダウンロードボタン */
    div[data-testid="stDownloadButton"] button[kind="primary"] {
        background-color: #ff4b4b !important;
        border-color: #ff4b4b !important;
        color: white !important;
    }

    div[data-testid="stDownloadButton"] button[kind="primary"]:hover {
        background-color: #e84343 !important;
        border-color: #e84343 !important;
        color: white !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)



# ==========================================
# タイトル・説明
# ==========================================

st.title("🎻 StringNavigator")

st.write(
    "MusicXML形式の楽譜から、"
    "ヴァイオリンの運指を提案します。"
)

st.divider()


# ==========================================
# 左右の表示領域
# ==========================================

left_column, right_column = st.columns(
    [1, 1.5],
    gap="large"
)


# ==========================================
# 左側：操作欄
# ==========================================

with left_column:

    settings = show_settings()

    device_mode = settings["device"]
    uploaded_file = settings["uploaded_file"]
    output_file_name = settings["output_name"]
    skill_profile = settings["profile"]
    selected_positions = settings["positions"]
    long_note_threshold = settings["threshold"]
    L = skill_profile["L"]

    st.subheader("5. 運指を提案")

    execute_button = st.button(
        "運指を提案する",
        type="primary",
        use_container_width=True,
        disabled=(
            uploaded_file is None
            or not output_file_name.strip()
        )
    )


    # ==========================================
    # MusicXML読み込み・運指推定・結果作成
    # ==========================================

    if execute_button:

        try:

            with st.spinner(
                "運指を計算し、"
                "結果の楽譜を作成しています..."
            ):

                result = run_fingering(
                    uploaded_file=uploaded_file,
                    L=L,
                    long_note_threshold=long_note_threshold,
                    selected_positions=selected_positions,
                )

                save_results(
                    result,
                    output_file_name,
                    skill_profile["skill_level"],
                )

        except Exception as error:

            st.error(
                "運指を推定できませんでした。"
            )

            with st.expander("エラーの詳細"):
                st.exception(error)


    # ==========================================
    # 保存済みの推定結果
    # ==========================================

    if (
        "result_musicxml"
        in st.session_state
    ):

        st.success(
            "運指推定が完了しました。"
        )

        st.write(
            f"演奏レベル："
            f"{st.session_state['result_level']}"
        )

        st.write(
            f"読み込んだ音符数："
            f"{st.session_state['result_event_count']}"
        )

        st.write(
            f"推定した運指数："
            f"{st.session_state['result_path_count']}"
        )


        # ----------------------------------
        # 処理時間
        # ----------------------------------

        with st.expander("処理時間"):

            st.write(
                f"楽譜の読み込み："
                f"{st.session_state['result_load_seconds']:.2f}秒"
            )

            st.write(
                f"運指の推定："
                f"{st.session_state['result_estimate_seconds']:.2f}秒"
            )

            st.write(
                f"結果ファイルの作成："
                f"{st.session_state['result_output_seconds']:.2f}秒"
            )

            st.write(
                f"合計："
                f"{st.session_state['result_total_seconds']:.2f}秒"
            )


        # ----------------------------------
        # ダウンロード・やり直し
        # ----------------------------------

        st.subheader(
            "6. 結果を保存"
        )

        # ----------------------------------
        # 端末ごとにダウンロード表示を変更
        # ----------------------------------

        if device_mode == "PC":

            musicxml_column, pdf_column = st.columns(2)

            with musicxml_column:

                st.download_button(
                    label="MusicXMLをダウンロード",
                    data=st.session_state[
                        "result_musicxml"
                    ],
                    file_name=st.session_state[
                        "result_download_name"
                    ],
                    mime="application/octet-stream",
                    type="primary",
                    use_container_width=True
                )

            with pdf_column:

                st.download_button(
                    label="PDFをダウンロード",
                    data=st.session_state[
                        "result_pdf"
                    ],
                    file_name=st.session_state[
                        "result_pdf_download_name"
                    ],
                    mime="application/pdf",
                    type="primary",
                    use_container_width=True
                )

        else:

            st.download_button(
                label="PDFをダウンロード",
                data=st.session_state[
                    "result_pdf"
                ],
                file_name=st.session_state[
                    "result_pdf_download_name"
                ],
                mime="application/octet-stream",
                type="primary",
                use_container_width=True
            )


        retry_button = st.button(
            "条件を変えてやり直す",
            use_container_width=True
        )


        st.caption(
            "保存先はブラウザの設定に従います。"
        )


        

        # ----------------------------------
        # やり直し処理
        # ----------------------------------

        if retry_button:
            clear_results()
            st.rerun()


# ==========================================
# 右側：楽譜プレビュー欄
# ==========================================

with right_column:

    st.subheader("楽譜プレビュー")

    with st.container(border=True):

        if uploaded_file is None:

            st.info(
                "MusicXMLファイルを選択すると、"
                "ここに楽譜を表示します。"
            )

        else:

            try:

                # ==================================
                # 表示する楽譜の選択
                # ==================================

                preview_options = [
                    "推定前"
                ]

                if (
                    "result_musicxml"
                    in st.session_state
                ):
                    preview_options.append(
                        "推定後"
                    )


                preview_mode = st.radio(
                    "表示する楽譜",
                    options=preview_options,
                    horizontal=True,
                    key="preview_mode"
                )


                # ==================================
                # 表示する楽譜データ
                # ==================================

                if preview_mode == "推定前":

                    file_data = (
                        uploaded_file.getvalue()
                    )

                    file_suffix = Path(
                        uploaded_file.name
                    ).suffix

                else:

                    file_data = (
                        st.session_state[
                            "result_musicxml"
                        ]
                    )

                    file_suffix = ".musicxml"


                # ==================================
                # 楽譜の識別
                # ==================================

                preview_start = (
                    time.perf_counter()
                )

                file_id = hashlib.sha256(
                    file_data
                ).hexdigest()


                # ==================================
                # 楽譜画像の作成
                # ==================================

                with st.spinner(
                    "楽譜を表示しています..."
                ):

                    preview_images = (
                        create_score_preview(
                            file_data,
                            file_suffix
                        )
                    )

                preview_seconds = (
                    time.perf_counter()
                    - preview_start
                )


                # ==================================
                # 表示楽譜が変わった場合
                # ==================================

                if (
                    st.session_state.get(
                        "preview_file_id"
                    )
                    != file_id
                ):

                    st.session_state[
                        "preview_file_id"
                    ] = file_id

                    st.session_state[
                        "preview_page"
                    ] = 0


                # ==================================
                # 現在のページ
                # ==================================

                page_count = len(
                    preview_images
                )

                current_page = (
                    st.session_state.get(
                        "preview_page",
                        0
                    )
                )

                current_page = max(
                    0,
                    min(
                        current_page,
                        page_count - 1
                    )
                )

                st.session_state[
                    "preview_page"
                ] = current_page


                # ==================================
                # ページ移動
                # ==================================

                (
                    previous_column,
                    page_column,
                    next_column
                ) = st.columns(
                    [1, 2, 1]
                )


                with previous_column:

                    previous_button = st.button(
                        "← 前へ",
                        disabled=(
                            current_page == 0
                        ),
                        use_container_width=True,
                        key="preview_previous"
                    )


                with page_column:

                    st.markdown(
                        (
                            "<p style='text-align:center;'>"
                            f"{current_page + 1} / "
                            f"{page_count} ページ"
                            "</p>"
                        ),
                        unsafe_allow_html=True
                    )


                with next_column:

                    next_button = st.button(
                        "次へ →",
                        disabled=(
                            current_page
                            == page_count - 1
                        ),
                        use_container_width=True,
                        key="preview_next"
                    )


                # ==================================
                # 前のページへ移動
                # ==================================

                if previous_button:

                    st.session_state[
                        "preview_page"
                    ] = (
                        current_page - 1
                    )

                    st.rerun()


                # ==================================
                # 次のページへ移動
                # ==================================

                if next_button:

                    st.session_state[
                        "preview_page"
                    ] = (
                        current_page + 1
                    )

                    st.rerun()


                # ==================================
                # 現在のページを表示
                # ==================================

                image_base64 = base64.b64encode(
                    preview_images[current_page]
                ).decode("utf-8")

                st.markdown(
                    f"""
                    <div style="width:100%; text-align:center;">
                        <img
                            src="data:image/jpeg;base64,{image_base64}"
                            style="
                                width:100%;
                                height:auto;
                                display:block;
                            "
                        >
                    </div>
                    """,
                    unsafe_allow_html=True
                )


                st.caption(
                    f"プレビュー表示："
                    f"{preview_seconds:.2f}秒"
                )


            except Exception as error:

                st.warning(
                    "楽譜のプレビューを"
                    "表示できませんでした。"
                )

                with st.expander(
                    "プレビューエラーの詳細"
                ):

                    st.exception(error)


# ==========================================
# 運指付き楽譜の編集
# ==========================================

# ==========================================
# 過去の修正指番号を保持
# ==========================================



if "result_musicxml" in st.session_state:

    st.divider()

    st.subheader("運指付き楽譜の編集")

    st.caption(
        "運指推定後の楽譜を表示します。"
    )

    musicxml_data = st.session_state[
        "result_musicxml"
    ]

    if isinstance(musicxml_data, bytes):
        musicxml_text = musicxml_data.decode("utf-8")
    else:
        musicxml_text = musicxml_data

    editor_result = score_editor(
        data={"musicxml": musicxml_text},
        key="main_score_editor",
    )

    # JavaScriptから指番号の修正情報を取得
    if editor_result is not None:

        edited_notes = getattr(
            editor_result,
            "edited_notes",
            None
        )

        if edited_notes is not None:

            st.write("修正した指番号")
            st.json(edited_notes)


            # 元のMusicXMLから再提案用の楽譜を読み込む
            if uploaded_file is not None:

                with tempfile.TemporaryDirectory() as temp_dir:

                    input_suffix = Path(uploaded_file.name).suffix

                    original_path = (
                        Path(temp_dir) / f"original{input_suffix}"
                    )

                    original_path.write_bytes(
                        uploaded_file.getvalue()
                    )

                    original_score, _, _, original_bpm = load_musicxml(
                        original_path
                    )

                    original_timeline = build_timeline_events(
                        original_score
                    )

                    fixed = build_fixed_fingers_by_event(
                        original_timeline,
                        edited_notes
                    )

                    fixed_summary = [
                        (i, item)
                        for i, item in enumerate(fixed)
                        if item
                    ]

                    st.write("DP用の固定指番号")
                    st.write(fixed_summary)

                    st.write("BPM:", original_bpm)

                    # ==========================================
                    # 固定指番号による運指の再提案
                    # ==========================================

                    keep_previous = st.checkbox(
                        "過去の修正を維持する",
                        value=True,
                        key="keep_previous_fingering",
                        help=(
                            "ON：過去と今回の修正を固定します。"
                            "OFF：今回の修正だけを固定します。"
                        ),
                    )

                    if st.button(
                        "固定指番号で再提案",
                        key="main_refingering_button"
                    ):

                        try:
                            # 過去の修正を利用するか選択
                            merged_notes = merge_edits(
                                st.session_state["fixed_notes"],
                                edited_notes,
                                keep_previous,
                            )

                            # 統合した修正情報をDP用固定条件に変換
                            fixed = build_fixed_fingers_by_event(
                                original_timeline,
                                merged_notes
                            )

                            with st.spinner("運指を再計算しています..."):

                                updated_musicxml, updated_pdf = run_refingering(
                                    uploaded_file=uploaded_file,
                                    fixed_notes=merged_notes,
                                    L=L,
                                    long_note_threshold=long_note_threshold,
                                    selected_positions=selected_positions
                                )
                            # 再提案が成功した場合のみ固定情報を保存
                            st.session_state["fixed_notes"] = merged_notes    

                            # 今回の修正を履歴に追加
                            st.session_state["edit_history"].extend(
                                build_edit_history(edited_notes)
                            )

                            save_updated_score(
                                updated_musicxml,
                                updated_pdf,
                            )

                            # 画面を更新
                            st.rerun()

                        except Exception as error:
                            st.error(
                                "固定指番号による再提案に失敗しました。"
                            )
                            st.exception(error)

# ==========================================
# 現在の固定指番号の一覧
# ==========================================

st.subheader("現在の固定指番号")

fixed_notes = st.session_state.get("fixed_notes", [])

st.write("固定されている音符数:", len(fixed_notes))

if fixed_notes:

    fixed_table = []

    for i, note in enumerate(fixed_notes):

        fixed_table.append({
            "番号": i + 1,
            "小節": note.get("measureNumber"),
            "声部": note.get("voiceId"),
            "MIDI": note.get("midi"),
            "固定指番号": note.get("fingering"),
        })

    st.dataframe(
        fixed_table,
        use_container_width=True,
        hide_index=True
    )

    # ==========================================
    # 固定指番号の個別解除
    # ==========================================

    st.markdown("**固定指番号の個別解除**")

    selected_fixed = st.selectbox(
        "解除する固定指番号を選択",
        options=list(range(len(fixed_notes))),
        format_func=lambda i: (
            f"小節{fixed_notes[i].get('measureNumber')} / "
            f"声部{fixed_notes[i].get('voiceId')} / "
            f"MIDI{fixed_notes[i].get('midi')} / "
            f"指番号{fixed_notes[i].get('fingering')}"
        ),
        key="selected_fixed_to_remove"
    )

    if st.button(
        "選択した固定条件を解除",
        key="remove_selected_fixed"
    ):
        st.session_state["fixed_notes"].pop(selected_fixed)
        st.rerun()

    # ==========================================
    # 残りの固定条件で運指を再提案
    # ==========================================

    st.markdown("**固定条件を反映した運指の再提案**")

    if st.button(
        "残りの固定条件で再提案",
        key="refingering_after_removal",
        disabled=(uploaded_file is None)
    ):
        try:
            remaining_notes = [
                note.copy()
                for note in st.session_state["fixed_notes"]
            ]

            with st.spinner("残りの固定条件で運指を再計算しています..."):
                updated_musicxml, updated_pdf = run_refingering(
                    uploaded_file=uploaded_file,
                    fixed_notes=remaining_notes,
                    L=L,
                    long_note_threshold=long_note_threshold,
                    selected_positions=selected_positions
                )

            save_updated_score(
                updated_musicxml,
                updated_pdf,
            )

            # 修正履歴は変更しない
            st.rerun()

        except Exception as error:
            st.error("残りの固定条件による再提案に失敗しました。")
            st.exception(error)

else:
    st.info("現在、固定されている指番号はありません。")

# ==========================================
# 固定条件が0件の場合の再提案
# ==========================================

if (
    not st.session_state["fixed_notes"]
    and "result_musicxml" in st.session_state
):
    if st.button(
        "固定条件なしで再提案",
        key="refingering_without_fixed",
        disabled=(uploaded_file is None)
    ):
        try:
            with st.spinner("固定条件なしで運指を再計算しています..."):
                updated_musicxml, updated_pdf = run_refingering(
                    uploaded_file=uploaded_file,
                    fixed_notes=[],
                    L=L,
                    long_note_threshold=long_note_threshold,
                    selected_positions=selected_positions
                )

            save_updated_score(
                updated_musicxml,
                updated_pdf,
            )

            # 修正履歴は保持する
            st.rerun()

        except Exception as error:
            st.error("固定条件なしの再提案に失敗しました。")
            st.exception(error)    

# ==========================================
# 修正履歴の表示
# ==========================================

st.subheader("指番号の修正履歴")

history = st.session_state["edit_history"]

st.write("保存された修正履歴数:", len(history))

if history:

    history_table = []

    for item in history:
        history_table.append({
            "修正日時": item.get("timestamp", ""),
            "小節": item.get("measureNumber", ""),
            "MIDI": item.get("midi", ""),
            "変更前": item.get("before_fingering"),
            "変更後": item.get(
                "after_fingering",
                item.get("fingering")
            ),
        })

    st.dataframe(
        history_table,
        use_container_width=True,
        hide_index=True
    )

    # ==========================================
    # 修正履歴の個別削除
    # ==========================================

    st.markdown("**修正履歴の個別削除**")

    history_options = list(range(len(history)))

    selected_history = st.selectbox(
        "削除する修正履歴を選択",
        options=history_options,
        format_func=lambda i: (
            f"履歴{i + 1}："
            f"小節{history[i].get('measureNumber', '?')} / "
            f"MIDI{history[i].get('midi', '?')} / "
            f"{history[i].get('before_fingering', '?')}"
            f" → "
            f"{history[i].get('after_fingering', '?')}"
        ),
        key="selected_history_to_delete"
    )

    if st.button(
        "選択した履歴を削除",
        key="delete_selected_history"
    ):
        st.session_state["edit_history"].pop(
            selected_history
        )

        st.success("選択した修正履歴を削除しました。")
        st.rerun()

    # ==========================================
    # 修正履歴の一括削除
    # ==========================================

    if "confirm_clear_history" not in st.session_state:
        st.session_state["confirm_clear_history"] = False

    if not st.session_state["confirm_clear_history"]:

        if st.button("修正履歴をすべて削除"):
            st.session_state["confirm_clear_history"] = True
            st.rerun()

    else:

        st.warning(
            "すべての修正履歴を削除します。"
            "この操作は取り消せません。"
        )

        delete_col, cancel_col = st.columns(2)

        with delete_col:
            if st.button("削除する", type="primary"):
                st.session_state["edit_history"] = []
                st.session_state["confirm_clear_history"] = False
                st.rerun()

        with cancel_col:
            if st.button("キャンセル"):
                st.session_state["confirm_clear_history"] = False
                st.rerun()



else:
    st.info("修正履歴はまだありません。")