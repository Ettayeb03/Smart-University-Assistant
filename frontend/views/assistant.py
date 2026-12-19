from __future__ import annotations

from html import escape
from typing import Any

import streamlit as st

from frontend.core.api import (
    conversation_id,
    conversation_title,
    create_conversation,
    delete_conversation,
    fetch_conversations,
    load_messages,
    rename_conversation,
    send_chat_message,
)


def _render_sources(sources: list[dict[str, Any]]) -> None:
    chips = []
    for source in sources or []:
        url = source.get("url")
        title = source.get("title") or source.get("source") or "Source EMSI"
        if url:
            chips.append(
                f"<a class='source-chip' href='{escape(str(url))}' "
                f"target='_blank' rel='noopener noreferrer'>↗ {escape(str(title))}</a>"
            )
    if chips:
        st.markdown(f"<div class='source-row'>{''.join(chips)}</div>", unsafe_allow_html=True)


@st.dialog("Renommer la conversation")
def _edit_history_title(cid: Any, title: str) -> None:
    with st.form(f"history_title_{cid}"):
        value = st.text_input("Nouveau titre", value=title, max_chars=200)
        if st.form_submit_button("Enregistrer", type="primary", use_container_width=True):
            if not value.strip():
                st.warning("Saisissez un titre.")
            elif rename_conversation(cid, value.strip()):
                fetch_conversations(force=True)
                st.rerun()
            else:
                st.error("Le titre n’a pas pu être enregistré.")


@st.dialog("Supprimer la conversation")
def _confirm_history_delete(cid: Any, title: str) -> None:
    st.write(f"Supprimer « {title} » et tous ses messages ? Cette action est irréversible.")
    col_ok, col_cancel = st.columns(2)
    with col_ok:
        if st.button("Confirmer", type="primary", use_container_width=True):
            if not delete_conversation(cid):
                st.error("La suppression a échoué.")
                return
            if str(cid) == str(st.session_state.active_conversation_id):
                st.session_state.active_conversation_id = None
                st.session_state.messages = []
                st.session_state.chat_draft = ""
            fetch_conversations(force=True)
            st.rerun()
    with col_cancel:
        if st.button("Annuler", use_container_width=True):
            st.rerun()


def _render_history_panel() -> None:
    conversations = fetch_conversations()
    with st.container(key="chat_history_panel"):
        if st.button(
            "Nouvelle conversation",
            key="chat_history_new_conversation",
            icon=":material/add_comment:",
            type="primary",
            use_container_width=True,
        ):
            create_conversation()
            st.session_state.messages = []
            st.session_state.chat_draft = ""
            st.rerun()

        st.markdown(
            f"""
            <div class="history-title-bar">
                <span class="history-heading">Historique</span>
                <span class="history-count">{len(conversations)}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        search_col, refresh_col = st.columns([4, 1], gap="small", vertical_alignment="center")
        with search_col:
            query = st.text_input(
                "Filtrer",
                placeholder="Rechercher un échange...",
                label_visibility="collapsed",
                key="history_search_filter",
            ).strip().casefold()
        with refresh_col:
            if st.button(
                "↻",
                key="refresh_chat_history_panel",
                help="Actualiser l'historique",
                use_container_width=True,
            ):
                fetch_conversations(force=True)
                st.rerun()

        if st.session_state.get("conversations_error"):
            st.warning(st.session_state.conversations_error)
            return

        filtered = [
            item
            for item in conversations
            if not query or query in conversation_title(item).casefold()
        ]

        if not filtered:
            st.caption(
                "Aucun échange trouvé." if conversations else "Vos conversations apparaîtront ici."
            )
            return

        for item in filtered:
            cid = conversation_id(item)
            if cid is None:
                continue

            title = conversation_title(item)
            is_active = str(cid) == str(st.session_state.active_conversation_id)
            entry_col, menu_col = st.columns([4.6, 1], gap="small", vertical_alignment="center")

            with entry_col:
                short_title = title if len(title) <= 29 else title[:26] + "…"
                if st.button(
                    short_title,
                    key=f"assistant_page_history_{cid}",
                    use_container_width=True,
                    type="primary" if is_active else "secondary",
                    help=title,
                ):
                    st.session_state.active_conversation_id = cid
                    st.session_state.messages = load_messages(cid)
                    st.session_state.chat_draft = ""
                    st.rerun()

            with menu_col:
                with st.popover("⋯", help=f"Options pour {title}"):
                    if st.button("Renommer", key=f"history_edit_{cid}", use_container_width=True):
                        _edit_history_title(cid, title)
                    if st.button("Supprimer", key=f"history_delete_{cid}", use_container_width=True):
                        _confirm_history_delete(cid, title)


def _render_conversation() -> None:
    active_cid = st.session_state.get("active_conversation_id")
    messages = st.session_state.get("messages", [])

    if active_cid is not None or messages:
        convs = st.session_state.get("conversations", [])
        active_title = next(
            (conversation_title(c) for c in convs if str(conversation_id(c)) == str(active_cid)),
            "Conversation en cours",
        )
        st.markdown(
            f"""
            <div class="chat-topbar">
                <div class="chat-topbar-title">{escape(active_title)}</div>
                <div style="display:flex;gap:6px;flex-shrink:0">
                    <span class="badge badge-green">{len(messages)} message(s)</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            """
            <div class="chat-welcome-card">
                <div class="chat-welcome-badge">ORIENTATION   /   EMSI</div>
                <div class="chat-welcome-title">Comment puis-je vous aider ?</div>
                <div class="chat-welcome-sub">
                    Posez vos questions sur les formations d’ingénieur, les campus,
                    le cursus ou les modalités de candidature. Les réponses s’appuient sur
                    les pages officielles de l’école.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        suggestions = [
            ("Formations", "Quelles formations d’ingénieur propose l’EMSI ?"),
            ("Campus", "Dans quelles villes se trouvent les campus EMSI ?"),
            ("Admission", "Comment candidater à l’EMSI ?"),
        ]
        cols = st.columns(3, gap="medium")
        for col, (category, prompt) in zip(cols, suggestions):
            with col:
                with st.container(key=f"surface_card_prompt_{category.lower()}"):
                    st.markdown(f"<div class='prompt-cat'>{escape(category)}</div>", unsafe_allow_html=True)
                    if st.button(prompt, key=f"prompt_{category.lower()}", use_container_width=True):
                        st.session_state.chat_draft = prompt
                        st.rerun()
        st.write("")

    for message in messages:
        with st.chat_message(message.get("role", "assistant")):
            st.markdown(message.get("content", ""))
            _render_sources(message.get("sources", []))

    question = st.chat_input("Posez votre question sur l'EMSI...")
    draft = st.session_state.get("chat_draft", "")
    if draft and not question:
        question = draft
        st.session_state.chat_draft = ""

    if not question or not question.strip():
        return

    question = question.strip()
    if st.session_state.get("active_conversation_id") is None:
        create_conversation()

    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        result: dict[str, Any] = {"sources": []}
        with st.spinner("Recherche dans les ressources de l’école…"):
            try:
                result = send_chat_message(question)
                answer = result["answer"]
            except RuntimeError:
                answer = "La réponse est indisponible pour le moment. Réessayez dans un instant."

        st.markdown(answer)
        _render_sources(result.get("sources", []))

    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": answer,
            "sources": result.get("sources", []),
        }
    )
    fetch_conversations(force=True)
    st.rerun()


def render_assistant_page() -> None:
    history_col, chat_col = st.columns([1.08, 2.92], gap="large")
    with history_col:
        _render_history_panel()
    with chat_col:
        _render_conversation()
