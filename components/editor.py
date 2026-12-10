"""Streamlit用の楽譜編集コンポーネントの定義。"""

from pathlib import Path

import streamlit as st


EDITOR_DIR = Path(__file__).parent / "editor"
HTML_PATH = EDITOR_DIR / "index.html"
JS_PATH = EDITOR_DIR / "editor.js"


score_editor = st.components.v2.component(
    "stringnavigator.score_editor",
    html=HTML_PATH.read_text(encoding="utf-8"),
    js=JS_PATH.read_text(encoding="utf-8"),
    isolate_styles=False,
)