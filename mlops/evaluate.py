import os

import argparse
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

# Lightweight CI mode before importing ML dependencies.
if __name__ == "__main__" and "--ci" in sys.argv:
    from validate_ci import main as validate_ci_main

    validate_ci_main()
    sys.exit(0)


import math

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


DATASET = ROOT / "mlops/datasets/evaluation_dataset.json"
REPORTS = ROOT / "mlops/reports"

TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000")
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

    a = [float(x) for x in vectors[0]]
    b = [float(x) for x in vectors[1]]

    denominator = math.sqrt(sum(x*x for x in a))
    denominator *= math.sqrt(sum(x*x for x in b))

    if denominator == 0:
        return 0.0

    score = sum(x*y for x, y in zip(a, b)) / denominator

    return max(-1.0, min(1.0, score))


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
    return float(sum(values) / len(values)) if values else 0.0


def evaluate(top_k=4, limit=None):
    import mlflow
    import numpy as np
    import pandas as pd
    from backend.services.rag.rag_service import RAGService
    from backend.services.rag.embeddings import EmbeddingService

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

        from backend.services.rag import rag_service
        from backend.services.rag.embeddings import MODEL_NAME

        params = {
            "llm_model": rag_service.OLLAMA_MODEL,
            "embedding_model": MODEL_NAME,
            "vector_database": "ChromaDB",
            "requested_top_k": top_k,
            "effective_top_k": max(1, min(top_k, rag_service.MAX_TOP_K)),
            "max_top_k": rag_service.MAX_TOP_K,
            "max_cosine_distance": rag_service.MAX_COSINE_DISTANCE,
            "chunk_size": rag_service.CHUNK_SIZE,
            "chunk_overlap": rag_service.CHUNK_OVERLAP,
            "request_timeout": rag_service.REQUEST_TIMEOUT,
            "temperature": 0.1,
            "num_predict": 256,
            "num_ctx": 4096,
            "normalize_embeddings": True,
            "dataset_size": len(dataset),
            "indexed_chunks": rag.vector_store.count()
        }

        mlflow.log_params(params)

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

        from mlops.traceability import build_metadata

        metadata = build_metadata(
            run_id=run_id,
            dataset_path=DATASET,
            params=params,
            metrics=metrics,
        )

        metadata_path = REPORTS / f"metadata_{run_id}.json"

        metadata_path.write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        for path in [csv_path, json_path, metrics_path, metadata_path]:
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
