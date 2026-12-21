import json
import subprocess
import sys
from pathlib import Path

import pytest

from mlops.validate_ci import validate_dataset

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def valid_question():
    return {
        "id": "Q001",
        "category": "campus",
        "question": "Ou se trouve EMSI ?",
        "expected_answer": "Marrakech",
        "expected_keywords": ["Marrakech"],
        "expected_source": "https://emsi.ma/",
        "answerable": True,
    }


def test_valid_dataset(valid_question):
    result = validate_dataset([valid_question])

    assert result["total_questions"] == 1
    assert result["answerable_questions"] == 1
    assert result["unanswerable_questions"] == 0


def test_empty_dataset():
    with pytest.raises(ValueError):
        validate_dataset([])


def test_invalid_dataset():
    with pytest.raises(ValueError):
        validate_dataset("invalid")


def test_missing_field(valid_question):
    del valid_question["question"]

    with pytest.raises(ValueError):
        validate_dataset([valid_question])


def test_duplicate_id(valid_question):
    with pytest.raises(ValueError):
        validate_dataset([
            valid_question,
            valid_question.copy(),
        ])


def test_empty_question(valid_question):
    valid_question["question"] = ""

    with pytest.raises(ValueError):
        validate_dataset([valid_question])


def test_invalid_answerable(valid_question):
    valid_question["answerable"] = "yes"

    with pytest.raises(ValueError):
        validate_dataset([valid_question])


def test_invalid_keywords(valid_question):
    valid_question["expected_keywords"] = "Marrakech"

    with pytest.raises(ValueError):
        validate_dataset([valid_question])


def test_unanswerable_question(valid_question):
    valid_question["answerable"] = False

    result = validate_dataset([valid_question])

    assert result["unanswerable_questions"] == 1
    assert result["answerable_questions"] == 0


def test_real_dataset():
    path = ROOT / "mlops/datasets/evaluation_dataset.json"

    dataset = json.loads(
        path.read_text(encoding="utf-8")
    )

    result = validate_dataset(dataset)

    assert result["total_questions"] == 50
    assert result["answerable_questions"] == 45
    assert result["unanswerable_questions"] == 5


def test_ci_without_external_dependencies():
    result = subprocess.run(
        [
            sys.executable,
            "-S",
            "mlops/evaluate.py",
            "--ci",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert result.returncode == 0, result.stderr
    assert "passed" in result.stdout
    assert '"rag_evaluation_executed": false' in result.stdout
