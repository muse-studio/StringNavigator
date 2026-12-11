# 作業データの保存・管理

import base64
import json
from datetime import datetime
from pathlib import Path
from uuid import UUID, uuid4


WORKSPACE_DIR = (
    Path(__file__).resolve().parent.parent
    / "saved_workspaces"
)

LAST_FILE = WORKSPACE_DIR / "last_workspace.json"


STATE_KEYS = {
    "device_mode",
    "textbook",
    "textbook_volume",
    "previous_textbook_volume",
    "position_8_plus",
    "advanced_split",
    "advanced_threshold",
    "fixed_notes",
    "pending_edits",
    "edit_history",
    "preview_mode",
    "preview_page",
    "score_operation_mode",
    "preview_keep_previous_fingering",
}


# バイナリデータの変換
def encode_value(value):
    if isinstance(value, bytes):
        return {
            "__bytes__": base64.b64encode(value).decode("ascii")
        }

    return value


# バイナリデータの復元
def decode_value(value):
    if isinstance(value, dict) and "__bytes__" in value:
        return base64.b64decode(value["__bytes__"])

    return value


# 保存対象の判定
def is_saved_key(key):
    return (
        key in STATE_KEYS
        or key.startswith("result_")
        or key.startswith("position_")
        or key.startswith("output_name_")
    )


# 作業データの保存先
def workspace_path(workspace_id):
    workspace_id = UUID(str(workspace_id)).hex
    return WORKSPACE_DIR / f"{workspace_id}.json"


# JSONの保存
def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)

    temp = path.with_name(
        f"{path.name}.{uuid4().hex}.tmp"
    )

    try:
        temp.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        temp.replace(path)

    finally:
        temp.unlink(missing_ok=True)


# JSONの読み込み
def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8")
    )


# 作業データの読み込み
def load_workspace(workspace_id):
    data = read_json(workspace_path(workspace_id))

    if data.get("version") != 1:
        raise ValueError("Unsupported workspace version")

    return data


# 最後に開いた作業データ
def set_last_workspace(workspace_id):
    write_json(
        LAST_FILE,
        {"workspace_id": workspace_id},
    )


def get_last_workspace():
    if not LAST_FILE.exists():
        return None

    workspace_id = read_json(LAST_FILE)["workspace_id"]

    if workspace_path(workspace_id).exists():
        return workspace_id

    return None


# 作業データの保存
def save_workspace(
    name,
    source_name,
    source_data,
    state,
    workspace_id=None,
):
    name = name.strip()

    if not name:
        raise ValueError("Workspace name is empty")

    now = datetime.now().astimezone().isoformat(
        timespec="seconds"
    )

    if workspace_id is None:
        workspace_id = uuid4().hex
        created_at = now
    else:
        previous = load_workspace(workspace_id)
        created_at = previous["created_at"]

    data = {
        "version": 1,
        "id": workspace_id,
        "name": name,
        "created_at": created_at,
        "updated_at": now,
        "source_name": Path(source_name).name,
        "source_data": encode_value(source_data),
        "state": {
            key: encode_value(value)
            for key, value in state.items()
            if is_saved_key(key)
        },
    }

    write_json(workspace_path(workspace_id), data)
    set_last_workspace(workspace_id)

    return workspace_id


# 保存済みデータの一覧
def list_workspaces():
    workspaces = []

    for path in WORKSPACE_DIR.glob("*.json"):
        if path == LAST_FILE:
            continue

        try:
            data = read_json(path)

            if data.get("version") != 1:
                continue

            workspaces.append({
                "id": data["id"],
                "name": data["name"],
                "updated_at": data["updated_at"],
                "source_name": data["source_name"],
                "estimated": (
                    "result_musicxml" in data["state"]
                ),
            })

        except (OSError, ValueError, KeyError):
            continue

    return sorted(
        workspaces,
        key=lambda item: item["updated_at"],
        reverse=True,
    )


# 保存名の変更
def rename_workspace(workspace_id, name):
    name = name.strip()

    if not name:
        raise ValueError("Workspace name is empty")

    data = load_workspace(workspace_id)
    data["name"] = name

    write_json(workspace_path(workspace_id), data)


# 作業データの削除
def delete_workspace(workspace_id):
    if get_last_workspace() == workspace_id:
        LAST_FILE.unlink(missing_ok=True)

    workspace_path(workspace_id).unlink(missing_ok=True)
