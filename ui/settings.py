
"""楽譜選択と演奏条件の設定画面。"""

from pathlib import Path

import streamlit as st

from io_utils.file_dialog import (
    LocalSelectedFile,
    open_pc_musicxml_dialog,
)
from profiles.skill_profile import get_suzuki_skill_profile
from ui.session import update_input_file


ALLOWED_SUFFIXES = {".musicxml", ".xml", ".mxl"}


def select_pc_file():
    """PCのファイル選択画面から楽譜を取得する。"""
    st.caption(
        "PC内の好きな場所からMusicXMLを選択できます。"
        "前回選択したフォルダを次回も最初に開きます。"
    )

    if st.button(
        "PCからMusicXMLファイルを選択",
        use_container_width=True,
        key="pc_file_select_button",
    ):
        try:
            path = open_pc_musicxml_dialog()

            if path is not None:
                st.session_state["pc_selected_musicxml_path"] = str(path)
                st.session_state.pop("dev_restored_source_path", None)
                st.session_state.pop("active_workspace_id", None)
                st.session_state.pop("workspace_save_name", None)

        except Exception as error:
            st.error("PCのファイル選択画面を開けませんでした。")

            with st.expander("ファイル選択エラーの詳細"):
                st.exception(error)

    saved_path = st.session_state.get("pc_selected_musicxml_path")

    if not saved_path:
        return None

    path = Path(saved_path)

    if not path.exists():
        st.warning(
            "前回選択したファイルが見つかりません。"
            "もう一度選択してください。"
        )

        st.session_state.pop("pc_selected_musicxml_path", None)
        return None

    if path.suffix.lower() not in ALLOWED_SUFFIXES:
        show_file_error()
        return None

    return LocalSelectedFile(path)


def show_file_error():
    """対応していないファイル形式のエラーを表示する。"""
    st.error("MusicXML形式のファイルを選択してください。")
    st.caption("対応形式：.musicxml、.xml、.mxl")


def select_score():
    """利用端末と楽譜を選択する。"""
    st.subheader("1. 楽譜を選択")

    st.caption(
        "単音・重音・複数声部を含む"
        "ヴァイオリン譜に対応しています。"
    )

    device = st.radio(
        "利用する端末",
        options=["PC", "タブレット（iPad）"],
        horizontal=True,
        key="device_mode",
        help=(
            "PCではWindowsのファイル選択画面を使い、"
            "タブレットではブラウザからアップロードします。"
        ),
    )

    if device == "PC":
        uploaded_file = select_pc_file()

    else:
        st.caption(
            "iPadの「ファイル」アプリ内にある"
            "MusicXMLを選択してください。"
        )

        uploaded_file = st.file_uploader(
            "MusicXMLファイルを選択してください",
            type=None,
            key=(
                "ipad_musicxml_uploader_"
                + str(st.session_state.get("uploader_revision", 0))
            ),
        )

        # 保存した楽譜の復元
        if uploaded_file is not None:
            st.session_state.pop(
                "dev_restored_source_path", None
            )
        else:
            restored_path = st.session_state.get(
                "dev_restored_source_path"
            )

            if restored_path and Path(restored_path).exists():
                uploaded_file = LocalSelectedFile(restored_path)

    if uploaded_file is None:
        return device, None

    suffix = Path(uploaded_file.name).suffix.lower()

    if suffix not in ALLOWED_SUFFIXES:
        show_file_error()
        return device, None

    st.success(f"「{uploaded_file.name}」を選択しました。")

    update_input_file(uploaded_file)

    return device, uploaded_file


def set_output_name(uploaded_file):
    """出力ファイル名を設定する。"""
    st.subheader("2. 出力ファイル名")

    with st.container(border=True):

        if uploaded_file is None:
            st.text_input(
                "出力ファイル名",
                value="",
                placeholder="楽譜を選択すると、元のファイル名が表示されます",
                disabled=True,
            )

            return ""

        st.markdown(
            "**ダウンロードするときのファイル名を設定してください。**"
        )

        name = st.text_input(
            "出力ファイル名",
            value=Path(uploaded_file.name).stem,
            help="拡張子を付けずに入力してください。",
            key=f"output_name_{uploaded_file.name}",
        )

        if name.strip():
            st.caption(f"保存時の名前：{name.strip()}.musicxml")
        else:
            st.warning("出力ファイル名を入力してください。")

    return name


def get_recommended_positions(volume):
    """教本の巻数に応じた推奨ポジションを取得する。"""
    if volume <= 3:
        return [1]

    if volume == 4:
        return [1, 3]

    return [1, 3, 5]


def select_positions(volume):
    """使用するポジションを設定する。"""
    recommended = get_recommended_positions(volume)

    # 教本の巻数が変更された場合は初期設定を更新
    if st.session_state.get("previous_textbook_volume") != volume:
        for pos in range(1, 8):
            st.session_state[f"position_{pos}"] = pos in recommended

        st.session_state["position_8_plus"] = False
        st.session_state["previous_textbook_volume"] = volume

    st.markdown("**使用できるポジション（複数選択可）**")

    st.caption(
        "教本の巻数に応じて初期設定されます。"
        "必要に応じて手動で変更できます。"
    )

    positions = []
    col1, col2 = st.columns(2)

    for pos in range(1, 8):
        key = f"position_{pos}"

        st.session_state.setdefault(key, pos in recommended)

        column = col1 if pos % 2 == 1 else col2

        with column:
            if st.checkbox(
                f"第{pos}ポジション",
                key=key,
            ):
                positions.append(pos)

    st.session_state.setdefault("position_8_plus", False)

    if st.checkbox(
        "第8ポジション以上",
        key="position_8_plus",
    ):
        positions.append(8)

    return positions


def set_player():
    """教本と演奏技術を設定する。"""
    with st.expander("3. 演奏者の設定", expanded=False):

        st.markdown("**練習している教本**")

        textbook = st.selectbox(
            "教本を選択してください",
            options=["鈴木鎮一ヴァイオリン指導曲集"],
            key="textbook",
        )

        volume = st.selectbox(
            "現在練習している巻数",
            options=list(range(1, 9)),
            format_func=lambda x: f"第{x}巻",
            key="textbook_volume",
        )

        st.caption(f"選択した教本：{textbook} 第{volume}巻")

        st.divider()

        profile = get_suzuki_skill_profile(volume)

        st.markdown("**推定された演奏技術**")
        st.caption(f"技術レベル：{profile['skill_level']}")
        st.caption(f"評価パラメータ L：{profile['L']}")

        positions = select_positions(volume)

    return profile, positions


def set_advanced():
    """運指推定に関する詳細条件を設定する。"""
    with st.expander("4. 詳細設定"):

        split = st.checkbox(
            "長い音符で処理を区切る",
            value=True,
            key="advanced_split",
            help=(
                "長い音符の後で運指計算を区切ることで、"
                "前後のフレーズを分けて処理します。"
            ),
        )

        if not split:
            return None

        return st.number_input(
            "区切りとして扱う音符の長さ（秒）",
            min_value=0.1,
            max_value=10.0,
            value=1.0,
            step=0.1,
            key="advanced_threshold",
        )


def show_settings():
    """運指提案に必要な設定画面を表示する。"""
    device, uploaded_file = select_score()
    output_name = set_output_name(uploaded_file)
    profile, positions = set_player()
    threshold = set_advanced()

    return {
        "device": device,
        "uploaded_file": uploaded_file,
        "output_name": output_name,
        "profile": profile,
        "positions": positions,
        "threshold": threshold,
    }
