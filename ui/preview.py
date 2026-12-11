# OSMDによる楽譜プレビュー

import hashlib

import streamlit as st

from components.editor import score_editor
from io_utils.musicxml_display import load_musicxml_text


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


# OSMDによる楽譜表示
def show_score(file_data, file_name):

    # MusicXML文字列への変換
    musicxml = load_musicxml_text(
        file_data,
        file_name,
    )

    # 楽譜データの識別
    file_id = hashlib.sha256(file_data).hexdigest()

    # 閲覧専用の楽譜表示
    score_editor(
        data={
            "musicxml": musicxml,
            "readOnly": True,
        },
        key=f"score_preview_{file_id}",
    )


# 楽譜プレビュー画面
def show_preview(uploaded_file):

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

            # 楽譜の表示
            show_score(file_data, file_name)

        # 楽譜表示失敗時の処理
        except Exception as error:

            st.warning(
                "楽譜のプレビューを表示できませんでした。"
            )

            with st.expander("プレビューエラーの詳細"):
                st.exception(error)