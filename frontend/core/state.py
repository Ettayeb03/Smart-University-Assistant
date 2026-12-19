from __future__ import annotations

from typing import Any

import streamlit as st

DEFAULT_STATE: dict[str, Any] = {
    "token": None,
    "auth_max_age": 30 * 60,
    "auth_cookie_checked": False,
    "auth_cookie_action": "noop",
    "auth_logged_out": False,
    "user": None,
    "pending_redirect": None,
    "active_conversation_id": None,
    "conversations": [],
    "conversations_loaded": False,
    "conversations_error": None,
    "messages": [],
    "login_error": None,
    "chat_draft": "",
}


def init_session_state() -> None:
    """Initialise les clés de session Streamlit manquantes."""
    for key, value in DEFAULT_STATE.items():
        if key not in st.session_state:
            st.session_state[key] = list(value) if isinstance(value, list) else value


def reset_chat_state() -> None:
    """Réinitialise l'état local des conversations."""
    st.session_state.conversations = []
    st.session_state.conversations_loaded = False
    st.session_state.conversations_error = None
    st.session_state.messages = []
    st.session_state.active_conversation_id = None
    st.session_state.chat_draft = ""
