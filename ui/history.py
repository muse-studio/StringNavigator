
# 指番号の修正履歴の表示・削除

import streamlit as st


# 修正履歴の一覧データの生成
def build_history_table(history):

    return [
        {
            "修正日時": item.get("timestamp", ""),
            "小節": item.get("measureNumber", ""),
            "MIDI": item.get("midi", ""),
            "変更前": item.get("before_fingering"),
            "変更後": item.get(
                "after_fingering",
                item.get("fingering"),
            ),
        }
        for item in history
    ]


# 修正履歴の選択肢の生成
def format_history_item(index, item):

    return (
        f"履歴{index + 1}："
        f"小節{item.get('measureNumber', '?')} / "
        f"MIDI{item.get('midi', '?')} / "
        f"{item.get('before_fingering', '?')}"
        f" → "
        f"{item.get('after_fingering', '?')}"
    )


# 修正履歴の個別削除
def show_delete_control(history):

    st.markdown("**修正履歴の個別削除**")

    # 削除する修正履歴の選択
    selected = st.selectbox(
        "削除する修正履歴を選択",
        options=list(range(len(history))),
        format_func=lambda i: format_history_item(
            i,
            history[i],
        ),
        key="selected_history_to_delete",
    )

    # 修正履歴の個別削除ボタン
    if st.button(
        "選択した履歴を削除",
        key="delete_selected_history",
    ):

        # 選択された修正履歴の削除
        st.session_state["edit_history"].pop(selected)

        # 削除完了メッセージ
        st.success("選択した修正履歴を削除しました。")

        # 画面の再実行
        st.rerun()


# 修正履歴の一括削除
def show_clear_control():

    # セッション状態の取得
    state = st.session_state

    # 一括削除の確認状態の初期化
    state.setdefault("confirm_clear_history", False)

    # 一括削除の確認前
    if not state["confirm_clear_history"]:

        # 一括削除ボタンの表示
        if st.button("修正履歴をすべて削除"):

            # 一括削除の確認状態への変更
            state["confirm_clear_history"] = True

            # 画面の再実行
            st.rerun()

        return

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
            state["edit_history"] = []

            # 一括削除の確認状態の解除
            state["confirm_clear_history"] = False

            # 画面の再実行
            st.rerun()

    # キャンセルボタンの表示
    with cancel_col:

        if st.button("キャンセル"):

            # 一括削除の確認状態の解除
            state["confirm_clear_history"] = False

            # 画面の再実行
            st.rerun()


# 修正履歴管理画面の表示
def show_history():

    st.subheader("指番号の修正履歴")

    # 保存済み修正履歴の取得
    history = st.session_state["edit_history"]

    # 保存された修正履歴数の表示
    st.write("保存された修正履歴数:", len(history))

    # 修正履歴が存在しない場合
    if not history:
        st.info("修正履歴はまだありません。")
        return

    # 修正履歴の一覧表示
    st.dataframe(
        build_history_table(history),
        use_container_width=True,
        hide_index=True,
    )

    # 修正履歴の個別削除
    show_delete_control(history)

    # 修正履歴の一括削除
    show_clear_control()
