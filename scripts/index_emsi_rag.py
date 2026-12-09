"""Découpe et indexe le corpus EMSI dans la collection Chroma EMSI."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from urllib.parse import urlparse

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.services.rag.embeddings import EmbeddingService
from backend.services.rag.rag_service import RAGService
from backend.services.rag.vector_store import VectorStore

DATA_PATH = PROJECT_ROOT / "data" / "emsi" / "emsi_rag_documents.jsonl"
ALLOWED_HOSTS = {"emsi.ma", "www.emsi.ma"}


def load_documents(path: Path = DATA_PATH) -> list[dict]:
    if not path.is_file():
        raise FileNotFoundError(f"Corpus EMSI absent : {path}. Lancez scripts/scrape_emsi.py.")
    documents = []
    with path.open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            try:
                doc = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"JSONL invalide à la ligne {line_number}.") from exc
            text = str(doc.get("text", doc.get("content", ""))).strip()
            title = str(doc.get("title", "")).strip()
            url = str(doc.get("url", doc.get("source_url", ""))).strip()
            host = urlparse(url).hostname
            if not (text and title and host in ALLOWED_HOSTS and doc.get("collected_at")):
                raise ValueError(f"Document incomplet ou URL hors domaine à la ligne {line_number}.")
            doc.update({"text": text, "title": title, "url": url})
            doc.setdefault("document_id", f"emsi-line-{line_number}")
            documents.append(doc)
    if not documents:
        raise ValueError("Le corpus EMSI ne contient aucun document.")
    return documents


def build_chunks(documents: list[dict]) -> list[dict]:
    chunks = []
    for doc in documents:
        for index, text in enumerate(RAGService.split_text(doc["text"])):
            chunks.append({
                "id": f"emsi_{doc['document_id']}_chunk_{index}",
                "text": text,
                "metadata": {
                    "document_id": str(doc["document_id"]),
                    "source": doc["title"],
                    "title": doc["title"],
                    "source_url": doc["url"],
                    "category": doc.get("category", "unknown"),
                    "language": doc.get("language", "fr"),
                    "collected_at": doc["collected_at"],
                    "chunk_index": index,
                },
            })
    return chunks


def main() -> None:
    documents = load_documents()
    chunks = build_chunks(documents)
    if not chunks:
        raise ValueError("Aucun passage exploitable; index existant conservé.")

    texts = [item["text"] for item in chunks]
    embeddings = EmbeddingService().encode_texts(texts)
    vector_store = VectorStore()
    collection = vector_store.collection
    source_urls = sorted({doc["url"] for doc in documents})
    for url in source_urls:
        collection.delete(where={"source_url": url})
    vector_store.add_chunks(
        ids=[item["id"] for item in chunks],
        texts=texts,
        embeddings=embeddings,
        metadatas=[item["metadata"] for item in chunks],
    )
    print(f"Documents chargés : {len(documents)}")
    print(f"Passages EMSI indexés : {len(chunks)}")
    print(f"Collection : {collection.name} ({vector_store.count()} passages)")


if __name__ == "__main__":
    main()
