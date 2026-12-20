"""Tests de RAGService.answer avec de faux composants (aucun modèle, Chroma ni Ollama)."""

import pytest
import requests

from backend.services.rag import rag_service as rag_module
from backend.services.rag.rag_service import RAGService


class FakeEmbeddings:
    def __init__(self):
        self.queries = []

    def encode_query(self, query):
        self.queries.append(query)
        return [0.0, 1.0]


class FakeStore:
    def __init__(self, results, count=3):
        self._results, self._count = results, count

    def count(self):
        return self._count

    def search(self, embedding, top_k):
        return self._results[:top_k]


class FakeHTTP:
    """Enregistre les appels à Ollama et renvoie des réponses scriptées."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, url, json, timeout):
        self.calls.append(json)
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item

        class Resp:
            def raise_for_status(self):
                pass

            def json(self_inner):
                return item

        return Resp()


def make_service(results, count=3):
    service = RAGService.__new__(RAGService)  # évite de charger le modèle d'embeddings
    service.embedding_service = FakeEmbeddings()
    service.vector_store = FakeStore(results, count)
    return service


def hit(text, category="campus", distance=0.3, url="https://emsi.ma/campus/"):
    return {
        "text": text,
        "distance": distance,
        "metadata": {"source": "Campus", "title": "Campus", "source_url": url, "category": category, "chunk_index": 0},
    }


def test_empty_question_raises():
    with pytest.raises(ValueError):
        make_service([]).answer("   ")


def test_no_indexed_documents():
    result = make_service([], count=0).answer("Où est le campus ?")
    assert "Aucun document" in result["answer"] and result["sources"] == []


def test_answer_uses_context_and_returns_deduplicated_sources(monkeypatch):
    http = FakeHTTP({"response": "  Le campus est à Casablanca.  "})
    monkeypatch.setattr(rag_module.requests, "post", http)
    service = make_service([hit("Campus de Casablanca."), hit("Autre passage.")])
    result = service.answer("Où se trouve le campus ?", top_k=2)
    assert result["answer"] == "Le campus est à Casablanca."
    assert len(result["sources"]) == 1  # même URL -> une seule source
    assert result["sources"][0]["distance"] == 0.3
    assert "Campus de Casablanca." in http.calls[0]["prompt"]


def test_weak_matches_are_filtered_out(monkeypatch):
    monkeypatch.setattr(rag_module.requests, "post", FakeHTTP())
    result = make_service([hit("Hors sujet", distance=0.95)]).answer("Où est le campus ?")
    assert "pas trouvé d'information pertinente" in result["answer"]


def test_category_preference_keeps_only_matching_documents(monkeypatch):
    http = FakeHTTP({"response": "OK"})
    monkeypatch.setattr(rag_module.requests, "post", http)
    results = [hit("Frais 44 100", category="frais", url="https://emsi.ma/frais/"), hit("Campus", category="campus")]
    result = make_service(results).answer("Quels sont les frais de scolarité ?")
    assert [s["url"] for s in result["sources"]] == ["https://emsi.ma/frais/"]


def test_formation_prefix_categories_match(monkeypatch):
    monkeypatch.setattr(rag_module.requests, "post", FakeHTTP({"response": "OK"}))
    result = make_service([hit("GC", category="formation_genie_civil", url="https://emsi.ma/gc/")]).answer(
        "Quelles filières proposez-vous ?"
    )
    assert result["sources"]


def test_empty_passages_are_reported(monkeypatch):
    monkeypatch.setattr(rag_module.requests, "post", FakeHTTP())
    assert "pas trouvé de texte" in make_service([hit("   ")]).answer("Où est le campus ?")["answer"]


def test_empty_model_answer_gets_fallback_message(monkeypatch):
    monkeypatch.setattr(rag_module.requests, "post", FakeHTTP({"response": "  "}))
    assert "n'a pas généré" in make_service([hit("Texte")]).answer("Où est le campus ?")["answer"]


def test_follow_up_is_rewritten_with_history(monkeypatch):
    http = FakeHTTP({"response": "Quels sont les frais de la filière génie civil ?"}, {"response": "Réponse finale"})
    monkeypatch.setattr(rag_module.requests, "post", http)
    service = make_service([hit("Texte", category="frais")])
    history = [{"role": "user", "content": "Parle-moi du génie civil"}, {"role": "assistant", "content": "Voici."}]
    result = service.answer("Et pour les frais ?", history=history)
    assert result["answer"] == "Réponse finale"
    assert service.embedding_service.queries == ["Quels sont les frais de la filière génie civil ?"]
    assert len(http.calls) == 2


def test_rewrite_failure_falls_back_to_original_question(monkeypatch):
    http = FakeHTTP(requests.ConnectionError("down"), {"response": "Réponse"})
    monkeypatch.setattr(rag_module.requests, "post", http)
    service = make_service([hit("Texte")])
    history = [{"role": "user", "content": "campus ?"}, "ignoré", {"role": "system", "content": "x"}]
    service.answer("Et pour ce document ?", history=history)
    assert service.embedding_service.queries == ["Et pour ce document ?"]


def test_generation_failure_propagates(monkeypatch):
    monkeypatch.setattr(rag_module.requests, "post", FakeHTTP(requests.ConnectionError("Ollama arrêté")))
    with pytest.raises(requests.ConnectionError):
        make_service([hit("Texte")]).answer("Où est le campus ?")
