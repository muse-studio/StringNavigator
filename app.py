
# StringNavigatorのメイン画面

import streamlit as st

from ui.session import init_session
from ui.settings import show_settings
from ui.results import show_proposal
from ui.preview import show_preview
from ui.editor import show_editor
from ui.fixed_notes import show_fixed_notes
from ui.history import show_history


# ページの基本設定
st.set_page_config(
    page_title="StringNavigator",
    page_icon="🎻",
    layout="wide",
)

# セッション状態の初期化
init_session()


# primaryボタンの配色設定
st.markdown(
    """
    <style>
    /* 通常のprimaryボタン */
    div[data-testid="stButton"] button[kind="primary"] {
        background-color: #ff4b4b !important;
        border-color: #ff4b4b !important;
        color: white !important;
    }

    /* 通常のprimaryボタンのホバー時 */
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

    /* ダウンロードボタンのホバー時 */
    div[data-testid="stDownloadButton"] button[kind="primary"]:hover {
        background-color: #e84343 !important;
        border-color: #e84343 !important;
        color: white !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# タイトルの表示
st.title("🎻 StringNavigator")

# システムの説明
st.write(
    "MusicXML形式の楽譜から、"
    "ヴァイオリンの運指を提案します。"
)

st.divider()


# 左右の表示領域の作成
left_column, right_column = st.columns(
    [1, 1.5],
    gap="large",
)


# 左側：操作画面
with left_column:

    # 楽譜選択・演奏条件の設定
    settings = show_settings()

    # 運指提案・推定結果の表示
    show_proposal(settings)


# 右側：楽譜プレビュー
with right_column:

    # 楽譜プレビューの表示
    show_preview(settings["uploaded_file"])


# 運指付き楽譜の編集・再提案
show_editor(settings)

# 固定指番号管理画面の表示
show_fixed_notes(settings)

# 修正履歴管理画面の表示
show_history()
