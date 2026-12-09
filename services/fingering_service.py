
"""
運指提案・再提案サービス

・楽譜の読み込みと解析
・固定運指条件の設定
・動的計画法による運指推定
・楽譜への運指の書き込み
・MusicXMLとPDFの生成
・処理時間の計測
"""

import tempfile
import time
from pathlib import Path

from io_utils.musicxml_io import load_musicxml
from io_utils.musicxml_writer import (
    annotate_score_with_source_states,
)

from score.timeline import (
    build_timeline_events,
    timeline_to_events,
)

from score.note_mapping import build_source_state_map

from algorithms.dp import estimate_fingering_segmented
from algorithms.fixed_fingering import (
    build_fixed_fingers_by_event,
)


# ==========================================
# 初回提案・再提案の共通処理
# ==========================================

def run_fingering(
    uploaded_file,
    L,
    long_note_threshold,
    selected_positions,
    fixed_notes=None
):
    """
    楽譜から運指を推定し、
    MusicXML・PDF・処理時間などを返す。

    fixed_notes=None:
        初回の運指提案

    fixed_notesが指定されている場合:
        固定条件付きの運指再提案
    """

    with tempfile.TemporaryDirectory() as temp_dir:

        # ----------------------------------
        # 入力ファイルの一時保存
        # ----------------------------------

        input_suffix = Path(uploaded_file.name).suffix

        input_path = (
            Path(temp_dir) / f"input{input_suffix}"
        )

        input_path.write_bytes(
            uploaded_file.getvalue()
        )

        # ----------------------------------
        # 楽譜の読み込み・解析
        # ----------------------------------

        load_start = time.perf_counter()

        score, _, _, bpm = load_musicxml(input_path)

        timeline_events = build_timeline_events(score)

        # 固定条件の変換
        fixed = None

        if fixed_notes is not None:
            fixed = build_fixed_fingers_by_event(
                timeline_events,
                fixed_notes
            )

        events, note_lengths = timeline_to_events(
            timeline_events,
            bpm
        )

        load_seconds = (
            time.perf_counter() - load_start
        )

        # ----------------------------------
        # 運指推定
        # ----------------------------------

        estimate_start = time.perf_counter()

        best_path = estimate_fingering_segmented(
            score,
            events,
            note_lengths,
            timeline_events,
            bpm,
            L,
            long_note_threshold=long_note_threshold,
            selected_positions=selected_positions,
            fixed_fingers_by_event=fixed,
        )

        estimate_seconds = (
            time.perf_counter() - estimate_start
        )

        # ----------------------------------
        # 楽譜への運指の書き込み
        # ----------------------------------

        output_start = time.perf_counter()

        source_state_map = build_source_state_map(
            timeline_events,
            best_path
        )

        annotate_score_with_source_states(
            score,
            timeline_events,
            source_state_map
        )

        # ----------------------------------
        # MusicXMLの生成
        # ----------------------------------

        output_path = (
            Path(temp_dir) / "fingering_result.musicxml"
        )

        score.write(
            "musicxml",
            fp=str(output_path)
        )

        # ----------------------------------
        # PDFの生成
        # ----------------------------------

        pdf_output_path = (
            Path(temp_dir) / "fingering_result.pdf"
        )

        score.write(
            "musicxml.pdf",
            fp=str(pdf_output_path)
        )

        pdf_result_data = pdf_output_path.read_bytes()
        result_data = output_path.read_bytes()

        output_seconds = (
            time.perf_counter() - output_start
        )

        total_seconds = (
            load_seconds
            + estimate_seconds
            + output_seconds
        )

    # ----------------------------------
    # 推定結果の返却
    # ----------------------------------

    return {
        "musicxml": result_data,
        "pdf": pdf_result_data,
        "event_count": len(events),
        "path_count": len(best_path),
        "load_seconds": load_seconds,
        "estimate_seconds": estimate_seconds,
        "output_seconds": output_seconds,
        "total_seconds": total_seconds,
    }


# ==========================================
# 固定条件付き運指再提案
# ==========================================

def run_refingering(
    uploaded_file,
    fixed_notes,
    L,
    long_note_threshold,
    selected_positions
):
    """
    指定した固定条件で運指を再計算し、
    MusicXMLとPDFを返す。
    """

    result = run_fingering(
        uploaded_file=uploaded_file,
        L=L,
        long_note_threshold=long_note_threshold,
        selected_positions=selected_positions,
        fixed_notes=fixed_notes,
    )

    return result["musicxml"], result["pdf"]
