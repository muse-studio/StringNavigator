
# 楽譜プレビュー・ページ送りの画面表示

import base64
import hashlib
import time
from pathlib import Path

import streamlit as st

from io_utils.score_preview import create_score_preview


# プレビュー対象の楽譜データの取得
def select_preview(uploaded_file):

    # 表示可能な楽譜の一覧
    options = ["推定前"]

    # 推定結果が存在する場合は選択肢を追加
    if "result_musicxml" in st.session_state:
        options.append("推定後")

    # 表示する楽譜の選択
    mode = st.radio(
        "表示する楽譜",
        options=options,
        horizontal=True,
        key="preview_mode",
    )

    # 推定前の楽譜データの取得
    if mode == "推定前":
        return (
            uploaded_file.getvalue(),
            Path(uploaded_file.name).suffix,
        )

    # 推定後の楽譜データの取得
    return (
        st.session_state["result_musicxml"],
        ".musicxml",
    )


# プレビュー画像の生成
def load_preview(file_data, file_suffix):

    # 処理開始時刻の取得
    start = time.perf_counter()

    # 楽譜データのハッシュ値による識別
    file_id = hashlib.sha256(file_data).hexdigest()

    # MusicXMLからプレビュー画像への変換
    with st.spinner("楽譜を表示しています..."):
        images = create_score_preview(
            file_data,
            file_suffix,
        )

    # プレビュー生成時間の計算
    seconds = time.perf_counter() - start

    return images, file_id, seconds


# 表示ページの取得・範囲調整
def get_current_page(file_id, page_count):

    # セッション状態の取得
    state = st.session_state

    # 表示対象の楽譜が変更された場合
    if state.get("preview_file_id") != file_id:

        # 楽譜の識別情報の更新
        state["preview_file_id"] = file_id

        # 最初のページに戻す
        state["preview_page"] = 0

    # 現在の表示ページの取得
    page = state.get("preview_page", 0)

    # ページ番号が有効範囲内になるように調整
    page = max(0, min(page, page_count - 1))

    # 調整後のページ番号の保存
    state["preview_page"] = page

    return page


# ページ送りボタンとページ番号の表示
def show_navigation(page, page_count):

    # 前ページ・ページ番号・次ページの配置
    prev_col, page_col, next_col = st.columns([1, 2, 1])

    # 前ページボタンの表示
    with prev_col:
        previous = st.button(
            "← 前へ",
            disabled=(page == 0),
            use_container_width=True,
            key="preview_previous",
        )

    # 現在のページ番号の中央表示
    with page_col:
        st.markdown(
            f"""
            <div style="text-align: center;">
                {page + 1} / {page_count}
            </div>
            """,
            unsafe_allow_html=True,
        )

    # 次ページボタンの表示
    with next_col:
        following = st.button(
            "次へ →",
            disabled=(page >= page_count - 1),
            use_container_width=True,
            key="preview_next",
        )

    # 前ページへの移動
    if previous:
        st.session_state["preview_page"] = page - 1
        st.rerun()

    # 次ページへの移動
    elif following:
        st.session_state["preview_page"] = page + 1
        st.rerun()


# 楽譜画像の表示
def show_score_image(image):

    # JPEG画像のBase64形式への変換
    encoded = base64.b64encode(image).decode("utf-8")

    # 表示領域の幅に合わせた楽譜画像の表示
    st.markdown(
        f"""
        <img
            src="data:image/jpeg;base64,{encoded}"
            style="width: 100%;"
        >
        """,
        unsafe_allow_html=True,
    )


# 楽譜プレビュー画面全体の表示
def show_preview(uploaded_file):

    st.subheader("楽譜プレビュー")

    # プレビュー表示領域
    with st.container(border=True):

        # 楽譜が選択されていない場合
        if uploaded_file is None:
            st.info(
                "MusicXMLファイルを選択すると、"
                "ここに楽譜を表示します。"
            )
            return

        try:

            # プレビュー対象の楽譜データの取得
            file_data, file_suffix = select_preview(uploaded_file)

            # プレビュー画像・識別情報・処理時間の取得
            images, file_id, seconds = load_preview(
                file_data,
                file_suffix,
            )

            # 楽譜の総ページ数の取得
            page_count = len(images)

            # プレビュー画像が存在しない場合
            if page_count == 0:
                raise ValueError("楽譜画像が存在しません。")

            # 現在の表示ページの取得
            page = get_current_page(file_id, page_count)

            # ページ送りボタンの表示
            show_navigation(page, page_count)

            # 現在のページの楽譜画像の表示
            show_score_image(images[page])

            # プレビュー生成時間の表示
            st.caption(f"プレビュー表示：{seconds:.2f}秒")

        # プレビュー生成・表示失敗時の処理
        except Exception as error:

            st.warning(
                "楽譜のプレビューを表示できませんでした。"
            )

            # エラー詳細の折りたたみ表示
            with st.expander("プレビューエラーの詳細"):
                st.exception(error)
