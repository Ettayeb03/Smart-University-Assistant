import pytest

from mlops.evaluate import (
    normalize,
    keyword_score,
    semantic_score,
    detect_refusal,
    mean,
)


def test_normalize():
    assert normalize("École, INGÉNIEURS !") == "ecole ingenieurs"


def test_keyword_score_complete():
    assert keyword_score(
        "EMSI Marrakech Casablanca",
        ["Marrakech", "Casablanca"]
    ) == 1.0


def test_keyword_score_partial():
    assert keyword_score(
        "EMSI Marrakech",
        ["Marrakech", "Casablanca"]
    ) == 0.5


def test_keyword_score_no_match():
    assert keyword_score(
        "EMSI Marrakech",
        ["Paris"]
    ) == 0.0


def test_keyword_score_empty():
    assert keyword_score("EMSI", []) == 0.0


def test_keyword_score_whole_word():
    assert keyword_score("formation", ["format"]) == 0.0


def test_detect_refusal_positive():
    assert detect_refusal(
        "Cette information n'est pas disponible."
    ) is True


def test_detect_refusal_negative():
    assert detect_refusal(
        "EMSI dispose de plusieurs campus."
    ) is False


def test_mean():
    assert mean([1, 2, 3]) == 2.0


def test_mean_empty():
    assert mean([]) == 0.0


class FakeEmbedding:
    def __init__(self, vectors):
        self.vectors = vectors

    def encode_texts(self, texts):
        return self.vectors


def test_semantic_similarity_identical():
    embedding = FakeEmbedding([[1, 0], [1, 0]])

    assert semantic_score(
        "EMSI", "EMSI", embedding
    ) == pytest.approx(1.0)


def test_semantic_similarity_different():
    embedding = FakeEmbedding([[1, 0], [0, 1]])

    assert semantic_score(
        "EMSI", "Paris", embedding
    ) == pytest.approx(0.0)


def test_semantic_similarity_zero_vector():
    embedding = FakeEmbedding([[0, 0], [1, 0]])

    assert semantic_score(
        "", "EMSI", embedding
    ) == 0.0
