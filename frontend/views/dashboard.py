from __future__ import annotations

from html import escape

import altair as alt
import pandas as pd
import streamlit as st

from frontend.core.api import (
    display_name,
    get_admin_dashboard,
    get_admin_users,
    get_documents,
    get_first,
    normalize_role,
    user_initials,
)
from frontend.core.ui import (
    active_badge_html,
    render_html,
    render_kpi_grid,
    render_page_header,
    role_badge_html,
)


def render_dashboard_page() -> None:
    render_page_header(
        "Administration",
        "Tableau de bord",
        "Consultez la répartition des comptes et le suivi des documents.",
    )

    dashboard = get_admin_dashboard()
    users = get_admin_users()
    documents = get_documents()
    roles = [normalize_role(user) for user in users]

    total_users = int(
        get_first(dashboard, "total_users", "users_count", default=len(users)) or 0
    )
    total_students = int(
        get_first(dashboard, "total_students", "students_count", default=roles.count("etudiant")) or 0
    )
    total_teachers = int(
        get_first(dashboard, "total_teachers", "teachers_count", default=roles.count("enseignant")) or 0
    )
    total_admins = int(
        get_first(dashboard, "total_admins", "admins_count", default=roles.count("admin")) or 0
    )
    total_docs = int(
        get_first(dashboard, "total_documents", "documents_count", default=len(documents)) or 0
    )

    render_kpi_grid(
        [
            {"label": "Utilisateurs", "value": total_users, "note": "Comptes enregistrés", "icon": "users"},
            {"label": "Étudiants", "value": total_students, "note": "En formation", "icon": "student"},
            {"label": "Enseignants", "value": total_teachers, "note": "Équipe pédagogique", "icon": "teacher", "accent": "blue"},
            {"label": "Administrateurs", "value": total_admins, "note": "Accès complet", "icon": "shield", "accent": "orange"},
            {"label": "Documents", "value": total_docs, "note": "Base documentaire", "icon": "file", "accent": "orange"},
        ]
    )

    left, right = st.columns([1.28, 0.72], gap="large")

    with left:
        with st.container(key="surface_card_chart"):
            st.markdown("<div class='card-section-title'>Répartition des comptes par rôle</div>", unsafe_allow_html=True)
            st.markdown("<div class='card-section-sub'>Nombre de comptes par profil</div>", unsafe_allow_html=True)
            if users:
                chart_df = pd.DataFrame(
                    {
                        "Rôle": ["Étudiants", "Enseignants", "Administrateurs"],
                        "Nombre": [
                            roles.count("etudiant"),
                            roles.count("enseignant"),
                            roles.count("admin"),
                        ],
                        "Couleur": ["#00843d", "#1d5b96", "#e84e1b"],
                    }
                )
                chart = (
                    alt.Chart(chart_df)
                    .mark_bar(cornerRadiusTopLeft=8, cornerRadiusTopRight=8, size=56)
                    .encode(
                        x=alt.X("Rôle:N", sort=None, axis=alt.Axis(labelAngle=0, title=None, labelFontSize=12)),
                        y=alt.Y("Nombre:Q", axis=alt.Axis(title="Comptes", gridColor="#edf2ef", tickMinStep=1)),
                        color=alt.Color("Couleur:N", scale=None, legend=None),
                        tooltip=["Rôle", "Nombre"],
                    )
                    .properties(height=250)
                    .configure_view(strokeWidth=0)
                    .configure_axis(labelColor="#3b5245", titleColor="#62756a", domainColor="#dfe7e2")
                )
                st.altair_chart(chart, use_container_width=True)
            else:
                st.info("Aucun compte à afficher.")

    with right:
        with st.container(key="surface_card_status"):
            st.markdown("<div class='card-section-title'>Suivi de l’activité</div>", unsafe_allow_html=True)
            st.markdown("<div class='card-section-sub'>Part des comptes actifs et des documents traités</div>", unsafe_allow_html=True)

            active_users = sum(
                1 for u in users if bool(get_first(u, "is_active", "active", default=True))
            )
            processed_docs = sum(
                1
                for d in documents
                if str(get_first(d, "status", "processing_status", default="")).lower() == "processed"
            )
            user_pct = int(round((active_users / len(users)) * 100)) if users else 0
            doc_pct = int(round((processed_docs / len(documents)) * 100)) if documents else 0

            st.markdown(
                f"""
                <div class="health-row">
                    <div class="health-head">
                        <span class="health-label">Comptes actifs</span>
                        <span class="health-value">{active_users} / {len(users)} ({user_pct}%)</span>
                    </div>
                    <div class="health-track"><div class="health-fill" style="width:{user_pct}%"></div></div>
                </div>
                <div class="health-row">
                    <div class="health-head">
                        <span class="health-label">Documents extraits</span>
                        <span class="health-value">{processed_docs} / {len(documents)} ({doc_pct}%)</span>
                    </div>
                    <div class="health-track"><div class="health-fill orange" style="width:{doc_pct}%"></div></div>
                </div>
                
                """,
                unsafe_allow_html=True,
            )
            st.write("")
            if st.button(
                "Actualiser les données",
                icon=":material/refresh:",
                use_container_width=True,
            ):
                st.rerun()

    st.write("")
    with st.container(key="surface_card_recent_users"):
        st.markdown("<div class='card-section-title'>Aperçu des comptes enregistrés</div>", unsafe_allow_html=True)
        st.markdown("<div class='card-section-sub'>Les huit premiers comptes de la liste</div>", unsafe_allow_html=True)

        if users:
            rows_html = []
            for item in users[:8]:
                role = normalize_role(item)
                is_active = bool(get_first(item, "is_active", "active", default=True))
                name = display_name(item)
                email = str(get_first(item, "email", default="—"))
                initials = user_initials(item)
                rows_html.append(
                    f"<tr>"
                    f"<td><div class='tbl-user'><span class='tbl-avatar {escape(role)}'>{escape(initials)}</span>"
                    f"<span class='tbl-name'>{escape(name)}</span></div></td>"
                    f"<td class='tbl-muted'>{escape(email)}</td>"
                    f"<td>{role_badge_html(role)}</td>"
                    f"<td>{active_badge_html(is_active)}</td>"
                    f"</tr>"
                )
            render_html(
                f"""
                <div class="emsi-table-wrap">
                    <table class="emsi-table">
                        <thead>
                            <tr>
                                <th>Utilisateur</th>
                                <th>Adresse e-mail</th>
                                <th>Rôle</th>
                                <th>Statut</th>
                            </tr>
                        </thead>
                        <tbody>{''.join(rows_html)}</tbody>
                    </table>
                </div>
                """
            )
        else:
            st.info("Aucun utilisateur à afficher.")
