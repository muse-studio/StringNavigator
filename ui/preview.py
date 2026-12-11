# OSMDによる楽譜プレビュー

import hashlib

import streamlit as st

from components.editor import score_editor
from io_utils.musicxml_display import load_musicxml_text
from services.edit_service import merge_edits
from ui.editor import apply_edits


# プレビュー対象の楽譜データの取得
def select_preview(uploaded_file):

    # 表示可能な楽譜
    options = ["推定前"]

    if "result_musicxml" in st.session_state:
        options.append("推定後")

    # 表示する楽譜の選択
    mode = st.radio(
        "表示する楽譜",
        options=options,
        horizontal=True,
        key="preview_mode",
    )

    # 推定前の楽譜
    if mode == "推定前":
        return (
            uploaded_file.getvalue(),
            uploaded_file.name,
        )

    # 推定後の楽譜
    return (
        st.session_state["result_musicxml"],
        "result.musicxml",
    )


# 未確定の修正情報の保存
def save_pending_edits(component_key):

    # 最新の修正情報の取得
    component_state = st.session_state.get(component_key)

    if component_state is None:
        return

    if isinstance(component_state, dict):
        edited_notes = component_state.get("edited_notes")
    else:
        edited_notes = getattr(
            component_state,
            "edited_notes",
            None,
        )

    if edited_notes is None:
        return

    # 再描画前に修正情報を保存
    st.session_state["pending_edits"] = merge_edits(
        st.session_state["pending_edits"],
        edited_notes,
        keep_previous=True,
    )



# OSMDによる楽譜表示
def show_score(file_data, file_name, read_only=True):

    # MusicXML文字列への変換
    musicxml = load_musicxml_text(
        file_data,
        file_name,
    )

    # 楽譜データの識別
    file_id = hashlib.sha256(file_data).hexdigest()

    # 操作モードに応じた楽譜表示
    mode_id = "view" if read_only else "edit"

    revision = st.session_state["edit_revision"]


    component_key = f"score_preview_{file_id}_{mode_id}_{revision}"

    callbacks = {}

    if not read_only:
        callbacks["on_edited_notes_change"] = (
            lambda: save_pending_edits(component_key)
        )

    score_editor(
        data={
            "musicxml": musicxml,
            "readOnly": read_only,
            "fitToWidth": True,
            "pendingEdits": (
                st.session_state["pending_edits"]
                if st.session_state["preview_mode"] == "推定後"
                else []
            ),
        },
        key=component_key,
        **callbacks,
    )


# 楽譜プレビュー画面
def show_preview(settings):

    uploaded_file = settings["uploaded_file"]

    st.subheader("楽譜プレビュー")

    with st.container(border=True):

        # 楽譜未選択時の案内
        if uploaded_file is None:
            st.info(
                "MusicXMLファイルを選択すると、"
                "ここに楽譜を表示します。"
            )
            return

        try:

            # 表示対象の楽譜データの取得
            file_data, file_name = select_preview(
                uploaded_file
            )

            # 操作モードの選択
            read_only = True

            if st.session_state["preview_mode"] == "推定後":
                operation_mode = st.radio(
                    "操作モード",
                    options=["閲覧", "編集"],
                    horizontal=True,
                    key="score_operation_mode",
                )

                read_only = operation_mode == "閲覧"

            # 楽譜の表示
            show_score(
                file_data,
                file_name,
                read_only=read_only,
            )

            # 編集モードで再提案操作を表示
            if not read_only:
                show_refingering_controls(settings)

        # 楽譜表示失敗時の処理
        except Exception as error:

            st.warning(
                "楽譜のプレビューを表示できませんでした。"
            )

            with st.expander("プレビューエラーの詳細"):
                st.exception(error)


# 運指の再提案操作
def show_refingering_controls(settings):

    st.divider()

    st.markdown("**運指の再提案**")

    # 未確定の修正情報
    pending_edits = st.session_state["pending_edits"]

    st.caption(
        f"未確定の修正：{len(pending_edits)}件"
    )

    # 過去の修正を維持するか選択
    keep_previous = st.checkbox(
        "過去の修正を維持する",
        value=True,
        key="preview_keep_previous_fingering",
        help=(
            "ON：過去と今回の修正を固定します。"
            "OFF：今回の修正だけを固定します。"
        ),
    )

    # 再提案ボタン
    execute = st.button(
        "固定指番号で再提案",
        key="preview_refingering_button",
        type="primary",
        use_container_width=True,
        disabled=not pending_edits,
    )

    # 修正内容を反映した再提案
    if execute:
        apply_edits(
            settings,
            pending_edits,
            keep_previous,
        )
