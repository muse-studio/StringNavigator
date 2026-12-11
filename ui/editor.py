
# 楽譜編集・固定指番号による運指の再提案

import streamlit as st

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
