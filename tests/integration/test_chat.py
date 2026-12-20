import pytest

from backend.api import routes
from backend.models.document import Document
from backend.models.message import Message

pytestmark = pytest.mark.integration

SOURCES = [{"source": "emsi.ma", "chunk_index": 0, "title": "Campus", "url": "https://emsi.ma/campus/"}]


class FakeRAG:
    """Remplace le moteur RAG (Chroma + Ollama) pour tester l'API seule."""

    def __init__(self):
        self.calls = []

    def answer(self, question, top_k, history):
        self.calls.append({"question": question, "top_k": top_k, "history": history})
        return {"answer": f"Réponse à : {question}", "sources": SOURCES}


@pytest.fixture()
def fake_rag(monkeypatch):
    rag = FakeRAG()
    monkeypatch.setattr(routes, "get_rag_service", lambda: rag)
    return rag


def ask(client, headers, question="Où se trouve le campus ?", **extra):
    return client.post("/chat/ask", headers=headers, json={"question": question, **extra})


def test_ask_requires_authentication(client):
    assert client.post("/chat/ask", json={"question": "Bonjour"}).status_code == 401


def test_ask_creates_conversation_and_persists_both_messages(client, fake_rag, student_headers, db_session):
    response = ask(client, student_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["answer"].startswith("Réponse à")
    assert body["sources"][0]["url"] == "https://emsi.ma/campus/"

    messages = client.get(f"/chat/conversations/{body['conversation_id']}/messages", headers=student_headers).json()
    assert [m["role"] for m in messages] == ["user", "assistant"]
    assert messages[1]["sources"] == SOURCES


def test_follow_up_question_receives_history(client, fake_rag, student_headers):
    first = ask(client, student_headers, "Quelles filières ?").json()
    ask(client, student_headers, "Et pour le campus ?", conversation_id=first["conversation_id"], top_k=2)
    assert fake_rag.calls[1]["top_k"] == 2
    assert [m["role"] for m in fake_rag.calls[1]["history"]] == ["user", "assistant"]


def test_blank_question_is_rejected(client, fake_rag, student_headers):
    assert ask(client, student_headers, question="   ").status_code == 422
    assert fake_rag.calls == []


def test_user_cannot_use_someone_elses_conversation(client, fake_rag, student_headers, db_session, other_student):
    from tests.conftest import auth_header

    conv_id = ask(client, auth_header(other_student)).json()["conversation_id"]
    assert ask(client, student_headers, conversation_id=conv_id).status_code == 404
    assert client.get(f"/chat/conversations/{conv_id}/messages", headers=student_headers).status_code == 404
    assert client.delete(f"/chat/conversations/{conv_id}", headers=student_headers).status_code == 404
    assert client.patch(
        f"/chat/conversations/{conv_id}", headers=student_headers, json={"title": "Volé"}
    ).status_code == 404


def test_rag_value_error_becomes_422_and_rolls_back_answer(client, monkeypatch, student_headers, db_session):
    class Broken:
        def answer(self, **_):
            raise ValueError("Question invalide.")

    monkeypatch.setattr(routes, "get_rag_service", lambda: Broken())
    response = ask(client, student_headers)
    assert response.status_code == 422
    assert db_session.query(Message).filter(Message.role == "assistant").count() == 0


def test_unexpected_rag_failure_returns_generic_500_without_leaking_details(client, monkeypatch, student_headers):
    class Broken:
        def answer(self, **_):
            raise RuntimeError("Ollama indisponible : secret-interne")

    monkeypatch.setattr(routes, "get_rag_service", lambda: Broken())
    response = ask(client, student_headers)
    assert response.status_code == 500
    assert "secret-interne" not in response.text


def test_conversation_crud(client, student_headers):
    created = client.post("/chat/conversations", headers=student_headers, json={"title": "  Ma conversation  "})
    assert created.status_code == 201
    conv_id = created.json()["id"]
    assert created.json()["title"] == "Ma conversation"

    assert client.post("/chat/conversations", headers=student_headers, json={"title": "   "}).json()[
        "title"
    ] == "Nouvelle conversation"

    renamed = client.patch(f"/chat/conversations/{conv_id}", headers=student_headers, json={"title": "Renommée"})
    assert renamed.json()["title"] == "Renommée"
    assert client.patch(
        f"/chat/conversations/{conv_id}", headers=student_headers, json={"title": "   "}
    ).status_code == 422

    assert len(client.get("/chat/conversations", headers=student_headers).json()) == 2
    assert client.delete(f"/chat/conversations/{conv_id}", headers=student_headers).status_code == 200
    assert client.delete(f"/chat/conversations/{conv_id}", headers=student_headers).status_code == 404


def test_default_titled_conversation_is_renamed_from_first_message(client, fake_rag, student_headers):
    conv_id = client.post("/chat/conversations", headers=student_headers, json={"title": "Nouvelle conversation"}).json()["id"]
    ask(client, student_headers, "Quels sont les frais de scolarité ?", conversation_id=conv_id)
    titles = [c["title"] for c in client.get("/chat/conversations", headers=student_headers).json()]
    assert "Quels sont les frais de scolarité ?" in titles


def test_list_conversations_renames_default_title_with_existing_messages(client, student_headers, db_session, student):
    from backend.models.conversation import Conversation

    conv = Conversation(user_id=student.id, title="Nouvelle conversation")
    db_session.add(conv)
    db_session.commit()
    db_session.add(Message(conversation_id=conv.id, role="user", content="Comment candidater à l'EMSI ?"))
    db_session.commit()
    titles = [c["title"] for c in client.get("/chat/conversations", headers=student_headers).json()]
    assert titles == ["Comment candidater à l'EMSI ?"]


def test_named_document_summary_uses_llm_and_returns_source(client, student_headers, db_session, admin, monkeypatch, storage):
    from backend.services import document_summary

    db_session.add(
        Document(
            title="guide", filename="guide.txt", file_type="txt", file_size=10, storage_path="x",
            extracted_text="[Page 1]\nL'EMSI propose six filières d'ingénieur.", status="processed", uploaded_by=admin.id,
        )
    )
    db_session.commit()

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"response": "- Six filières d'ingénieur."}

    captured = {}

    def fake_post(url, json, timeout):
        captured["prompt"] = json["prompt"]
        return FakeResponse()

    monkeypatch.setattr(document_summary.requests, "post", fake_post)
    response = ask(client, student_headers, "Fais un résumé de guide.txt")
    assert response.status_code == 200
    assert "Résumé de guide.txt" in response.json()["answer"]
    assert response.json()["sources"][0]["source"] == "guide.txt"
    assert "six filières" in captured["prompt"]


def test_named_document_summary_unknown_file(client, fake_rag, student_headers):
    response = ask(client, student_headers, "Résume inconnu.pdf")
    assert "Aucun fichier importé" in response.json()["answer"]
    assert fake_rag.calls == []
