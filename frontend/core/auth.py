from __future__ import annotations

from typing import Any

import requests
import streamlit as st

from frontend.core.api import api_request, get_error_message, get_first, response_json, safe_get
from frontend.core.config import AUTH_COOKIE_COMPONENT_DIR, AUTH_COOKIE_NAME
from frontend.core.state import DEFAULT_STATE, reset_chat_state

AUTH_COOKIE_COMPONENT = st.components.v1.declare_component(
    "emsi_auth_cookie",
    path=str(AUTH_COOKIE_COMPONENT_DIR),
)


def login_request(identifier: str, password: str) -> tuple[str | None, str | None]:
    attempts = [
        ("/auth/login", "json"),
        ("/auth/token", "form"),
    ]
    last_error = "Identifiants invalides ou route d'authentification indisponible."

    for endpoint, mode in attempts:
        try:
            if mode == "json":
                response = api_request(
                    "POST",
                    endpoint,
                    json={
                        "username": identifier,
                        "email": identifier,
                        "password": password,
                    },
                    authenticated=False,
                )
            else:
                response = api_request(
                    "POST",
                    endpoint,
                    data={"username": identifier, "password": password},
                    authenticated=False,
                )

            body = response_json(response)
            if response.ok and isinstance(body, dict):
                token = get_first(body, "access_token", "token")
                if token:
                    try:
                        st.session_state.auth_max_age = max(
                            1,
                            int(body.get("expires_in", 30 * 60)),
                        )
                    except (TypeError, ValueError):
                        st.session_state.auth_max_age = 30 * 60
                    return str(token), None

            last_error = get_error_message(response)
        except requests.RequestException as exc:
            last_error = f"Impossible de contacter l'API : {exc}"

    return None, last_error


def load_current_user() -> dict[str, Any] | None:
    body = safe_get("/auth/me")
    if isinstance(body, dict):
        nested = body.get("user")
        return nested if isinstance(nested, dict) else body
    return None


def restore_auth_from_cookie() -> None:
    """Restaure et valide la session depuis le cookie après une actualisation."""
    if st.session_state.get("auth_cookie_checked", False):
        return

    st.session_state.auth_cookie_checked = True
    if st.session_state.get("auth_logged_out", False):
        return

    cookies = st.context.cookies
    token = cookies[AUTH_COOKIE_NAME] if AUTH_COOKIE_NAME in cookies else None
    if not token:
        return

    st.session_state.token = token
    user = load_current_user()
    if not user:
        st.session_state.token = None
        st.session_state.auth_cookie_action = "clear"
        return

    st.session_state.user = user
    reset_chat_state()


def logout() -> None:
    for key, value in DEFAULT_STATE.items():
        st.session_state[key] = list(value) if isinstance(value, list) else value
    st.session_state.auth_logged_out = True
    st.session_state.auth_cookie_action = "clear"
    st.rerun()


def render_auth_cookie_bridge() -> None:
    """Synchronise le JWT validé avec le cookie navigateur same-origin."""
    token = st.session_state.get("token")
    action = "set" if token else st.session_state.get("auth_cookie_action", "noop")
    AUTH_COOKIE_COMPONENT(
        action=action,
        token=token or "",
        cookie_name=AUTH_COOKIE_NAME,
        max_age=int(st.session_state.get("auth_max_age", 30 * 60)),
        key="emsi_auth_cookie_bridge",
        default=None,
        height=1,
    )
