
"""ローカルファイルの選択と前回使用したフォルダの管理。"""

from pathlib import Path


LAST_DIRECTORY_FILE = (
    Path(__file__).resolve().parent.parent
    / ".stringnavigator_last_musicxml_dir.txt"
)


class LocalSelectedFile:
    """ローカルファイルをUploadedFileと同様に扱う。"""

    def __init__(self, file_path):
        self.path = Path(file_path)
        self.name = self.path.name
        self._data = self.path.read_bytes()

    def getvalue(self):
        return self._data


def get_last_pc_directory():
    """前回選択したフォルダを取得する。"""
    try:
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
    """選択したファイルのフォルダを保存する。"""
    try:
        LAST_DIRECTORY_FILE.write_text(
            str(Path(file_path).parent),
            encoding="utf-8",
        )
    except Exception:
        pass


def open_pc_musicxml_dialog():
    """PCのファイル選択画面を開く。"""
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()

    try:
        root.attributes("-topmost", True)
    except Exception:
        pass

    options = {
        "title": "MusicXMLファイルを選択",
        "filetypes": [
            ("MusicXMLファイル", "*.musicxml *.xml *.mxl"),
            ("すべてのファイル", "*.*"),
        ],
    }

    last_dir = get_last_pc_directory()

    if last_dir is not None:
        options["initialdir"] = str(last_dir)

    try:
        selected = filedialog.askopenfilename(**options)
    finally:
        root.destroy()

    if not selected:
        return None

    path = Path(selected)
    save_last_pc_directory(path)

    return path
