from __future__ import annotations

from typing import Any

import requests
import streamlit as st

from frontend.core.config import API_URL, CHAT_TIMEOUT, REQUEST_TIMEOUT


def api_headers() -> dict[str, str]:
    headers = {"Accept": "application/json"}
    token = st.session_state.get("token")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def api_request(
    method: str,
    path: str,
    *,
    json: Any = None,
    data: Any = None,
    files: Any = None,
    timeout: int = REQUEST_TIMEOUT,
    authenticated: bool = True,
) -> requests.Response:
    headers = api_headers() if authenticated else {"Accept": "application/json"}
    return requests.request(
        method=method,
        url=f"{API_URL}{path}",
        headers=headers,
        json=json,
        data=data,
        files=files,
        timeout=timeout,
    )


def response_json(response: requests.Response) -> Any:
    try:
        return response.json()
    except ValueError:
        return {"detail": response.text or f"HTTP {response.status_code}"}


def get_error_message(response: requests.Response) -> str:
    body = response_json(response)
    if isinstance(body, dict):
        detail = body.get("detail") or body.get("message") or body.get("error")
        if isinstance(detail, list):
            return "; ".join(
                str(item.get("msg", item)) if isinstance(item, dict) else str(item)
                for item in detail
            )
        if detail:
            return str(detail)
    return f"Erreur HTTP {response.status_code}"


def get_first(data: Any, *keys: str, default: Any = None) -> Any:
    if not isinstance(data, dict):
        return default
    for key in keys:
        value = data.get(key)
        if value is not None:
            return value
    return default


def extract_list(payload: Any, *possible_keys: str) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        for key in possible_keys:
            value = payload.get(key)
            if isinstance(value, list):
                return [item for item in value if isinstance(item, dict)]
    return []


def safe_get(path: str) -> Any:
    try:
        response = api_request("GET", path)
        if response.ok:
            return response_json(response)
    except requests.RequestException:
        pass
    return None


def request_first_success(
    attempts: list[tuple[str, str, dict[str, Any] | None]],
    *,
    timeout: int = REQUEST_TIMEOUT,
) -> tuple[requests.Response | None, str]:
    last_message = "Aucune route API compatible n'a répondu."
    for method, path, payload in attempts:
        try:
            response = api_request(method, path, json=payload, timeout=timeout)
            if response.ok:
                return response, ""
            last_message = f"{method} {path} : {get_error_message(response)}"
        except requests.RequestException as exc:
            last_message = str(exc)
    return None, last_message


def normalize_role(user: dict[str, Any]) -> str:
    raw = str(get_first(user, "role", "user_role", "type", default="user")).lower()
    if "admin" in raw or "administrateur" in raw:
        return "admin"
    if "enseign" in raw or "teacher" in raw or "prof" in raw:
        return "enseignant"
    if "student" in raw or "etudiant" in raw or "étudiant" in raw:
        return "etudiant"
    return raw


def role_label(role: str) -> str:
    return {
        "admin": "Administrateur",
        "enseignant": "Enseignant",
        "etudiant": "Étudiant",
    }.get(role, "Utilisateur")


def display_name(user: dict[str, Any] | None) -> str:
    if not user:
        return "Utilisateur"
    full_name = get_first(user, "full_name", "name", "nom_complet")
    if full_name:
        return str(full_name)
    first = get_first(user, "first_name", "prenom", "prénom", default="")
    last = get_first(user, "last_name", "nom", default="")
    combined = f"{first} {last}".strip()
    return combined or str(get_first(user, "username", "email", default="Utilisateur"))


def user_initials(user: dict[str, Any] | None) -> str:
    parts = [part for part in display_name(user).split() if part]
    if not parts:
        return "U"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


# ------------------------------------------------------------
# Domaine : conversations, chat & administration
# ------------------------------------------------------------

def conversation_id(item: dict[str, Any]) -> Any:
    return get_first(item, "id", "conversation_id", "uuid")


def conversation_title(item: dict[str, Any]) -> str:
    return str(
        get_first(
            item,
            "title",
            "name",
            "subject",
            "first_message",
            default="Nouvelle conversation",
        )
    )


def fetch_conversations(force: bool = False) -> list[dict[str, Any]]:
    if not force and st.session_state.get("conversations_loaded", False):
        return st.session_state.conversations

    try:
        response = api_request("GET", "/chat/conversations", timeout=REQUEST_TIMEOUT)
        if response.ok:
            payload = response_json(response)
            st.session_state.conversations_error = None
        else:
            payload = None
            st.session_state.conversations_error = "Historique indisponible. Réessayez plus tard."
    except requests.RequestException:
        payload = None
        st.session_state.conversations_error = (
            "Impossible de charger l'historique. Réessayez plus tard."
        )

    conversations = extract_list(payload, "conversations", "items", "results", "data")
    st.session_state.conversations = conversations
    st.session_state.conversations_loaded = True
    return conversations


def create_conversation() -> Any:
    def try_create_conversation(payload) -> Any:
        try:
            response = api_request("POST", "/chat/conversations", json=payload)
            if not response.ok:
                return None
            body = response_json(response)
            if not isinstance(body, dict):
                return None
            nested = body.get("conversation")
            if isinstance(nested, dict):
                body = nested
            cid = conversation_id(body)
            if cid is None:
                return None
            st.session_state.active_conversation_id = cid
            st.session_state.messages = []
            st.session_state.chat_draft = ""
            fetch_conversations(force=True)
            return cid
        except requests.RequestException:
            return None

    for payload in ({"title": "Nouvelle conversation"}, {}):
        cid = try_create_conversation(payload)
        if cid is not None:
            return cid

    st.session_state.active_conversation_id = None
    st.session_state.messages = []
    return None


def load_messages(cid: Any) -> list[dict[str, Any]]:
    if cid is None:
        return []
    payload = safe_get(f"/chat/conversations/{cid}/messages")
    messages = extract_list(payload, "messages", "items", "results", "data")
    normalized: list[dict[str, Any]] = []
    for item in messages:
        role = str(get_first(item, "role", "sender", "message_role", default="assistant")).lower()
        content = get_first(item, "content", "message", "text", "answer", default="")
        if role in ("user", "human", "student", "etudiant", "étudiant", "enseignant"):
            role = "user"
        else:
            role = "assistant"
        normalized.append(
            {
                "role": role,
                "content": str(content),
                "sources": get_first(item, "sources", default=[]) or [],
            }
        )
    return normalized


def rename_conversation(cid: Any, title: str) -> bool:
    try:
        response = api_request("PATCH", f"/chat/conversations/{cid}", json={"title": title})
        return response.ok
    except requests.RequestException:
        return False


def delete_conversation(cid: Any) -> bool:
    try:
        response = api_request("DELETE", f"/chat/conversations/{cid}")
        return response.ok
    except requests.RequestException:
        return False


def send_chat_message(question: str) -> dict[str, Any]:
    cid = st.session_state.get("active_conversation_id")
    payload_variants = [
        {"question": question, "conversation_id": cid},
        {"message": question, "conversation_id": cid},
        {"query": question, "conversation_id": cid},
    ]
    last_error = "La route de discussion n'a pas renvoyé de réponse."
    for payload in payload_variants:
        body_payload = payload.copy()
        if body_payload.get("conversation_id") is None:
            body_payload.pop("conversation_id", None)
        try:
            response = api_request(
                "POST",
                "/chat/ask",
                json=body_payload,
                timeout=CHAT_TIMEOUT,
            )
            body = response_json(response)
            if response.ok and isinstance(body, dict):
                answer = get_first(body, "answer", "response", "message", "content", "text")
                if answer is not None:
                    return {
                        "answer": str(answer),
                        "sources": body.get("sources", []) or [],
                    }
                raise RuntimeError("Réponse indisponible.")
            last_error = get_error_message(response)
            if response.status_code not in (400, 422):
                break
        except requests.RequestException as exc:
            last_error = f"Impossible de contacter le chatbot : {exc}"
            break
    raise RuntimeError(last_error)


def get_admin_users() -> list[dict[str, Any]]:
    payload = safe_get("/admin/users")
    return extract_list(payload, "users", "items", "results", "data")


def get_admin_dashboard() -> dict[str, Any]:
    payload = safe_get("/admin/dashboard")
    return payload if isinstance(payload, dict) else {}


def get_documents() -> list[dict[str, Any]]:
    for endpoint in ("/documents", "/documents/", "/admin/documents"):
        payload = safe_get(endpoint)
        if payload is not None:
            docs = extract_list(payload, "documents", "items", "results", "data")
            if isinstance(payload, list) or docs:
                return docs
    return []
