from __future__ import annotations

from html import escape

import requests
import streamlit as st

from frontend.core.api import (
    api_request,
    get_documents,
    get_error_message,
    get_first,
    request_first_success,
)
from frontend.core.config import CHAT_TIMEOUT, MAX_DOCUMENT_SIZE_BYTES, MAX_DOCUMENT_SIZE_MB
from frontend.core.ui import (
    doc_status_badge_html,
    format_file_size,
    format_short_date,
    render_html,
    render_page_header,
)


def render_documents_page() -> None:
    render_page_header(
        "Administration",
        "Documents universitaires",
        "Importez, traitez et organisez les fichiers PDF et TXT de l’école.",
    )

    upload_col, guide_col = st.columns([1.3, 0.7], gap="large")

    with upload_col:
        with st.container(key="surface_card_doc_upload"):
            st.markdown("<div class='card-section-title'>Importer un nouveau document</div>", unsafe_allow_html=True)
            st.markdown(
                f"<div class='card-section-sub'>Formats autorisés : PDF, TXT · Limite : {MAX_DOCUMENT_SIZE_MB:.0f} Mo par fichier</div>",
                unsafe_allow_html=True,
            )
            uploaded = st.file_uploader(
                "Glissez-déposez un fichier ou parcourez votre poste",
                type=["pdf", "txt"],
                help="PDF ou TXT, jusqu'à 100 Mo par document.",
                max_upload_size=100,
            )

            if uploaded:
                size_mb = uploaded.size / (1024 * 1024)
                st.markdown(
                    f"<div class='stat-strip'><span class='stat-pill'>📄 <strong>{escape(uploaded.name)}</strong> · {size_mb:.2f} Mo</span></div>",
                    unsafe_allow_html=True,
                )
                if uploaded.size > MAX_DOCUMENT_SIZE_BYTES:
                    st.error(f"Ce fichier dépasse la limite de {MAX_DOCUMENT_SIZE_MB:.0f} Mo.")
                elif st.button("Téléverser le document", icon=":material/upload_file:", type="primary"):
                    try:
                        response = api_request(
                            "POST",
                            "/documents/upload",
                            files={
                                "file": (
                                    uploaded.name,
                                    uploaded.getvalue(),
                                    uploaded.type or "application/octet-stream",
                                )
                            },
                            timeout=CHAT_TIMEOUT,
                        )
                        if response.ok:
                            st.success("Document importé avec succès.")
                            st.rerun()
                        else:
                            st.error("Import impossible. Vérifiez le format et la taille du fichier.")
                    except requests.RequestException as exc:
                        st.error("Service indisponible. Réessayez dans un instant.")

    with guide_col:
        with st.container(key="surface_card_doc_guide"):
            st.markdown("<div class='card-section-title'>Cycle de traitement</div>", unsafe_allow_html=True)
            st.markdown("<div class='card-section-sub'>Du fichier à la consultation</div>", unsafe_allow_html=True)
            st.markdown(
                """
                <div class="pipeline-step">
                    <span class="pipeline-num">1</span>
                    <div>
                        <div class="pipeline-title">Importation sécurisée</div>
                        <div class="pipeline-desc">Choisissez un fichier PDF ou TXT de 100 Mo maximum.</div>
                    </div>
                </div>
                <div class="pipeline-step">
                    <span class="pipeline-num">2</span>
                    <div>
                        <div class="pipeline-title">Lecture et indexation</div>
                        <div class="pipeline-desc">Le texte est extrait, découpé et indexé pour la recherche de passages.</div>
                    </div>
                </div>
                <div class="pipeline-step">
                    <span class="pipeline-num muted">3</span>
                    <div>
                        <div class="pipeline-title">Recherche par l’assistant</div>
                        <div class="pipeline-desc">Les passages indexés peuvent appuyer les réponses du chatbot.</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.write("")
    docs = get_documents()
    processed_count = sum(
        1 for d in docs if str(get_first(d, "status", "processing_status", default="")).lower() == "processed"
    )
    pending_count = sum(
        1 for d in docs if str(get_first(d, "status", "processing_status", default="")).lower() == "pending"
    )

    with st.container(key="surface_card_doc_list"):
        st.markdown("<div class='card-section-title'>Inventaire documentaire</div>", unsafe_allow_html=True)
        st.markdown(
            f"""
            <div class="stat-strip" style="margin-top:8px">
                <span class="stat-pill">Total <strong>{len(docs)}</strong></span>
                <span class="stat-pill">Traités <strong>{processed_count}</strong></span>
                <span class="stat-pill">En attente <strong>{pending_count}</strong></span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        search_doc = st.text_input(
            "Rechercher un document",
            placeholder="Filtrer par nom de fichier ou titre...",
            key="search_documents",
        ).strip().casefold()

        filtered_docs = []
        for doc in docs:
            filename = str(get_first(doc, "filename", "file_name", "name", "title", default=""))
            title = str(get_first(doc, "title", default=""))
            if not search_doc or search_doc in f"{filename} {title}".casefold():
                filtered_docs.append(doc)

        if not filtered_docs:
            st.info(
                "Aucun document ne correspond à la recherche."
                if docs
                else "Aucun document pour le moment. Importez un premier fichier."
            )
            return

        rows_html = []
        for doc in filtered_docs:
            doc_id = get_first(doc, "id", "document_id", default="—")
            name = str(get_first(doc, "filename", "file_name", "name", "title", default="—"))
            file_type = str(get_first(doc, "file_type", default="—")).upper()
            size_str = format_file_size(get_first(doc, "file_size", default=None))
            status = str(get_first(doc, "status", "processing_status", default="—"))
            created = format_short_date(get_first(doc, "created_at", "uploaded_at", default=None))
            type_cls = "badge-orange" if file_type == "PDF" else "badge-blue"
            rows_html.append(
                f"<tr>"
                f"<td class='tbl-muted'>#{escape(str(doc_id))}</td>"
                f"<td class='tbl-name'>{escape(name)}</td>"
                f"<td><span class='badge {type_cls}'>{escape(file_type)}</span></td>"
                f"<td class='tbl-muted'>{escape(size_str)}</td>"
                f"<td>{doc_status_badge_html(status)}</td>"
                f"<td class='tbl-muted'>{escape(created)}</td>"
                f"</tr>"
            )

        render_html(
            f"""
            <div class="emsi-table-wrap">
                <table class="emsi-table">
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Nom du fichier</th>
                            <th>Format</th>
                            <th>Taille</th>
                            <th>Statut</th>
                            <th>Ajouté le</th>
                        </tr>
                    </thead>
                    <tbody>{''.join(rows_html)}</tbody>
                </table>
            </div>
            """
        )

    st.write("")
    with st.container(key="surface_card_doc_actions"):
        st.markdown("<div class='card-section-title'>Actions sur un document</div>", unsafe_allow_html=True)
        st.markdown("<div class='card-section-sub'>Choisissez un fichier pour en extraire le texte ou le retirer de la liste.</div>", unsafe_allow_html=True)

        doc_choices = {}
        for doc in filtered_docs:
            doc_id = get_first(doc, "id", "document_id")
            if doc_id is None:
                continue
            filename = get_first(doc, "filename", "file_name", "name", "title", default="Document sans nom")
            doc_choices[f"{filename} — ID #{doc_id}"] = doc

        if not doc_choices:
            return

        selected_label = st.selectbox(
            "Sélectionner un document",
            list(doc_choices.keys()),
            key="selected_doc_manage",
        )
        selected_doc = doc_choices[selected_label]
        selected_id = get_first(selected_doc, "id", "document_id")
        doc_name = get_first(selected_doc, "filename", "file_name", "title", "name", default="ce document")
        confirm_key = f"confirm_delete_doc_{selected_id}"

        col_process, col_delete = st.columns(2)
        with col_process:
            if st.button(
                "Traiter et indexer",
                icon=":material/text_snippet:",
                key=f"process_doc_{selected_id}",
                use_container_width=True,
            ):
                with st.spinner("Extraction et indexation en cours..."):
                    response, error = request_first_success(
                        [("POST", f"/documents/{selected_id}/process", None)],
                        timeout=CHAT_TIMEOUT,
                    )
                if response:
                    st.success(f"Document traité et indexé : « {doc_name} ».")
                    st.rerun()
                else:
                    st.error("Échec du traitement. Veuillez réessayer.")

        with col_delete:
            if st.button(
                "Supprimer le document",
                icon=":material/delete:",
                key=f"delete_doc_{selected_id}",
                use_container_width=True,
            ):
                st.session_state[confirm_key] = True

        if st.session_state.get(confirm_key, False):
            st.warning(f"Confirmer la suppression de « {doc_name} » ?")
            yes_col, no_col = st.columns(2)
            with yes_col:
                if st.button("Oui, supprimer", type="primary", key=f"confirm_yes_doc_{selected_id}", use_container_width=True):
                    response, error = request_first_success([("DELETE", f"/admin/documents/{selected_id}", None)])
                    if response:
                        st.session_state[confirm_key] = False
                        st.success("Document supprimé.")
                        st.rerun()
                    else:
                        st.error("La suppression a échoué. Veuillez réessayer.")
            with no_col:
                if st.button("Annuler", key=f"confirm_no_doc_{selected_id}", use_container_width=True):
                    st.session_state[confirm_key] = False
                    st.rerun()
