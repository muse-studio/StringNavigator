
"""MusicXMLから楽譜プレビュー画像を生成する。"""

import re
import tempfile
from pathlib import Path
from io import BytesIO

from PIL import Image
from music21 import converter
import streamlit as st


PAGE_PATTERN = re.compile(r"-(\d+)\.png$")

PREVIEW_SIZE = (1200, 1700)
JPEG_QUALITY = 85


def get_page_paths(directory, written_path):
    """生成された画像をページ順に取得する。"""
    paths = list(directory.glob("*.png"))

    numbered = []

    for path in paths:
        match = PAGE_PATTERN.search(path.name)

        if match:
            numbered.append((int(match.group(1)), path))

    if numbered:
        numbered.sort(key=lambda pair: pair[0])
        paths = [path for _, path in numbered]
    else:
        paths = sorted(paths)

    if not paths and written_path:
        path = Path(written_path)

        if path.exists():
            paths = [path]

    if not paths:
        raise FileNotFoundError(
            "楽譜画像を作成できませんでした。"
        )

    return paths


def image_to_jpeg(path):
    """画像を軽量化し、JPEG形式のバイト列に変換する。"""
    with Image.open(path) as image:
        image.thumbnail(
            PREVIEW_SIZE,
            Image.Resampling.LANCZOS,
        )

        if image.mode != "RGB":
            background = Image.new(
                "RGB",
                image.size,
                "white",
            )

            if "A" in image.getbands():
                background.paste(
                    image,
                    mask=image.getchannel("A"),
                )
            else:
                background.paste(image)

            image = background

        buffer = BytesIO()

        image.save(
            buffer,
            format="JPEG",
            quality=JPEG_QUALITY,
            optimize=True,
        )

        return buffer.getvalue()


@st.cache_data(show_spinner=False)
def create_score_preview(file_data, file_suffix):
    """MusicXMLをページごとのプレビュー画像に変換する。"""
    with tempfile.TemporaryDirectory() as temp_dir:
        directory = Path(temp_dir)

        input_path = directory / f"preview_input{file_suffix}"
        input_path.write_bytes(file_data)

        score = converter.parse(str(input_path))

        output_path = directory / "score_preview.png"

        written_path = score.write(
            "musicxml.png",
            fp=str(output_path),
        )

        paths = get_page_paths(directory, written_path)

        return [
            image_to_jpeg(path)
            for path in paths
        ]
