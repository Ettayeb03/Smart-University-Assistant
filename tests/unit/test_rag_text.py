import pytest

from backend.api.routes import is_default_conversation_title, make_conversation_title
from backend.services.rag.rag_service import CHUNK_OVERLAP, CHUNK_SIZE, RAGService


def test_split_text_empty_and_short():
    assert RAGService.split_text("") == []
    assert RAGService.split_text("   \n  ") == []
    assert RAGService.split_text("Un court texte.") == ["Un court texte."]


def test_split_text_overlaps_and_covers_everything():
    text = " ".join(f"mot{i}" for i in range(600))
    chunks = RAGService.split_text(text)
    assert len(chunks) > 1
    assert all(len(c) <= CHUNK_SIZE for c in chunks)
    # chevauchement : la fin d'un chunk réapparaît au début du suivant
    assert chunks[0][-(CHUNK_OVERLAP // 2):] in chunks[1]
    assert chunks[0].startswith("mot0") and chunks[-1].endswith("mot599")


@pytest.mark.parametrize(
    "question, expected",
    [
        ("Où se trouve le campus de Rabat ?", {"campus", "contact"}),
        ("Quel est votre téléphone ?", {"contact"}),
        ("Comment candidater ?", {"candidature", "contact"}),
        ("Quels modules au premier semestre ?", {"cursus", "formations", "formation"}),
        ("Y a-t-il une bourse ?", {"frais"}),
        ("Quelles filières ?", {"formations", "formation"}),
        ("Bonjour tout le monde", None),
    ],
)
def test_category_preferences(question, expected):
    assert RAGService._category_preferences(question) == expected


def test_conversation_title_helpers():
    assert make_conversation_title("  Bonjour   EMSI ") == "Bonjour EMSI"
    assert make_conversation_title("   ") == "Nouvelle conversation"
    long_title = make_conversation_title("mot " * 40)
    assert len(long_title) <= 64 and long_title.endswith("…")
    assert is_default_conversation_title("Nouvelle conversation")
    assert is_default_conversation_title(" NEW CONVERSATION ")
    assert not is_default_conversation_title("Autre")
    assert not is_default_conversation_title(None)
