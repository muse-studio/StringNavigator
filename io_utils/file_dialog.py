"""
PCでのMusicXMLファイル選択処理

・ローカルファイルの取得
・前回選択したフォルダの管理
・Windowsのファイル選択画面
"""

from pathlib import Path


LAST_DIRECTORY_FILE = (
    Path(__file__).resolve().parent.parent
    / ".stringnavigator_last_musicxml_dir.txt"
)


class LocalSelectedFile:
    """PCで選択したローカルファイルをUploadedFile風に扱う。"""

    def __init__(self, file_path):
        self.path = Path(file_path)
        self.name = self.path.name
        self._data = self.path.read_bytes()

    def getvalue(self):
        return self._data

def get_last_pc_directory():
    """前回PCで選択したフォルダを取得する。"""

    try:
        if LAST_DIRECTORY_FILE.exists():
            directory = Path(
                LAST_DIRECTORY_FILE.read_text(
                    encoding="utf-8"
                ).strip()
            )

            if directory.is_dir():
                return directory
    except Exception:
        pass

    return None

def save_last_pc_directory(file_path):
    """PCで最後に選択したフォルダを保存する。"""

    try:
        LAST_DIRECTORY_FILE.write_text(
            str(Path(file_path).parent),
            encoding="utf-8"
        )
    except Exception:
        pass

def open_pc_musicxml_dialog():
    """Windows PC上で通常のファイル選択画面を開く。"""

    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()

    try:
        root.attributes("-topmost", True)
    except Exception:
        pass

    dialog_options = {
        "title": "MusicXMLファイルを選択",
        "filetypes": [
            (
                "MusicXMLファイル",
                "*.musicxml *.xml *.mxl"
            ),
            ("すべてのファイル", "*.*"),
        ],
    }

    last_directory = get_last_pc_directory()

    if last_directory is not None:
        dialog_options["initialdir"] = str(
            last_directory
        )

    try:
        selected_path = filedialog.askopenfilename(
            **dialog_options
        )
    finally:
        root.destroy()

    if not selected_path:
        return None

    selected_path = Path(selected_path)
    save_last_pc_directory(selected_path)

    return selected_path
