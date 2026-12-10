
# StringNavigatorのメイン画面

import streamlit as st

from services.fingering_service import run_refingering
from ui.settings import show_settings
from ui.results import show_proposal
from ui.preview import show_preview
from ui.editor import show_editor
from ui.session import (
    init_session,
    save_updated_score,
)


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

    # 楽譜ファイルの取得
    uploaded_file = settings["uploaded_file"]

    # 演奏技術プロフィールの取得
    skill_profile = settings["profile"]

    # 使用可能なポジションの取得
    selected_positions = settings["positions"]

    # 長音符による区間分割の閾値の取得
    long_note_threshold = settings["threshold"]

    # 表現度の計算に使用するパラメータの取得
    L = skill_profile["L"]

    # 運指提案・推定結果の表示
    show_proposal(settings)


# 右側：楽譜プレビュー
with right_column:

    # 楽譜プレビューの表示
    show_preview(uploaded_file)


# 運指付き楽譜の編集・再提案
show_editor(settings)


# 現在の固定指番号の表示
st.subheader("現在の固定指番号")

# 保存済み固定指番号の取得
fixed_notes = st.session_state.get("fixed_notes", [])

# 固定されている音符数の表示
st.write("固定されている音符数:", len(fixed_notes))


# 固定指番号が存在する場合
if fixed_notes:

    # 固定指番号の表示用リスト
    fixed_table = []

    # 各固定指番号の表示情報の生成
    for i, note in enumerate(fixed_notes):

        fixed_table.append({
            "番号": i + 1,
            "小節": note.get("measureNumber"),
            "声部": note.get("voiceId"),
            "MIDI": note.get("midi"),
            "固定指番号": note.get("fingering"),
        })

    # 固定指番号の一覧表示
    st.dataframe(
        fixed_table,
        use_container_width=True,
        hide_index=True,
    )

    # 固定指番号の個別解除
    st.markdown("**固定指番号の個別解除**")

    # 解除する固定指番号の選択
    selected_fixed = st.selectbox(
        "解除する固定指番号を選択",
        options=list(range(len(fixed_notes))),
        format_func=lambda i: (
            f"小節{fixed_notes[i].get('measureNumber')} / "
            f"声部{fixed_notes[i].get('voiceId')} / "
            f"MIDI{fixed_notes[i].get('midi')} / "
            f"指番号{fixed_notes[i].get('fingering')}"
        ),
        key="selected_fixed_to_remove",
    )

    # 固定条件の解除ボタン
    if st.button(
        "選択した固定条件を解除",
        key="remove_selected_fixed",
    ):

        # 選択された固定指番号の削除
        st.session_state["fixed_notes"].pop(selected_fixed)

        # 画面の再実行
        st.rerun()

    # 残りの固定条件による再提案
    st.markdown("**固定条件を反映した運指の再提案**")

    # 再提案ボタンの表示
    if st.button(
        "残りの固定条件で再提案",
        key="refingering_after_removal",
        disabled=(uploaded_file is None),
    ):

        try:

            # 残りの固定指番号のコピー
            remaining_notes = [
                note.copy()
                for note in st.session_state["fixed_notes"]
            ]

            # 運指再計算中のメッセージ表示
            with st.spinner(
                "残りの固定条件で運指を再計算しています..."
            ):

                # 残りの固定条件に基づく運指の再提案
                updated_musicxml, updated_pdf = run_refingering(
                    uploaded_file=uploaded_file,
                    fixed_notes=remaining_notes,
                    L=L,
                    long_note_threshold=long_note_threshold,
                    selected_positions=selected_positions,
                )

            # 再提案結果の保存
            save_updated_score(
                updated_musicxml,
                updated_pdf,
            )

            # 修正履歴を保持したまま画面を再実行
            st.rerun()

        # 再提案失敗時のエラー表示
        except Exception as error:
            st.error(
                "残りの固定条件による再提案に失敗しました。"
            )
            st.exception(error)

# 固定指番号が存在しない場合
else:
    st.info("現在、固定されている指番号はありません。")


# 固定条件が存在せず推定結果が存在する場合
if (
    not st.session_state["fixed_notes"]
    and "result_musicxml" in st.session_state
):

    # 固定条件なしの再提案ボタン
    if st.button(
        "固定条件なしで再提案",
        key="refingering_without_fixed",
        disabled=(uploaded_file is None),
    ):

        try:

            # 運指再計算中のメッセージ表示
            with st.spinner(
                "固定条件なしで運指を再計算しています..."
            ):

                # 固定条件を使用しない運指の再提案
                updated_musicxml, updated_pdf = run_refingering(
                    uploaded_file=uploaded_file,
                    fixed_notes=[],
                    L=L,
                    long_note_threshold=long_note_threshold,
                    selected_positions=selected_positions,
                )

            # 再提案結果の保存
            save_updated_score(
                updated_musicxml,
                updated_pdf,
            )

            # 修正履歴を保持したまま画面を再実行
            st.rerun()

        # 再提案失敗時のエラー表示
        except Exception as error:
            st.error(
                "固定条件なしの再提案に失敗しました。"
            )
            st.exception(error)


# 指番号の修正履歴の表示
st.subheader("指番号の修正履歴")

# 保存済み修正履歴の取得
history = st.session_state["edit_history"]

# 修正履歴数の表示
st.write("保存された修正履歴数:", len(history))


# 修正履歴が存在する場合
if history:

    # 修正履歴の表示用リスト
    history_table = []

    # 各修正履歴の表示情報の生成
    for item in history:

        history_table.append({
            "修正日時": item.get("timestamp", ""),
            "小節": item.get("measureNumber", ""),
            "MIDI": item.get("midi", ""),
            "変更前": item.get("before_fingering"),
            "変更後": item.get(
                "after_fingering",
                item.get("fingering"),
            ),
        })

    # 修正履歴の一覧表示
    st.dataframe(
        history_table,
        use_container_width=True,
        hide_index=True,
    )

    # 修正履歴の個別削除
    st.markdown("**修正履歴の個別削除**")

    # 選択可能な修正履歴の番号
    history_options = list(range(len(history)))

    # 削除する修正履歴の選択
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
        key="selected_history_to_delete",
    )

    # 修正履歴の個別削除ボタン
    if st.button(
        "選択した履歴を削除",
        key="delete_selected_history",
    ):

        # 選択された修正履歴の削除
        st.session_state["edit_history"].pop(
            selected_history
        )

        # 削除完了メッセージ
        st.success("選択した修正履歴を削除しました。")

        # 画面の再実行
        st.rerun()

    # 一括削除の確認状態の初期化
    if "confirm_clear_history" not in st.session_state:
        st.session_state["confirm_clear_history"] = False

    # 一括削除の確認前
    if not st.session_state["confirm_clear_history"]:

        # 修正履歴の一括削除ボタン
        if st.button("修正履歴をすべて削除"):

            # 一括削除の確認状態への変更
            st.session_state["confirm_clear_history"] = True

            # 画面の再実行
            st.rerun()

    # 一括削除の確認中
    else:

        # 一括削除の警告表示
        st.warning(
            "すべての修正履歴を削除します。"
            "この操作は取り消せません。"
        )

        # 削除・キャンセルボタンの配置
        delete_col, cancel_col = st.columns(2)

        # 削除ボタンの表示
        with delete_col:

            if st.button("削除する", type="primary"):

                # 修正履歴の全件削除
                st.session_state["edit_history"] = []

                # 一括削除の確認状態の解除
                st.session_state["confirm_clear_history"] = False

                # 画面の再実行
                st.rerun()

        # キャンセルボタンの表示
        with cancel_col:

            if st.button("キャンセル"):

                # 一括削除の確認状態の解除
                st.session_state["confirm_clear_history"] = False

                # 画面の再実行
                st.rerun()

# 修正履歴が存在しない場合
else:
    st.info("修正履歴はまだありません。")
