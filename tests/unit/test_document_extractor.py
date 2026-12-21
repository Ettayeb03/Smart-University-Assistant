import pymupdf
import pytest

from backend.services.document_extractor import DocumentExtractionError, extract_text_from_file


def make_pdf(path, text):
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    doc.save(str(path))
    doc.close()


def test_extract_txt_removes_bom_and_nul(tmp_path):
    f = tmp_path / "a.txt"
    f.write_bytes("\ufeffBonjour\x00 EMSI".encode())
    assert extract_text_from_file(f) == "Bonjour EMSI"


def test_extract_text_pdf_adds_page_markers(tmp_path):
    f = tmp_path / "a.pdf"
    make_pdf(f, "Le cycle ingénieur dure trois ans à l'EMSI.")
    text = extract_text_from_file(f)
    assert text.startswith("[Page 1]")
    assert "cycle" in text


def test_extract_errors(tmp_path):
    with pytest.raises(DocumentExtractionError, match="introuvable"):
        extract_text_from_file(tmp_path / "absent.txt")

    empty = tmp_path / "vide.txt"
    empty.write_text("   ")
    with pytest.raises(DocumentExtractionError, match="Aucun texte"):
        extract_text_from_file(empty)

    other = tmp_path / "a.docx"
    other.write_text("x")
    with pytest.raises(DocumentExtractionError, match="Format"):
        extract_text_from_file(other)

    broken = tmp_path / "casse.pdf"
    broken.write_bytes(b"%PDF-1.4 casse")
    with pytest.raises(DocumentExtractionError):
        extract_text_from_file(broken)
