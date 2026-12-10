
# 運指提案・推定結果の表示・ダウンロード処理

import streamlit as st

from services.fingering_service import run_fingering
from ui.session import clear_results, save_results


# 運指提案の実行
def propose_fingering(settings):

    st.subheader("5. 運指を提案")

    # 楽譜ファイルの取得
    uploaded_file = settings["uploaded_file"]

    # 出力ファイル名の取得
    output_name = settings["output_name"]

    # 演奏技術プロフィールの取得
    profile = settings["profile"]

    # 運指提案ボタンの表示
    # 楽譜未選択・出力ファイル名未入力の場合は無効化
    execute = st.button(
        "運指を提案する",
        type="primary",
        use_container_width=True,
        disabled=(
            uploaded_file is None
            or not output_name.strip()
        ),
    )

    # ボタンが押されていない場合は処理を終了
    if not execute:
        return

    try:

        # 運指計算中のメッセージ表示
        with st.spinner(
            "運指を計算し、結果の楽譜を作成しています..."
        ):

            # 設定された演奏条件に基づく運指推定
            result = run_fingering(
                uploaded_file=uploaded_file,
                L=profile["L"],
                long_note_threshold=settings["threshold"],
                selected_positions=settings["positions"],
            )

            # 推定結果・出力ファイル名・演奏レベルの保存
            save_results(
                result,
                output_name,
                profile["skill_level"],
            )

    # 運指推定失敗時のエラー表示
    except Exception as error:

        st.error("運指を推定できませんでした。")

        # エラー詳細の折りたたみ表示
        with st.expander("エラーの詳細"):
            st.exception(error)


# 運指推定の処理時間の表示
def show_processing_time():

    # セッション状態の取得
    state = st.session_state

    # 表示項目名とセッション状態のキー
    items = (
        ("楽譜の読み込み", "result_load_seconds"),
        ("運指の推定", "result_estimate_seconds"),
        ("結果ファイルの作成", "result_output_seconds"),
        ("合計", "result_total_seconds"),
    )

    # 処理時間の折りたたみ表示
    with st.expander("処理時間"):

        # 各処理時間を小数点以下2桁で表示
        for label, key in items:
            st.write(f"{label}：{state[key]:.2f}秒")


# 端末に応じたダウンロードボタンの表示
def show_downloads(device):

    st.subheader("6. 結果を保存")

    # 保存済み推定結果の取得
    state = st.session_state

    # PCの場合：MusicXML・PDFの両方を表示
    if device == "PC":

        # ダウンロードボタンの左右配置
        xml_col, pdf_col = st.columns(2)

        # MusicXMLダウンロードボタン
        with xml_col:
            st.download_button(
                label="MusicXMLをダウンロード",
                data=state["result_musicxml"],
                file_name=state["result_download_name"],
                mime="application/octet-stream",
                type="primary",
                use_container_width=True,
            )

        # PDFダウンロードボタン
        with pdf_col:
            st.download_button(
                label="PDFをダウンロード",
                data=state["result_pdf"],
                file_name=state["result_pdf_download_name"],
                mime="application/pdf",
                type="primary",
                use_container_width=True,
            )

    # タブレットの場合：PDFのみ表示
    else:
        st.download_button(
            label="PDFをダウンロード",
            data=state["result_pdf"],
            file_name=state["result_pdf_download_name"],
            mime="application/octet-stream",
            type="primary",
            use_container_width=True,
        )


# 保存済み運指推定結果の表示
def show_results(device):

    # セッション状態の取得
    state = st.session_state

    # 推定結果が存在しない場合は処理を終了
    if "result_musicxml" not in state:
        return

    # 運指推定完了メッセージ
    st.success("運指推定が完了しました。")

    # 推定時に使用した演奏レベルの表示
    st.write(
        f"演奏レベル：{state['result_level']}"
    )

    # タイムラインイベント数の表示
    st.write(
        f"読み込んだ演奏イベント数："
        f"{state['result_event_count']}"
    )

    # DPによって推定された運指状態数の表示
    st.write(
        f"推定した運指状態数："
        f"{state['result_path_count']}"
    )

    # 処理時間の表示
    show_processing_time()

    # ダウンロードボタンの表示
    show_downloads(device)

    # 条件変更・再計算ボタンの表示
    retry = st.button(
        "条件を変えてやり直す",
        use_container_width=True,
    )

    # ダウンロード先の説明
    st.caption("保存先はブラウザの設定に従います。")

    # やり直しボタンが押された場合
    if retry:

        # 推定結果・固定条件の初期化
        # 修正履歴は保持
        clear_results(clear_history=False)

        # 画面の再実行
        st.rerun()


# 運指提案と推定結果表示の統合
def show_proposal(settings):

    # 運指提案ボタンの表示・運指推定
    propose_fingering(settings)

    # 利用端末に応じた推定結果の表示
    show_results(settings["device"])
