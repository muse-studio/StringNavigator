
"""運指提案・再提案の実行と推定結果の出力。"""

import tempfile
import time
from pathlib import Path

from algorithms.dp import estimate_fingering_segmented
from algorithms.fixed_fingering import build_fixed_fingers_by_event

from score.timeline import build_timeline_events, timeline_to_events
from score.note_mapping import build_source_state_map

from io_utils.musicxml_io import load_musicxml
from io_utils.musicxml_writer import annotate_score_with_source_states


def export_score(score, directory):
    """楽譜をMusicXML・PDFに変換し、バイト列を返す。"""
    xml_path = directory / "fingering_result.musicxml"
    pdf_path = directory / "fingering_result.pdf"

    score.write("musicxml", fp=str(xml_path))
    score.write("musicxml.pdf", fp=str(pdf_path))

    pdf_data = pdf_path.read_bytes()
    xml_data = xml_path.read_bytes()

    return xml_data, pdf_data


def run_fingering(
    uploaded_file,
    L,
    long_note_threshold,
    selected_positions,
    fixed_notes=None,
):
    """運指を推定し、楽譜データと処理時間を返す。

    fixed_notesが指定された場合は固定条件付きで推定する。
    """
    with tempfile.TemporaryDirectory() as temp_dir:
        directory = Path(temp_dir)

        # 入力ファイルの一時保存
        suffix = Path(uploaded_file.name).suffix
        input_path = directory / f"input{suffix}"
        input_path.write_bytes(uploaded_file.getvalue())

        # 楽譜の読み込み・解析
        start = time.perf_counter()

        score, _, _, bpm = load_musicxml(input_path)
        timeline = build_timeline_events(score)

        fixed = None

        if fixed_notes is not None:
            fixed = build_fixed_fingers_by_event(
                timeline,
                fixed_notes,
            )

        events, lengths = timeline_to_events(timeline, bpm)

        load_seconds = time.perf_counter() - start

        # 動的計画法による運指推定
        start = time.perf_counter()

        path = estimate_fingering_segmented(
            score,
            events,
            lengths,
            timeline,
            bpm,
            L,
            long_note_threshold=long_note_threshold,
            selected_positions=selected_positions,
            fixed_fingers_by_event=fixed,
        )

        estimate_seconds = time.perf_counter() - start

        # 運指の書き込み・楽譜の出力
        start = time.perf_counter()

        state_map = build_source_state_map(timeline, path)

        annotate_score_with_source_states(
            score,
            timeline,
            state_map,
        )

        xml_data, pdf_data = export_score(score, directory)

        output_seconds = time.perf_counter() - start

        total_seconds = (
            load_seconds
            + estimate_seconds
            + output_seconds
        )

    return {
        "musicxml": xml_data,
        "pdf": pdf_data,
        "event_count": len(events),
        "path_count": len(path),
        "load_seconds": load_seconds,
        "estimate_seconds": estimate_seconds,
        "output_seconds": output_seconds,
        "total_seconds": total_seconds,
    }


def run_refingering(
    uploaded_file,
    fixed_notes,
    L,
    long_note_threshold,
    selected_positions,
):
    """固定条件付きで運指を再提案し、MusicXML・PDFを返す。"""
    result = run_fingering(
        uploaded_file=uploaded_file,
        L=L,
        long_note_threshold=long_note_threshold,
        selected_positions=selected_positions,
        fixed_notes=fixed_notes,
    )

    return result["musicxml"], result["pdf"]
