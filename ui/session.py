
"""推定結果とセッション状態の管理。"""

import hashlib

import streamlit as st


RESULT_KEYS = (
    "musicxml",
    "pdf",
    "event_count",
    "path_count",
    "load_seconds",
    "estimate_seconds",
    "output_seconds",
    "total_seconds",
)


def init_session():
    """固定条件と修正履歴を初期化する。"""
    st.session_state.setdefault("fixed_notes", [])
    st.session_state.setdefault("edit_history", [])
    st.session_state.setdefault("pending_edits", [])
    st.session_state.setdefault("edit_revision", 0)


# 未確定の修正情報を初期化
def reset_pending_edits():
    st.session_state["pending_edits"] = []
    st.session_state["edit_revision"] = (
        st.session_state.get("edit_revision", 0) + 1
    )


def reset_preview():
    """推定前の楽譜表示に戻す。"""
    st.session_state["preview_mode"] = "推定前"
    st.session_state["preview_page"] = 0
    st.session_state.pop("preview_file_id", None)


def clear_results(clear_history=False):
    """推定結果と固定条件を初期化する。"""
    for key in RESULT_KEYS:
        st.session_state.pop(f"result_{key}", None)

    for key in (
        "result_download_name",
        "result_pdf_download_name",
        "result_level",
    ):
        st.session_state.pop(key, None)

    st.session_state["fixed_notes"] = []
    reset_pending_edits()

    if clear_history:
        st.session_state["edit_history"] = []

    reset_preview()


def update_input_file(uploaded_file):
    """別の楽譜が選択された場合に状態を初期化する。"""
    file_id = hashlib.sha256(
        uploaded_file.getvalue()
    ).hexdigest()

    if st.session_state.get("input_file_id") != file_id:
        st.session_state["input_file_id"] = file_id

        # 以前の作業データとの関連付けを解除
        st.session_state.pop("active_workspace_id", None)
        st.session_state.pop("workspace_save_name", None)

        clear_results(clear_history=True)


def save_results(result, output_name, level):
    """初回の運指推定結果を保存する。"""
    for key in RESULT_KEYS:
        st.session_state[f"result_{key}"] = result[key]

    name = output_name.strip()

    st.session_state["result_download_name"] = (
        f"{name}.musicxml"
    )

    st.session_state["result_pdf_download_name"] = (
        f"{name}.pdf"
    )

    reset_pending_edits()

    st.session_state["result_level"] = level
    st.session_state["preview_mode"] = "推定後"
    st.session_state["preview_page"] = 0


def save_updated_score(xml_data, pdf_data):
    """再提案後の楽譜を保存する。"""
    st.session_state["result_musicxml"] = xml_data
    st.session_state["result_pdf"] = pdf_data
    st.session_state["preview_page"] = 0
    reset_pending_edits()
