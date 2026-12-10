# OSMD表示用のMusicXML読み込み

from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree


# 圧縮MusicXMLから楽譜データを取得
def extract_musicxml(file_data):

    with ZipFile(BytesIO(file_data)) as archive:

        # 楽譜ファイルの格納位置を取得
        container = ElementTree.fromstring(
            archive.read("META-INF/container.xml")
        )

        # MusicXMLの格納先を検索
        for element in container.iter():

            if element.tag.split("}")[-1] != "rootfile":
                continue

            path = element.get("full-path")
            media_type = element.get("media-type")

            if not path:
                continue

            if media_type not in (
                None,
                "application/vnd.recordare.musicxml+xml",
            ):
                continue

            return archive.read(path)

    raise ValueError(
        "圧縮ファイル内にMusicXMLが見つかりません。"
    )


# OSMD表示用の文字列への変換
def load_musicxml_text(file_data, file_name):

    # ファイル形式の取得
    suffix = Path(file_name).suffix.lower()

    # 圧縮MusicXMLの展開
    if suffix == ".mxl":
        file_data = extract_musicxml(file_data)

    # 対応ファイル形式の確認
    elif suffix not in {".musicxml", ".xml"}:
        raise ValueError(
            "対応していないファイル形式です。"
        )

    # XMLの読み込み
    root = ElementTree.fromstring(file_data)

    # MusicXML形式の確認
    if root.tag.split("}")[-1] not in {
        "score-partwise",
        "score-timewise",
    }:
        raise ValueError(
            "MusicXML形式の楽譜ではありません。"
        )

    # XML文字列への変換
    return ElementTree.tostring(
        root,
        encoding="unicode",
    )