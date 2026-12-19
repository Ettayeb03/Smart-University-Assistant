from __future__ import annotations

import streamlit as st

from frontend.core.api import normalize_role
from frontend.core.auth import load_current_user, login_request
from frontend.core.state import reset_chat_state
from frontend.core.ui import logo_data_uri, render_html


def render_login_page() -> None:
    uri = logo_data_uri()
    logo_html = (
        f"<div class='login-logo-wrap'><img src='{uri}' alt='Logo EMSI' /></div>"
        if uri
        else "<div style='font-size:44px;text-align:center;margin-bottom:10px'>🎓</div>"
    )

    with st.container(key="login_split_wrapper"):
        hero_col, form_col = st.columns([1.18, 0.92], gap="large", vertical_alignment="center")

        with hero_col:
            render_html(
                """
                <div class="login-hero-panel">
                    <div>
                        <div class="login-hero-badge">
                            EMSI    /    Espace universitaire
                        </div>
                        <h1 class="login-hero-title">
                            Vos études à l’EMSI, en questions.
                        </h1>
                        <p class="login-hero-desc">
                            Retrouvez les informations de l’école et gardez vos échanges à portée de main.
                        </p>

                        <div class="login-feature">
                            <div class="login-feature-icon">
                                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
                            </div>
                            <div>
                                <div class="login-feature-title">Choisir une formation</div>
                                <div class="login-feature-sub">Explorez les filières et les parcours d’ingénieur.</div>
                            </div>
                        </div>

                        <div class="login-feature">
                            <div class="login-feature-icon">
                                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
                            </div>
                            <div>
                                <div class="login-feature-title">Trouver un campus</div>
                                <div class="login-feature-sub">Consultez les implantations de l’école.</div>
                            </div>
                        </div>

                        <div class="login-feature">
                            <div class="login-feature-icon">
                                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
                            </div>
                            <div>
                                <div class="login-feature-title">Préparer votre candidature</div>
                                <div class="login-feature-sub">Renseignez-vous sur les conditions d’admission.</div>
                            </div>
                        </div>
                    </div>

                    
                </div>
                """
            )

        with form_col:
            with st.container(key="login_card"):
                st.markdown(
                    f"""
                    {logo_html}
                    <div style="text-align:center;margin:6px 0 22px">
                        <div style="font-size:22px;font-weight:800;color:#102319;letter-spacing:-0.02em">
                            Connexion à votre espace
                        </div>
                        <div style="font-size:13px;color:#62756a;margin-top:5px">
                            Étudiants, enseignants et administrateurs
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                with st.form("login_form", clear_on_submit=False):
                    identifier = st.text_input(
                        "Adresse e-mail",
                        placeholder="exemple@emsi.ma",
                    )
                    password = st.text_input(
                        "Mot de passe",
                        type="password",
                        placeholder="Saisissez votre mot de passe",
                    )
                    st.write("")
                    submitted = st.form_submit_button(
                        "Se connecter",
                        type="primary",
                        use_container_width=True,
                    )

                if st.session_state.get("login_error"):
                    st.error(st.session_state.login_error)

                if submitted:
                    if not identifier.strip() or not password:
                        st.warning(
                            "Veuillez renseigner votre identifiant et votre mot de passe."
                        )
                    else:
                        with st.spinner("Vérification de vos identifiants..."):
                            token, error = login_request(identifier.strip(), password)

                        if token:
                            st.session_state.token = token
                            user = load_current_user() or {
                                "username": identifier.strip(),
                                "role": "user",
                            }
                            st.session_state.user = user
                            st.session_state.login_error = None
                            st.session_state.auth_logged_out = False
                            reset_chat_state()
                            st.session_state.pending_redirect = (
                                "dashboard"
                                if normalize_role(user) == "admin"
                                else "assistant"
                            )
                            st.rerun()
                        else:
                            st.session_state.login_error = "Connexion impossible. Vérifiez vos identifiants ou réessayez plus tard."
                            st.rerun()

                st.markdown(
                    """
                    <div class="login-sec-note">
                        Utilisez les identifiants fournis par votre école.
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
