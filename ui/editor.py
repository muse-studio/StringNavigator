
# 楽譜編集・固定指番号による運指の再提案

import streamlit as st

from components.editor import score_editor
from services.edit_service import (
    merge_edits,
    build_edit_history,
)
from services.fingering_service import run_refingering
from ui.session import save_updated_score


# 固定指番号・修正履歴・再提案結果の保存
def save_edits(merged_notes, edited_notes, xml_data, pdf_data):

    # 今回の修正履歴の生成
    history = build_edit_history(edited_notes)

    # 再提案に使用した固定指番号の保存
    st.session_state["fixed_notes"] = merged_notes

    # 今回の修正履歴の追加
    st.session_state["edit_history"].extend(history)

    # 再提案後のMusicXML・PDFの保存
    save_updated_score(xml_data, pdf_data)


# 修正情報を反映した運指の再提案
def apply_edits(settings, edited_notes, keep_previous):

    # 楽譜ファイルの取得
    uploaded_file = settings["uploaded_file"]

    # 演奏技術プロフィールの取得
    profile = settings["profile"]

    try:

        # 過去の修正情報と今回の修正情報の統合
        merged_notes = merge_edits(
            st.session_state["fixed_notes"],
            edited_notes,
            keep_previous,
        )

        # 運指再計算中のメッセージ表示
        with st.spinner("運指を再計算しています..."):

            # 固定指番号と演奏条件に基づく運指の再提案
            xml_data, pdf_data = run_refingering(
                uploaded_file=uploaded_file,
                fixed_notes=merged_notes,
                L=profile["L"],
                long_note_threshold=settings["threshold"],
                selected_positions=settings["positions"],
            )

        # 再提案成功時のみ修正情報と推定結果を保存
        save_edits(
            merged_notes,
            edited_notes,
            xml_data,
            pdf_data,
        )

        # 画面の再実行
        st.rerun()

    # 再提案失敗時のエラー表示
    except Exception as error:
        st.error(
            "固定指番号による再提案に失敗しました。"
        )
        st.exception(error)


# 修正条件・再提案ボタンの表示
def show_edit_controls(settings, edited_notes):

    # 元の楽譜が存在しない場合は処理を終了
    if settings["uploaded_file"] is None:
        return

    # 過去の修正を維持するか選択
    keep_previous = st.checkbox(
        "過去の修正を維持する",
        value=True,
        key="keep_previous_fingering",
        help=(
            "ON：過去と今回の修正を固定します。"
            "OFF：今回の修正だけを固定します。"
        ),
    )

    # 固定指番号による再提案ボタンの表示
    execute = st.button(
        "固定指番号で再提案",
        key="main_refingering_button",
    )

    # ボタン押下時の運指再提案
    if execute:
        apply_edits(
            settings,
            edited_notes,
            keep_previous,
        )


# 運指付き楽譜の編集画面の表示
def show_editor(settings):

    # 推定結果が存在しない場合は処理を終了
    if "result_musicxml" not in st.session_state:
        return

    # 編集画面の見出し
    st.divider()
    st.subheader("運指付き楽譜の編集")

    st.caption(
        "運指推定後の楽譜を表示します。"
    )

    # 推定後のMusicXMLデータの取得
    musicxml_data = st.session_state["result_musicxml"]

    # バイトデータから文字列への変換
    if isinstance(musicxml_data, bytes):
        musicxml_text = musicxml_data.decode("utf-8")
    else:
        musicxml_text = musicxml_data

    # OSMDによる楽譜編集コンポーネントの表示
    editor_result = score_editor(
        data={"musicxml": musicxml_text},
        key="main_score_editor",
    )

    # コンポーネントの結果が存在しない場合
    if editor_result is None:
        return

    # JavaScriptから指番号の修正情報を取得
    edited_notes = getattr(
        editor_result,
        "edited_notes",
        None,
    )

    # 修正情報が取得されていない場合
    if edited_notes is None:
        return

    # 修正条件・再提案ボタンの表示
    show_edit_controls(settings, edited_notes)
