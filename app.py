
# StringNavigatorのメイン画面

import streamlit as st

from ui.session import init_session
from ui.styles import apply_styles
from ui.settings import show_settings
from ui.results import show_proposal
from ui.preview import show_preview
from ui.editor import show_editor
from ui.fixed_notes import show_fixed_notes
from ui.history import show_history
from ui.workspace import (
    auto_restore_workspace,
    show_workspace,
)


# ページの基本設定
st.set_page_config(
    page_title="StringNavigator",
    page_icon="🎻",
    layout="wide",
)

# セッション状態の初期化
init_session()

# 作業状態を自動復元
auto_restore_workspace()

# 画面全体へのスタイル適用
apply_styles()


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
    show_preview(settings)


# 運指付き楽譜の編集・再提案
show_editor(settings)

# 固定指番号管理画面の表示
show_fixed_notes(settings)

# 修正履歴管理画面の表示
show_history()


# 楽譜ライブラリ
show_workspace(settings)
