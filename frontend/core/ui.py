from __future__ import annotations

import base64
from html import escape
from typing import Any

import streamlit as st

from frontend.core.api import display_name, role_label, user_initials
from frontend.core.auth import logout
from frontend.core.config import LOGO_PATH

_SVG_ICONS = {
    "users": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>',
    "student": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 10v6M2 10l10-5 10 5-10 5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/></svg>',
    "teacher": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"/></svg>',
    "shield": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>',
    "file": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>',
}


def logo_data_uri() -> str | None:
    if not LOGO_PATH.exists():
        return None
    encoded = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def render_html(html: str) -> None:
    """Émet un bloc HTML compacté pour éviter l'interprétation Markdown en bloc de code."""
    compact = " ".join(line.strip() for line in html.splitlines() if line.strip())
    st.markdown(compact, unsafe_allow_html=True)


def render_page_header(
    eyebrow: str,
    title: str,
    subtitle: str = "",
) -> None:
    sub_html = f"<div class='emsi-page-subtitle'>{escape(subtitle)}</div>" if subtitle else ""
    render_html(
        f"""
        <div class="emsi-page-hero">
            <div>
                <div class="emsi-breadcrumb">
                    <span class="emsi-eyebrow">{escape(eyebrow)}</span>
                </div>
                <h1 class="emsi-page-title">{escape(title)}</h1>
                {sub_html}
            </div>
        </div>
        """
    )


def render_kpi_grid(items: list[dict[str, Any]]) -> None:
    cards = []
    for item in items:
        accent = item.get("accent", "")
        icon_svg = _SVG_ICONS.get(item.get("icon", "users"), _SVG_ICONS["users"])
        cards.append(
            f"<div class='kpi-card {escape(accent)}'>"
            f"<div class='kpi-top'>"
            f"<span class='kpi-label'>{escape(str(item['label']))}</span>"
            f"<span class='kpi-icon'>{icon_svg}</span>"
            f"</div>"
            f"<div class='kpi-value'>{escape(str(item['value']))}</div>"
            f"<div class='kpi-note'>{escape(str(item.get('note', '')))}</div>"
            f"</div>"
        )
    render_html(f"<div class='kpi-grid'>{''.join(cards)}</div>")


def role_badge_html(role: str) -> str:
    cls_map = {
        "admin": "badge-orange",
        "enseignant": "badge-blue",
        "etudiant": "badge-green",
    }
    cls = cls_map.get(role, "badge-gray")
    return f"<span class='badge {cls}'>{escape(role_label(role))}</span>"


def doc_status_badge_html(status: str) -> str:
    norm = (status or "").lower()
    if norm == "processed":
        return "<span class='badge badge-green'><span class='status-dot'></span>Traité</span>"
    if norm == "processing":
        return "<span class='badge badge-blue'><span class='status-dot'></span>En cours</span>"
    if norm == "failed":
        return "<span class='badge badge-red'><span class='status-dot'></span>Échec</span>"
    if norm == "pending":
        return "<span class='badge badge-amber'><span class='status-dot'></span>En attente</span>"
    return f"<span class='badge badge-gray'>{escape(status or '—')}</span>"


def active_badge_html(is_active: bool) -> str:
    if is_active:
        return "<span class='badge badge-green'><span class='status-dot'></span>Actif</span>"
    return "<span class='badge badge-gray'><span class='status-dot'></span>Inactif</span>"


def format_file_size(size_bytes: Any) -> str:
    try:
        size = float(size_bytes)
    except (TypeError, ValueError):
        return "—"
    if size < 1024:
        return f"{int(size)} o"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} Ko"
    return f"{size / (1024 * 1024):.2f} Mo"


def format_short_date(value: Any) -> str:
    if not value:
        return "—"
    text = str(value)
    return text[:10] if len(text) >= 10 else text


def render_top_navbar(
    nav_items: list[tuple[str, st.Page, str, str]],
    active_page: st.Page,
    user: dict[str, Any],
    role: str,
) -> None:
    """Barre de navigation SaaS utilisant de vraies routes (`st.page_link`)."""
    uri = logo_data_uri()
    logo_html = (
        f"<img class='nav-brand-logo' src='{uri}' alt='EMSI' />"
        if uri
        else "<span style='font-size:24px'>🎓</span>"
    )

    with st.container(key="top_navigation"):
        col_ratios = [1.85] + [1.0] * len(nav_items) + [1.65, 0.9]
        cols = st.columns(col_ratios, vertical_alignment="center")

        with cols[0]:
            st.markdown(
                f"""
                <div class="nav-brand-wrap">
                    {logo_html}
                    <div class="nav-brand-divider"></div>
                    <div>
                        <div class="nav-brand-title">EMSI Assistant</div>
                        <div class="nav-brand-sub">Portail IA</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        for idx, (route_key, page_obj, label, icon) in enumerate(nav_items, start=1):
            is_active = (active_page is page_obj) or (active_page == page_obj)
            wrapper_key = (
                f"nav_route_active_{route_key}"
                if is_active
                else f"nav_route_{route_key}"
            )
            with cols[idx]:
                with st.container(key=wrapper_key):
                    st.page_link(
                        page_obj,
                        label=label,
                        icon=icon,
                        use_container_width=True,
                    )

        with cols[-2]:
            st.markdown(
                f"""
                <div class="nav-user-card">
                    <div class="nav-user-meta">
                        <div class="nav-user-name">{escape(display_name(user))}</div>
                        <span class="nav-role-badge">{escape(role_label(role))}</span>
                    </div>
                    <div class="nav-avatar">{escape(user_initials(user))}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with cols[-1]:
            if st.button("Déconnexion", key="top_nav_logout", use_container_width=True):
                logout()
