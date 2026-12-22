from __future__ import annotations

import hashlib
from pathlib import Path

from backend.services.document_extractor import extract_text_from_file
from backend.services.rag.rag_service import RAGService


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DOCUMENTS_DIR = PROJECT_ROOT / "storage" / "documents"
BOOTSTRAP_ID_BASE = 1_000_000_000


def main() -> None:
    if not DOCUMENTS_DIR.is_dir():
        raise SystemExit(f"Dossier introuvable : {DOCUMENTS_DIR}")

    files = sorted(
        p for p in DOCUMENTS_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in {".pdf", ".txt"}
    )

    if not files:
        raise SystemExit("Aucun document PDF ou TXT à indexer.")

    # Dédupliquer les fichiers ayant exactement le même contenu.
    unique_files = []
    seen_hashes = set()

    for path in files:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()

        if digest in seen_hashes:
            print(f"[DOUBLON IGNORÉ] {path.name}")
            continue

        seen_hashes.add(digest)
        unique_files.append(path)

    print(f"Fichiers trouvés : {len(files)}")
    print(f"Fichiers uniques : {len(unique_files)}")

    # Les identifiants de cette plage sont réservés à l'indexation
    # du corpus initial hors enregistrement PostgreSQL.
    rag = RAGService()

    for path in unique_files:
        print(f"\n[EXTRACTION] {path.name}")

        text = extract_text_from_file(path).strip()

        if not text:
            raise RuntimeError(
                f"Aucun texte exploitable dans {path.name}"
            )

        # Identifiant stable basé sur le nom du fichier.
        # Une réexécution réindexe le document au même emplacement.
        name_hash = hashlib.sha256(
            path.name.lower().encode("utf-8")
        ).hexdigest()

        document_id = BOOTSTRAP_ID_BASE + int(name_hash[:7], 16)

        chunks = rag.index_document(
            document_id=document_id,
            filename=path.name,
            text=text,
        )

        print(f"Caractères extraits : {len(text)}")
        print(f"Chunks indexés : {chunks}")
        print(f"Identifiant RAG : {document_id}")

    total = rag.vector_store.count()

    print("\n========== RÉSULTAT ==========")
    print("Collection : emsi_documents")
    print(f"Nombre total de chunks : {total}")

    if total <= 0:
        raise RuntimeError("La collection RAG est toujours vide.")

    print("Initialisation du corpus terminée avec succès.")


if __name__ == "__main__":
    main()
