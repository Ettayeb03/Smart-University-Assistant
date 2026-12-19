from __future__ import annotations

from html import escape

import streamlit as st

from frontend.core.api import (
    display_name,
    get_admin_users,
    get_first,
    normalize_role,
    request_first_success,
    user_initials,
)
from frontend.core.ui import (
    active_badge_html,
    render_html,
    render_page_header,
    role_badge_html,
)

ROLE_OPTIONS = ["student", "teacher", "admin"]
ROLE_LABELS = {
    "student": "Étudiant",
    "teacher": "Enseignant",
    "admin": "Administrateur",
}
ROLE_TO_API = {
    "etudiant": "student",
    "enseignant": "teacher",
    "admin": "admin",
}


def render_users_page() -> None:
    render_page_header(
        "Administration",
        "Gestion des utilisateurs",
        "Créez, filtrez, modifiez ou désactivez les comptes étudiants, enseignants et administrateurs.",
    )

    users = get_admin_users()
    roles = [normalize_role(u) for u in users]

    st.markdown(
        f"""
        <div class="stat-strip">
            <span class="stat-pill">Total <strong>{len(users)}</strong></span>
            <span class="stat-pill">Étudiants <strong>{roles.count('etudiant')}</strong></span>
            <span class="stat-pill">Enseignants <strong>{roles.count('enseignant')}</strong></span>
            <span class="stat-pill">Administrateurs <strong>{roles.count('admin')}</strong></span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.expander("Ajouter un utilisateur", icon=":material/person_add:", expanded=False):
        with st.form("create_user_form"):
            col1, col2 = st.columns(2)
            with col1:
                first_name = st.text_input("Prénom", key="create_first_name")
                last_name = st.text_input("Nom", key="create_last_name")
                email = st.text_input("Adresse e-mail", key="create_email")
            with col2:
                role = st.selectbox(
                    "Rôle",
                    ROLE_OPTIONS,
                    format_func=lambda v: ROLE_LABELS[v],
                    key="create_role",
                )
                password = st.text_input(
                    "Mot de passe provisoire",
                    type="password",
                    key="create_password",
                )
            create = st.form_submit_button("Créer le compte", type="primary")

        if create:
            full_name = f"{first_name.strip()} {last_name.strip()}".strip()
            if not first_name.strip() or not last_name.strip() or not email.strip() or not password:
                st.error("Le prénom, le nom, l'e-mail et le mot de passe sont obligatoires.")
            elif len(password) < 8:
                st.error("Le mot de passe doit contenir au moins 8 caractères.")
            else:
                response, error = request_first_success(
                    [
                        (
                            "POST",
                            "/admin/users",
                            {
                                "full_name": full_name,
                                "email": email.strip(),
                                "password": password,
                                "role": role,
                            },
                        )
                    ]
                )
                if response:
                    st.success("Utilisateur créé.")
                    st.rerun()
                else:
                    st.error("La création a échoué. Veuillez réessayer.")

    st.write("")
    with st.container(key="surface_card_users_list"):
        st.markdown("<div class='card-section-title'>Répertoire des comptes</div>", unsafe_allow_html=True)
        st.markdown("<div class='card-section-sub'>Recherche instantanée et filtrage par profil</div>", unsafe_allow_html=True)

        f_col1, f_col2 = st.columns([2.2, 1])
        with f_col1:
            search_user = st.text_input(
                "Rechercher un utilisateur",
                placeholder="Nom, prénom ou adresse e-mail...",
                key="search_users",
            ).strip().casefold()
        with f_col2:
            role_filter = st.selectbox(
                "Filtrer par rôle",
                ["tous", "etudiant", "enseignant", "admin"],
                format_func=lambda v: {
                    "tous": "Tous les rôles",
                    "etudiant": "Étudiants",
                    "enseignant": "Enseignants",
                    "admin": "Administrateurs",
                }[v],
                key="filter_role_users",
            )

        filtered_users = []
        for user in users:
            u_role = normalize_role(user)
            if role_filter != "tous" and u_role != role_filter:
                continue
            searchable = " ".join(
                [
                    str(get_first(user, "full_name", "name", "username", default="")),
                    str(get_first(user, "email", default="")),
                    u_role,
                ]
            ).casefold()
            if not search_user or search_user in searchable:
                filtered_users.append(user)

        st.caption(f"{len(filtered_users)} résultat(s) sur {len(users)}")
        if not filtered_users:
            st.info("Aucun utilisateur ne correspond à ces critères.")
            return

        rows_html = []
        for user in filtered_users:
            uid = get_first(user, "id", "user_id", default="—")
            u_role = normalize_role(user)
            is_active = bool(get_first(user, "is_active", "active", default=True))
            rows_html.append(
                f"<tr>"
                f"<td class='tbl-muted'>#{escape(str(uid))}</td>"
                f"<td><div class='tbl-user'><span class='tbl-avatar {escape(u_role)}'>{escape(user_initials(user))}</span>"
                f"<span class='tbl-name'>{escape(display_name(user))}</span></div></td>"
                f"<td class='tbl-muted'>{escape(str(get_first(user, 'email', default='—')))}</td>"
                f"<td>{role_badge_html(u_role)}</td>"
                f"<td>{active_badge_html(is_active)}</td>"
                f"</tr>"
            )

        render_html(
            f"""
            <div class="emsi-table-wrap">
                <table class="emsi-table">
                    <thead>
                        <tr>
                            <th>ID</th>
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

    st.write("")
    with st.container(key="surface_card_users_edit"):
        st.markdown("<div class='card-section-title'>Modifier ou supprimer un compte</div>", unsafe_allow_html=True)
        st.markdown("<div class='card-section-sub'>Sélectionnez un compte pour modifier ses informations ou le désactiver.</div>", unsafe_allow_html=True)

        choices = {
            f"{display_name(user)} — {get_first(user, 'email', default='sans e-mail')} [ID #{get_first(user, 'id', 'user_id', default='?')}]": user
            for user in filtered_users
        }
        selected_label = st.selectbox(
            "Sélectionner un compte",
            list(choices.keys()),
            key="selected_user_edit",
        )
        selected = choices[selected_label]
        selected_id = get_first(selected, "id", "user_id")
        if selected_id is None:
            st.warning("L'identifiant de ce compte est introuvable.")
            return

        full_name = str(get_first(selected, "full_name", "name", default="")).strip()
        name_parts = full_name.split(maxsplit=1)
        default_first = name_parts[0] if name_parts else ""
        default_last = name_parts[1] if len(name_parts) > 1 else ""
        active_default = bool(get_first(selected, "is_active", "active", default=True))
        current_role_api = ROLE_TO_API.get(normalize_role(selected), normalize_role(selected))

        with st.form(f"edit_user_form_{selected_id}"):
            col1, col2 = st.columns(2)
            with col1:
                edit_first = st.text_input("Prénom", value=default_first, key=f"edit_first_{selected_id}")
                edit_email = st.text_input(
                    "Adresse e-mail",
                    value=str(get_first(selected, "email", default="")),
                    key=f"edit_email_{selected_id}",
                )
            with col2:
                edit_last = st.text_input("Nom", value=default_last, key=f"edit_last_{selected_id}")
                edit_role = st.selectbox(
                    "Rôle",
                    ROLE_OPTIONS,
                    format_func=lambda v: ROLE_LABELS[v],
                    index=ROLE_OPTIONS.index(current_role_api) if current_role_api in ROLE_OPTIONS else 0,
                    key=f"edit_role_{selected_id}",
                )
            edit_active = st.checkbox("Compte actif", value=active_default, key=f"edit_active_{selected_id}")
            save = st.form_submit_button("Enregistrer les modifications", type="primary")

        if save:
            edited_full_name = f"{edit_first.strip()} {edit_last.strip()}".strip()
            if not edited_full_name or not edit_email.strip():
                st.error("Le prénom, le nom et l'e-mail sont obligatoires.")
            else:
                response, error = request_first_success(
                    [
                        (
                            "PATCH",
                            f"/admin/users/{selected_id}",
                            {
                                "full_name": edited_full_name,
                                "email": edit_email.strip(),
                                "role": edit_role,
                                "is_active": edit_active,
                            },
                        )
                    ]
                )
                if response:
                    st.success("Compte mis à jour.")
                    st.rerun()
                else:
                    st.error("La modification a échoué. Veuillez réessayer.")

        st.divider()
        confirm_key = f"confirm_delete_user_{selected_id}"
        if st.button("Supprimer ce compte", icon=":material/delete:", key=f"delete_user_{selected_id}"):
            st.session_state[confirm_key] = True

        if st.session_state.get(confirm_key, False):
            st.warning(
                f"Confirmer la suppression de « {display_name(selected)} » ({get_first(selected, 'email', default='sans e-mail')}) ?"
            )
            yes_col, no_col = st.columns(2)
            with yes_col:
                if st.button("Oui, supprimer", type="primary", key=f"confirm_yes_user_{selected_id}", use_container_width=True):
                    response, error = request_first_success([("DELETE", f"/admin/users/{selected_id}", None)])
                    if response:
                        st.session_state[confirm_key] = False
                        st.success("Compte supprimé.")
                        st.rerun()
                    else:
                        st.error("La suppression a échoué. Veuillez réessayer.")
            with no_col:
                if st.button("Annuler", key=f"confirm_no_user_{selected_id}", use_container_width=True):
                    st.session_state[confirm_key] = False
                    st.rerun()
