
"""指番号の修正情報と修正履歴を管理する。"""

from datetime import datetime
from zoneinfo import ZoneInfo


NOTE_KEYS = (
    "partId",
    "voiceId",
    "measureNumber",
    "offset",
    "midi",
)


def note_key(note):
    """音符を識別するためのキーを取得する。"""
    return tuple(note[key] for key in NOTE_KEYS)


def merge_edits(previous, current, keep_previous=True):
    """過去と今回の修正情報を統合する。"""
    merged = (
        [note.copy() for note in previous]
        if keep_previous
        else []
    )

    for new_note in current:
        key = note_key(new_note)

        index = next(
            (
                i for i, note in enumerate(merged)
                if note_key(note) == key
            ),
            None,
        )

        if index is None:
            merged.append(new_note.copy())
        else:
            merged[index] = new_note.copy()

    return merged


def build_edit_history(edits):
    """今回の修正情報から修正履歴を生成する。"""
    history = []

    for note in edits:
        item = {
            key: note[key]
            for key in NOTE_KEYS
        }

        item.update({
            "before_fingering": note.get("before_fingering"),
            "after_fingering": note["fingering"],
            "timestamp": datetime.now(
                ZoneInfo("Asia/Tokyo")
            ).isoformat(timespec="seconds"),
        })

        history.append(item)

    return history
