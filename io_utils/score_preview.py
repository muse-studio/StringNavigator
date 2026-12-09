"""
楽譜プレビュー画像の生成処理

・MusicXMLからPNGへの変換
・ページ順の整理
・タブレット向け画像の軽量化
"""

import re
import tempfile
from pathlib import Path
from io import BytesIO

from PIL import Image
from music21 import converter
import streamlit as st


@st.cache_data(
    show_spinner=False
)
def create_score_preview(
    file_data,
    file_suffix
):
    """MusicXMLを楽譜画像へ変換する"""

    with tempfile.TemporaryDirectory() as temp_dir:

        temp_path = Path(temp_dir)

        input_path = (
            temp_path
            / f"preview_input{file_suffix}"
        )

        input_path.write_bytes(file_data)

        preview_score = converter.parse(
            str(input_path)
        )

        requested_path = (
            temp_path
            / "score_preview.png"
        )

        written_path = preview_score.write(
            "musicxml.png",
            fp=str(requested_path)
        )

        all_image_paths = list(
            temp_path.glob("*.png")
        )


        def get_page_number(image_path):

            match = re.search(
                r"-(\d+)\.png$",
                image_path.name
            )

            if match:
                return int(
                    match.group(1)
                )

            return 0


        numbered_image_paths = [
            image_path
            for image_path in all_image_paths
            if re.search(
                r"-(\d+)\.png$",
                image_path.name
            )
        ]


        if numbered_image_paths:

            image_paths = sorted(
                numbered_image_paths,
                key=get_page_number
            )

        else:

            image_paths = sorted(
                all_image_paths
            )

        if not image_paths and written_path:
            written_path = Path(
                written_path
            )

            if written_path.exists():
                image_paths = [
                    written_path
                ]

        if not image_paths:
            raise FileNotFoundError(
                "楽譜画像を作成できませんでした。"
            )

        # ==========================================
        # iPad用にプレビュー画像を軽量化
        # ==========================================

        preview_images = []


        for image_path in image_paths:

            with Image.open(image_path) as image:

                image.thumbnail(
                    (1200, 1700),
                    Image.Resampling.LANCZOS
                )

                if image.mode != "RGB":

                    background = Image.new(
                        "RGB",
                        image.size,
                        "white"
                    )

                    if "A" in image.getbands():

                        background.paste(
                            image,
                            mask=image.getchannel("A")
                        )

                    else:

                        background.paste(image)

                    image = background


                image_buffer = BytesIO()

                image.save(
                    image_buffer,
                    format="JPEG",
                    quality=85,
                    optimize=True
                )

                preview_images.append(
                    image_buffer.getvalue()
                )


        return preview_images

