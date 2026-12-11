# 楽譜ライブラリの画面

import hashlib
from pathlib import Path

import streamlit as st

from services.workspace_service import (
    WORKSPACE_DIR,
    decode_value,
    is_saved_key,
    save_workspace,
    load_workspace,
    list_workspaces,
    rename_workspace,
    delete_workspace,
    get_last_workspace,
    set_last_workspace,
)


# 作業データの復元
def restore_workspace(workspace_id):

    data = load_workspace(workspace_id)

    source_data = decode_value(data["source_data"])
    source_name = Path(data["source_name"]).name

    source_path = (
        WORKSPACE_DIR
        / "_sources"
        / workspace_id
        / source_name
    )

    source_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    source_path.write_bytes(source_data)

    restored = {
        key: decode_value(value)
        for key, value in data["state"].items()
        if is_saved_key(key)
    }

    state = st.session_state

    for key in list(state.keys()):
        if is_saved_key(key):
            del state[key]

    for key, value in restored.items():
        state[key] = value

    state["pc_selected_musicxml_path"] = str(source_path)
    state["dev_restored_source_path"] = str(source_path)

    state["input_file_id"] = hashlib.sha256(
        source_data
    ).hexdigest()

    state["active_workspace_id"] = workspace_id
    state["workspace_save_name"] = data["name"]

    state["edit_revision"] = (
        state.get("edit_revision", 0) + 1
    )

    state["uploader_revision"] = (
        state.get("uploader_revision", 0) + 1
    )

    set_last_workspace(workspace_id)


# 起動時の自動復元と読み込み
def auto_restore_workspace():

    state = st.session_state

    requested = state.pop(
        "requested_workspace_id",
        None,
    )

    try:
        if requested is not None:
            restore_workspace(requested)
            state["workspace_restore_checked"] = True
            return

        if state.get("workspace_restore_checked"):
            return

        state["workspace_restore_checked"] = True

        workspace_id = get_last_workspace()

        if workspace_id is not None:
            restore_workspace(workspace_id)

    except Exception as error:
        st.sidebar.error(
            "作業データを復元できませんでした。"
        )
        st.sidebar.exception(error)


# 読み込みの予約
def request_workspace(workspace_id):
    st.session_state["requested_workspace_id"] = (
        workspace_id
    )


# 現在の作業状態の保存
def save_current_workspace(settings, overwrite=False):

    state = st.session_state
    uploaded_file = settings["uploaded_file"]

    if uploaded_file is None:
        return

    workspace_id = (
        state.get("active_workspace_id")
        if overwrite
        else None
    )

    workspace_id = save_workspace(
        name=state["workspace_save_name"],
        source_name=uploaded_file.name,
        source_data=uploaded_file.getvalue(),
        state=dict(state),
        workspace_id=workspace_id,
    )

    state["active_workspace_id"] = workspace_id


# 保存データの削除
def remove_workspace(workspace_id):

    delete_workspace(workspace_id)

    if (
        st.session_state.get("active_workspace_id")
        == workspace_id
    ):
        st.session_state.pop(
            "active_workspace_id",
            None,
        )


# 現在の作業データの保存画面
def show_save_controls(settings):

    uploaded_file = settings["uploaded_file"]

    st.markdown("**現在の作業データ**")

    if uploaded_file is None:
        st.caption(
            "楽譜を読み込んでください。"
        )
        return

    state = st.session_state

    state.setdefault(
        "workspace_save_name",
        Path(uploaded_file.name).stem,
    )

    name = st.text_input(
        "保存名",
        key="workspace_save_name",
    )

    active_id = state.get("active_workspace_id")

    st.caption(uploaded_file.name)

    if active_id:
        st.caption(
            "保存済みの作業データを編集中"
        )

    col1, col2 = st.columns(2)

    with col1:
        create = st.button(
            "新規保存",
            key="workspace_create",
            disabled=not name.strip(),
            use_container_width=True,
        )

    with col2:
        overwrite = st.button(
            "上書き保存",
            key="workspace_overwrite",
            disabled=(
                not active_id
                or not name.strip()
            ),
            use_container_width=True,
        )

    if create or overwrite:
        try:
            save_current_workspace(
                settings,
                overwrite=overwrite,
            )

            state["workspace_message"] = (
                "作業データを保存しました。"
            )

            st.rerun()

        except Exception as error:
            st.exception(error)


# 保存済み楽譜の管理画面
def show_saved_workspaces():

    st.markdown("**保存済みの楽譜**")

    workspaces = list_workspaces()

    if not workspaces:
        st.caption(
            "保存済みの楽譜はありません。"
        )
        return

    items = {
        item["id"]: item
        for item in workspaces
    }

    selected = st.selectbox(
        "楽譜を選択",
        options=list(items),
        format_func=lambda key: items[key]["name"],
        key="workspace_selection",
    )

    item = items[selected]

    st.caption(item["source_name"])

    st.caption(
        "最終保存："
        + item["updated_at"][:16].replace("T", " ")
    )

    if item["estimated"]:
        st.caption("運指推定済み")
    else:
        st.caption("運指推定前")

    st.button(
        "選択した楽譜を開く",
        key="workspace_open",
        type="primary",
        use_container_width=True,
        on_click=request_workspace,
        args=(selected,),
    )

    st.caption(
        "未保存の変更は失われます。"
    )

    with st.expander("名前変更"):

        new_name = st.text_input(
            "新しい保存名",
            value=item["name"],
            key=f"workspace_rename_{selected}",
        )

        if st.button(
            "名前を変更",
            key="workspace_rename_button",
            disabled=not new_name.strip(),
        ):
            try:
                rename_workspace(selected, new_name)

                if (
                    st.session_state.get(
                        "active_workspace_id"
                    ) == selected
                ):
                    st.session_state[
                        "workspace_next_name"
                    ] = new_name

                st.rerun()

            except Exception as error:
                st.exception(error)

    with st.expander("削除"):

        confirmed = st.checkbox(
            "この作業データを削除する",
            key=f"workspace_confirm_delete_{selected}",
        )

        if st.button(
            "削除する",
            key="workspace_delete",
            disabled=not confirmed,
        ):
            try:
                remove_workspace(selected)
                st.rerun()

            except Exception as error:
                st.exception(error)


# 楽譜ライブラリ
def show_workspace(settings):

    state = st.session_state

    next_name = state.pop(
        "workspace_next_name",
        None,
    )

    if next_name is not None:
        state["workspace_save_name"] = next_name

    with st.sidebar:

        st.header("楽譜ライブラリ")

        message = state.pop(
            "workspace_message",
            None,
        )

        if message:
            st.success(message)

        show_save_controls(settings)

        st.divider()

        show_saved_workspaces()
