
# 画面全体のスタイル設定

import streamlit as st


# primaryボタンのスタイル
PRIMARY_BUTTON_CSS = """
<style>

/* 通常ボタン・ダウンロードボタン */
div[data-testid="stButton"] button[kind="primary"],
div[data-testid="stDownloadButton"] button[kind="primary"] {
    background-color: #ff4b4b !important;
    border-color: #ff4b4b !important;
    color: white !important;
}

/* ボタンのホバー時 */
div[data-testid="stButton"] button[kind="primary"]:hover,
div[data-testid="stDownloadButton"] button[kind="primary"]:hover {
    background-color: #e84343 !important;
    border-color: #e84343 !important;
    color: white !important;
}


/* Sidebar toggle buttons */
[data-testid="stSidebarCollapseButton"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"] {
    visibility: visible !important;
    opacity: 1 !important;
    pointer-events: auto !important;
}

[data-testid="stSidebarCollapseButton"] button,
[data-testid="stSidebarCollapsedControl"] button,
[data-testid="collapsedControl"] button {
    visibility: visible !important;
    opacity: 1 !important;
    min-width: 44px;
    min-height: 44px;
    touch-action: manipulation;
}


/* Always show sidebar header */
[data-testid="stSidebarHeader"],
[data-testid="stSidebarHeader"] button,
[data-testid="stSidebarHeader"] button svg {
    visibility: visible !important;
    opacity: 1 !important;
    pointer-events: auto !important;
}

</style>
"""


# 画面全体へのスタイル適用
def apply_styles():

    st.markdown(
        PRIMARY_BUTTON_CSS,
        unsafe_allow_html=True,
    )
