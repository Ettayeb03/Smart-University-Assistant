import pytest

from backend.models.document import Document

pytestmark = pytest.mark.integration

FAKE_PDF = b"%PDF-1.4\n%fake\n"


def upload(client, headers, name="guide.txt", content="Contenu du guide EMSI".encode(), mime="text/plain"):
    return client.post("/documents/upload", headers=headers, files={"file": (name, content, mime)})


def test_upload_requires_admin(client, storage, student_headers):
    assert upload(client, {}).status_code == 401
    assert upload(client, student_headers).status_code == 403


def test_admin_uploads_txt_and_file_is_stored(client, storage, admin_headers, admin):
    response = upload(client, admin_headers)
    assert response.status_code == 201
    body = response.json()
    assert body["filename"] == "guide.txt"
    assert body["file_type"] == "txt"
    assert body["status"] == "pending"
    stored = list((storage / "storage" / "documents").glob("*.txt"))
    assert len(stored) == 1
    assert stored[0].name != "guide.txt"  # nom généré côté serveur


def test_upload_neutralises_path_traversal_in_filename(client, storage, admin_headers):
    response = upload(client, admin_headers, name="../../etc/passwd.txt")
    assert response.status_code == 201
    assert response.json()["filename"] == "passwd.txt"
    assert not (storage.parent / "etc").exists()


@pytest.mark.parametrize(
    "name, content, expected",
    [
        ("malware.exe", b"MZ", 400),  # extension interdite
        ("vide.txt", b"", 400),  # vide
        ("faux.pdf", b"ceci n'est pas un pdf", 400),  # signature PDF absente
        ("latin.txt", "é".encode("latin-1"), 400),  # TXT non UTF-8
    ],
)
def test_upload_rejects_invalid_files(client, storage, admin_headers, name, content, expected):
    assert upload(client, admin_headers, name=name, content=content).status_code == expected


def test_upload_accepts_pdf_signature(client, storage, admin_headers):
    assert upload(client, admin_headers, name="cours.pdf", content=FAKE_PDF, mime="application/pdf").status_code == 201


def test_upload_rejects_oversized_file(client, storage, admin_headers, monkeypatch):
    from backend.api import routes

    monkeypatch.setattr(routes, "MAX_FILE_SIZE", 10)
    assert upload(client, admin_headers, content=b"x" * 11).status_code == 413


def test_list_and_get_documents_require_login(client, storage, admin_headers, student_headers):
    doc_id = upload(client, admin_headers).json()["id"]
    assert client.get("/documents").status_code == 401
    listed = client.get("/documents", headers=student_headers)
    assert listed.status_code == 200 and len(listed.json()) == 1
    assert client.get(f"/documents/{doc_id}", headers=student_headers).status_code == 200
    assert client.get("/documents/9999", headers=student_headers).status_code == 404


def test_admin_updates_and_soft_deletes_document(client, storage, admin_headers, student_headers):
    doc_id = upload(client, admin_headers).json()["id"]
    assert client.patch(f"/admin/documents/{doc_id}", headers=student_headers, json={"title": "X"}).status_code == 403
    assert client.patch(f"/admin/documents/{doc_id}", headers=admin_headers, json={}).status_code == 400
    assert client.patch("/admin/documents/9999", headers=admin_headers, json={"title": "X"}).status_code == 404
    updated = client.patch(f"/admin/documents/{doc_id}", headers=admin_headers, json={"title": "Nouveau titre"})
    assert updated.status_code == 200 and updated.json()["title"] == "Nouveau titre"

    assert client.delete(f"/admin/documents/{doc_id}", headers=student_headers).status_code == 403
    assert client.delete(f"/admin/documents/{doc_id}", headers=admin_headers).status_code == 204
    assert client.delete(f"/admin/documents/{doc_id}", headers=admin_headers).status_code == 404
    assert client.get(f"/documents/{doc_id}", headers=student_headers).status_code == 404


def test_process_txt_document_extracts_text(client, storage, admin_headers, db_session):
    doc_id = upload(client, admin_headers, content="Les frais de scolarité sont publiés.".encode()).json()["id"]
    response = client.post(f"/documents/{doc_id}/process", headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["status"] == "processed"
    assert "frais de scolarité" in db_session.get(Document, doc_id).extracted_text


def test_process_errors(client, storage, admin_headers, student_headers, db_session):
    assert client.post("/documents/1/process", headers=student_headers).status_code == 403
    assert client.post("/documents/9999/process", headers=admin_headers).status_code == 404

    # fichier physique supprimé -> 404 et statut failed
    doc_id = upload(client, admin_headers).json()["id"]
    for path in (storage / "storage" / "documents").glob("*"):
        path.unlink()
    assert client.post(f"/documents/{doc_id}/process", headers=admin_headers).status_code == 404
    assert db_session.get(Document, doc_id).status == "failed"


def test_process_unreadable_pdf_returns_422(client, storage, admin_headers, db_session):
    doc_id = upload(client, admin_headers, name="casse.pdf", content=FAKE_PDF, mime="application/pdf").json()["id"]
    response = client.post(f"/documents/{doc_id}/process", headers=admin_headers)
    assert response.status_code == 422
    assert db_session.get(Document, doc_id).status == "failed"
