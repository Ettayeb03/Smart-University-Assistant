import json

import pytest

from scripts.index_emsi_rag import build_chunks, load_documents

VALID = {
    "document_id": "d1",
    "title": "Campus",
    "category": "campus",
    "text": "Texte du campus. " * 100,
    "url": "https://emsi.ma/campus/",
    "collected_at": "2026-12-04",
}


def write(path, rows):
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")


def test_load_documents_valid(tmp_path):
    f = tmp_path / "c.jsonl"
    write(f, [VALID])
    docs = load_documents(f)
    assert docs[0]["title"] == "Campus"


def test_load_documents_rejects_foreign_domain(tmp_path):
    f = tmp_path / "c.jsonl"
    write(f, [{**VALID, "url": "https://evil.example.com/"}])
    with pytest.raises(ValueError, match="hors domaine"):
        load_documents(f)


def test_load_documents_rejects_lookalike_domain(tmp_path):
    f = tmp_path / "c.jsonl"
    write(f, [{**VALID, "url": "https://emsi.ma.evil.com/"}])
    with pytest.raises(ValueError):
        load_documents(f)


def test_load_documents_rejects_missing_date_bad_json_missing_and_empty(tmp_path):
    f = tmp_path / "c.jsonl"
    bad = {k: v for k, v in VALID.items() if k != "collected_at"}
    write(f, [bad])
    with pytest.raises(ValueError):
        load_documents(f)
    f.write_text("{pas du json}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="JSONL invalide"):
        load_documents(f)
    f.write_text("\n\n", encoding="utf-8")
    with pytest.raises(ValueError, match="aucun document"):
        load_documents(f)
    with pytest.raises(FileNotFoundError):
        load_documents(tmp_path / "absent.jsonl")


def test_build_chunks_carries_metadata():
    chunks = build_chunks([VALID])
    assert len(chunks) > 1
    assert chunks[0]["id"] == "emsi_d1_chunk_0"
    assert chunks[0]["metadata"]["category"] == "campus"
    assert chunks[1]["metadata"]["chunk_index"] == 1


def test_committed_corpus_is_valid():
    """Le corpus versionné dans data/ doit toujours passer la validation."""
    docs = load_documents()
    assert len(docs) >= 6
    assert {"presentation", "campus", "contact", "cursus", "frais"} <= {d["category"] for d in docs}
