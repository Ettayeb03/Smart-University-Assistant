
import argparse
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

import mlflow
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.services.rag.rag_service import RAGService
from backend.services.rag.embeddings import EmbeddingService

DATASET = ROOT / "mlops/datasets/evaluation_dataset.json"
REPORTS = ROOT / "mlops/reports"

TRACKING_URI = "http://127.0.0.1:5000"
EXPERIMENT = "Smart-University-Assistant-RAG"


def normalize(text):
    text = unicodedata.normalize("NFKD", str(text).lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(re.findall(r"\w+", text))


def keyword_score(answer, keywords):
    if not keywords:
        return 0.0

    answer = normalize(answer)

    matches = [
        f" {normalize(word)} " in f" {answer} "
        for word in keywords
    ]

    return sum(matches) / len(keywords)


def semantic_score(answer, expected, embedding):
    vectors = embedding.encode_texts([answer, expected])

    a = np.asarray(vectors[0], dtype=float)
    b = np.asarray(vectors[1], dtype=float)

    denominator = np.linalg.norm(a) * np.linalg.norm(b)

    if denominator == 0:
        return 0.0

    score = np.dot(a, b) / denominator

    return float(np.clip(score, -1, 1))

def detect_refusal(answer):
    answer = normalize(answer)

    patterns = [
        "pas disponible",
        "pas trouve",
        "aucune information",
        "pas d information",
        "ne dispose pas",
        "pas mentionne",
        "ne permettent pas",
        "information absente",
        "je ne peux pas",
        "pas indique",
        "ne contient pas",
        "ne fournit pas",
        "pas precise",
        "ne sont pas fournies",
        "ne sont pas disponibles",
        "pas couvert",
        "pas explicitement mentionne"
    ]

    return any(pattern in answer for pattern in patterns)


def mean(values):
    return float(np.mean(values)) if values else 0.0


def evaluate(top_k=4, limit=None):
    REPORTS.mkdir(parents=True, exist_ok=True)

    with DATASET.open(encoding="utf-8") as file:
        dataset = json.load(file)

    if limit:
        dataset = dataset[:limit]

    if not dataset:
        raise ValueError("Dataset vide.")

    mlflow.set_tracking_uri(TRACKING_URI)
    mlflow.set_experiment(EXPERIMENT)

    rag = RAGService()
    embedding = EmbeddingService()

    if rag.vector_store.count() == 0:
        raise RuntimeError("Corpus non indexe.")

    results = []

    with mlflow.start_run(run_name=f"RAG-top-k-{top_k}") as run:

        mlflow.log_params({
            "llm_model": "qwen2.5:3b",
            "embedding_model": "paraphrase-multilingual-MiniLM-L12-v2",
            "vector_database": "ChromaDB",
            "requested_top_k": top_k,
            "dataset_size": len(dataset),
            "indexed_chunks": rag.vector_store.count()
        })

        mlflow.log_artifact(str(DATASET), "datasets")

        for index, item in enumerate(dataset, 1):

            print(
                f"\n[{index}/{len(dataset)}] "
                f"{item['question']}",
                flush=True
            )

            start = time.perf_counter()
            error = ""

            try:
                response = rag.answer(
                    item["question"],
                    top_k=top_k
                )

                latency = time.perf_counter() - start

                answer = response["answer"]
                sources = response.get("sources", [])

                urls = [
                    str(source.get("url", "")).rstrip("/")
                    for source in sources
                ]

                refused = detect_refusal(answer)

                if item["answerable"]:
                    keywords = keyword_score(
                        answer,
                        item["expected_keywords"]
                    )

                    similarity = semantic_score(
                        answer,
                        item["expected_answer"],
                        embedding
                    )

                    source_correct = int(
                        item["expected_source"].rstrip("/")
                        in urls
                    )

                    refusal_correct = None

                else:
                    keywords = None
                    similarity = None
                    source_correct = None
                    refusal_correct = int(refused)

            except Exception as exc:
                latency = time.perf_counter() - start
                answer = ""
                urls = []
                refused = False
                error = str(exc)

                keywords = 0 if item["answerable"] else None
                similarity = 0 if item["answerable"] else None
                source_correct = 0 if item["answerable"] else None
                refusal_correct = None if item["answerable"] else 0

            results.append({
                "id": item["id"],
                "category": item["category"],
                "question": item["question"],
                "expected_answer": item["expected_answer"],
                "generated_answer": answer,
                "answerable": item["answerable"],
                "keyword_score": keywords,
                "semantic_similarity": similarity,
                "source_correct": source_correct,
                "refusal_detected": refused,
                "refusal_correct": refusal_correct,
                "latency_seconds": round(latency, 4),
                "sources": urls,
                "error": error
            })

            print(f"Reponse : {answer}")
            print(f"Latence : {latency:.2f}s")

            if error:
                print(f"Erreur : {error}")

        answerable = [
            r for r in results if r["answerable"]
        ]

        unanswerable = [
            r for r in results if not r["answerable"]
        ]

        latencies = [
            r["latency_seconds"] for r in results
        ]

        metrics = {
            "total_questions": len(results),
            "average_latency": mean(latencies),
            "p95_latency": float(np.percentile(latencies, 95)),
            "error_rate": mean([
                bool(r["error"]) for r in results
            ])
        }

        if answerable:
            metrics.update({
                "keyword_accuracy": mean([
                    r["keyword_score"] for r in answerable
                ]),
                "semantic_similarity": mean([
                    r["semantic_similarity"] for r in answerable
                ]),
                "source_accuracy": mean([
                    r["source_correct"] for r in answerable
                ])
            })

        if unanswerable:
            metrics["refusal_accuracy"] = mean([
                r["refusal_correct"] for r in unanswerable
            ])

        mlflow.log_metrics(metrics)

        run_id = run.info.run_id

        csv_path = REPORTS / f"results_{run_id}.csv"
        json_path = REPORTS / f"results_{run_id}.json"
        metrics_path = REPORTS / f"metrics_{run_id}.json"

        pd.DataFrame(results).to_csv(
            csv_path,
            index=False,
            encoding="utf-8-sig"
        )

        json_path.write_text(
            json.dumps(results, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

        metrics_path.write_text(
            json.dumps(metrics, indent=2),
            encoding="utf-8"
        )

        for path in [csv_path, json_path, metrics_path]:
            mlflow.log_artifact(str(path), "evaluation")

        print("\n========== RESULTATS ==========")

        for name, value in metrics.items():
            print(f"{name}: {value:.4f}")

        print(f"\nMLflow Run ID : {run_id}")
        print(f"Rapports : {REPORTS}")
        print("Evaluation terminee.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--top-k",
        type=int,
        choices=[1, 2, 3, 4],
        default=4
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None
    )

    args = parser.parse_args()

    evaluate(
        top_k=args.top_k,
        limit=args.limit
    )
