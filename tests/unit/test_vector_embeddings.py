"""Couche vectorielle testée avec de faux modules `chromadb` et `sentence_transformers`."""

import sys
import types

import pytest


class FakeCollection:
    name = "emsi_documents"

    def __init__(self):
        self.upserted = None

    def upsert(self, **kwargs):
        self.upserted = kwargs

    def count(self):
        return 2

    def query(self, query_embeddings, n_results, include):
        self.n_results = n_results
        return {
            "documents": [["passage 1", "passage 2"]],
            "metadatas": [[{"category": "campus"}, {"category": "frais"}]],
            "distances": [[0.1, 0.4]],
        }


@pytest.fixture()
def store(monkeypatch, tmp_path):
    collection = FakeCollection()
    client = types.SimpleNamespace(get_or_create_collection=lambda **kw: collection)
    fake_chroma = types.SimpleNamespace(PersistentClient=lambda path: client)
    monkeypatch.setitem(sys.modules, "chromadb", fake_chroma)

    from backend.services.rag import vector_store

    monkeypatch.setattr(vector_store, "CHROMA_PATH", tmp_path / "chroma")
    return vector_store.VectorStore("test"), collection


def test_add_chunks_validates_lengths_and_defaults_metadata(store):
    vs, collection = store
    vs.add_chunks([], [], [])  # rien à faire
    assert collection.upserted is None
    with pytest.raises(ValueError):
        vs.add_chunks(["a", "b"], ["t"], [[0.1]])
    with pytest.raises(ValueError):
        vs.add_chunks(["a"], ["t"], [[0.1]], metadatas=[{}, {}])
    vs.add_chunks(["a"], ["t"], [[0.1]])
    assert collection.upserted["metadatas"] == [{}]


def test_search_returns_text_metadata_and_distance(store):
    vs, collection = store
    matches = vs.search([0.0, 1.0], top_k=5)
    assert matches[0] == {"text": "passage 1", "metadata": {"category": "campus"}, "distance": 0.1}
    assert collection.n_results == 2  # borné par le nombre de passages indexés
    assert vs.count() == 2
    with pytest.raises(ValueError):
        vs.search([0.0], top_k=0)


def test_embedding_service_normalises_and_handles_empty(monkeypatch):
    class FakeModel:
        def __init__(self, name):
            self.name = name

        def encode(self, texts, normalize_embeddings, convert_to_numpy):
            assert normalize_embeddings and convert_to_numpy
            return types.SimpleNamespace(tolist=lambda: [[float(len(t))] for t in texts])

    monkeypatch.setitem(sys.modules, "sentence_transformers", types.SimpleNamespace(SentenceTransformer=FakeModel))
    from backend.services.rag.embeddings import MODEL_NAME, EmbeddingService

    service = EmbeddingService()
    assert service.model.name == MODEL_NAME
    assert service.encode_texts([]) == []
    assert service.encode_query("abc") == [3.0]
