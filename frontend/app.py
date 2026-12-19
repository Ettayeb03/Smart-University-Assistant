# python -m uvicorn backend.main:app --reload
# python -m streamlit run .\frontend\app.py
from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

st.set_page_config(
    page_title="EMSI | Assistant universitaire",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="collapsed",
)

from frontend.core.api import normalize_role
from frontend.core.auth import (
    load_current_user,
    render_auth_cookie_bridge,
    restore_auth_from_cookie,
)
from frontend.core.state import init_session_state
from frontend.core.styles import inject_styles
from frontend.core.ui import render_top_navbar
from frontend.views.assistant import render_assistant_page
from frontend.views.dashboard import render_dashboard_page
from frontend.views.documents import render_documents_page
from frontend.views.login import render_login_page
from frontend.views.users import render_users_page

ASSISTANT_ICON = ":material/forum:"


def main() -> None:
    init_session_state()
    inject_styles()
    restore_auth_from_cookie()

    # Non connecté : seule la route /login est accessible.
    if not st.session_state.get("token"):
        login_page = st.Page(
            render_login_page,
            title="Connexion",
            icon=":material/login:",
            url_path="login",
            default=True,
        )
        active_page = st.navigation([login_page], position="hidden")
        active_page.run()
        render_auth_cookie_bridge()
        return

    if not st.session_state.get("user"):
        st.session_state.user = load_current_user() or {"role": "user"}

    user = st.session_state.user or {}
    role = normalize_role(user)

    # Définition des vraies routes selon le rôle.
    assistant_page = st.Page(
        render_assistant_page,
        title="Assistant",
        icon=ASSISTANT_ICON,
        url_path="assistant",
        default=(role != "admin"),
    )

    if role == "admin":
        dashboard_page = st.Page(
            render_dashboard_page,
            title="Tableau de bord",
            icon=":material/dashboard:",
            url_path="dashboard",
            default=True,
        )
        documents_page = st.Page(
            render_documents_page,
            title="Documents",
            icon=":material/description:",
            url_path="documents",
        )
        users_page = st.Page(
            render_users_page,
            title="Utilisateurs",
            icon=":material/group:",
            url_path="users",
        )
        nav_items = [
            ("assistant", assistant_page, "Assistant", ASSISTANT_ICON),
            ("documents", documents_page, "Documents", ":material/description:"),
            ("dashboard", dashboard_page, "Tableau de bord", ":material/dashboard:"),
            ("users", users_page, "Utilisateurs", ":material/group:"),
        ]
        pages = [dashboard_page, assistant_page, documents_page, users_page]
        page_map = {
            "dashboard": dashboard_page,
            "assistant": assistant_page,
            "documents": documents_page,
            "users": users_page,
        }
    else:
        nav_items = [
            ("assistant", assistant_page, "Assistant", ASSISTANT_ICON),
        ]
        pages = [assistant_page]
        page_map = {"assistant": assistant_page}

    active_page = st.navigation(pages, position="hidden")

    # Redirection initiale après connexion vers l'URL adaptée au rôle.
    pending_redirect = st.session_state.pop("pending_redirect", None)
    if pending_redirect and pending_redirect in page_map:
        st.switch_page(page_map[pending_redirect])

    render_top_navbar(nav_items, active_page, user, role)
    active_page.run()
    render_auth_cookie_bridge()


if __name__ == "__main__":
    main()
