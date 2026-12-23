import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "mlops/datasets/evaluation_dataset.json"
REPORTS = ROOT / "reports/ct"


def validate_dataset(dataset):
    if not isinstance(dataset, list) or not dataset:
        raise ValueError("Dataset vide ou invalide.")

    required = {
        "id",
        "category",
        "question",
        "expected_answer",
        "expected_keywords",
        "expected_source",
        "answerable",
    }

    ids = set()

    for item in dataset:
        if not isinstance(item, dict):
            raise ValueError("Question invalide.")

        missing = required - set(item)

        if missing:
            raise ValueError(f"Champs manquants : {missing}")

        if item["id"] in ids:
            raise ValueError(f"ID duplique : {item['id']}")

        ids.add(item["id"])

        if not isinstance(item["question"], str):
            raise ValueError("Question invalide.")

        if not item["question"].strip():
            raise ValueError("Question vide.")

        if not isinstance(item["answerable"], bool):
            raise ValueError("Champ answerable invalide.")

        if not isinstance(item["expected_keywords"], list):
            raise ValueError("Mots-cles invalides.")

    return {
        "total_questions": len(dataset),
        "answerable_questions": sum(
            item["answerable"] for item in dataset
        ),
        "unanswerable_questions": sum(
            not item["answerable"] for item in dataset
        ),
    }


def main():
    dataset = json.loads(
        DATASET.read_text(encoding="utf-8")
    )

    metrics = validate_dataset(dataset)

    report = {
        "status": "passed",
        "mode": "ci_validation",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "dataset": "mlops/datasets/evaluation_dataset.json",
        "evaluation_framework": "ragas",
        "rag_evaluation_executed": False,
        "ragas_evaluation_executed": False,
        "top_k": 4,
        "evaluation_metrics": [
            "faithfulness",
            "answer_relevancy",
            "context_precision",
            "context_recall",
        ],
        **metrics,
    }

    REPORTS.mkdir(parents=True, exist_ok=True)

    path = REPORTS / "mlops_validation.json"

    path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))
    print("Validation MLOps CI/CT reussie.")


if __name__ == "__main__":
    main()
