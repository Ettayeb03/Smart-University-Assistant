import argparse
import hashlib
import subprocess
import re
import unicodedata
from importlib.metadata import version
import asyncio
import json
import math
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ragas import SingleTurnSample
from ragas.metrics import (
    Faithfulness,
    ResponseRelevancy,
    LLMContextPrecisionWithReference,
    LLMContextRecall,
)
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper
from langchain_ollama import ChatOllama
from langchain_huggingface import HuggingFaceEmbeddings
from backend.services.rag.rag_service import RAGService
import pandas as pd

DATASET = ROOT / "mlops/datasets/evaluation_dataset.json"
REPORTS = ROOT / "mlops/reports/ragas"

JUDGE_MODEL = os.getenv("RAGAS_JUDGE_MODEL", "qwen2.5:7b")
OLLAMA_BASE_URL = os.getenv(
    "RAGAS_OLLAMA_BASE_URL",
    "http://127.0.0.1:11434"
)
EMBEDDING_MODEL = (
    "sentence-transformers/"
    "paraphrase-multilingual-MiniLM-L12-v2"
)


from mlops.ragas_utils import detect_refusal


def get_git_commit():
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            text=True,
        ).strip()
    except Exception:
        return None


async def evaluate(top_k=4, limit=None, outside_only=False):

    REPORTS.mkdir(parents=True, exist_ok=True)

    dataset = json.loads(
        DATASET.read_text(encoding="utf-8-sig")
    )

    if outside_only:
        dataset = [item for item in dataset if not item['answerable']]

    if limit is not None:
        dataset = dataset[:limit]

    if not dataset:
        raise ValueError("Dataset vide.")

    rag = RAGService()

    if rag.vector_store.count() == 0:
        raise RuntimeError("Aucun document indexe.")

    llm = LangchainLLMWrapper(
        ChatOllama(
            model=JUDGE_MODEL,
            base_url=OLLAMA_BASE_URL,
            temperature=0,
            num_ctx=8192,
        )
    )

    embeddings = LangchainEmbeddingsWrapper(
        HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL,
            encode_kwargs={"normalize_embeddings": True},
        )
    )

    metrics = {
        "faithfulness": Faithfulness(llm=llm),
        "answer_relevancy": ResponseRelevancy(
            llm=llm,
            embeddings=embeddings,
        ),
        "context_precision": LLMContextPrecisionWithReference(
            llm=llm
        ),
        "context_recall": LLMContextRecall(llm=llm),
    }

    results = []

    run_id = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    checkpoint = REPORTS / (
        f"ragas_top_k_{top_k}_{run_id}_checkpoint.json"
    )
    started = time.perf_counter()

    for index, item in enumerate(dataset, 1):

        print(f"\n[{index}/{len(dataset)}] {item['id']}")
        print(item["question"])

        row = {
            "id": item["id"],
            "category": item["category"],
            "question": item["question"],
            "reference": item["expected_answer"],
            "answerable": item["answerable"],
            "top_k": top_k,
            "response": "",
            "retrieved_contexts": [],
            "sources": [],
            "latency_seconds": None,
            "errors": {},
            "refusal_detected": None,
            "evaluation_seconds": None,
        }

        for name in metrics:
            row[name] = None

        try:
            start = time.perf_counter()

            response = rag.answer(
                item["question"],
                top_k=top_k,
                include_contexts=True,
            )

            row["latency_seconds"] = (
                time.perf_counter() - start
            )

            row["response"] = response["answer"]
            row["retrieved_contexts"] = response[
                "retrieved_contexts"
            ]
            row["sources"] = response.get("sources", [])

            print("Reponse :", row["response"])
            print("Contextes :", len(row["retrieved_contexts"]))

            evaluation_start = time.perf_counter()

            row["refusal_detected"] = detect_refusal(
                row["response"]
            )

            if not item["answerable"]:
                print(
                    "Refusal detected:",
                    row["refusal_detected"]
                )

            elif not row["retrieved_contexts"]:
                print("Aucun contexte : metriques non calculees.")

            else:
                sample = SingleTurnSample(
                    user_input=item["question"],
                    response=row["response"],
                    retrieved_contexts=row["retrieved_contexts"],
                    reference=item["expected_answer"],
                )

                for name, metric in metrics.items():
                    try:
                        score = float(
                            await metric.single_turn_ascore(sample)
                        )

                        if math.isfinite(score):
                            row[name] = score
                            print(f"{name}: {score:.4f}")
                        else:
                            row["errors"][name] = "Non-finite score"

                    except Exception as exc:
                        row["errors"][name] = str(exc)
                        print(f"{name}: ERREUR - {exc}")

            row["evaluation_seconds"] = (
                time.perf_counter() - evaluation_start
            )

        except Exception as exc:
            row["errors"]["rag"] = str(exc)
            print("Erreur RAG :", exc)

        results.append(row)

        checkpoint_tmp = checkpoint.with_suffix(".tmp")
        checkpoint_tmp.write_text(
            json.dumps(
                results, ensure_ascii=False, indent=2
            ),
            encoding="utf-8",
        )
        checkpoint_tmp.replace(checkpoint)

    outside = [
        r for r in results if not r["answerable"]
    ]

    valid_outside = [
        r for r in outside
        if r["refusal_detected"] is not None
    ]

    refusal_count = sum(
        r["refusal_detected"] is True
        for r in valid_outside
    )

    summary = {
        "git_commit": get_git_commit(),
        "git_dirty": bool(subprocess.check_output(
            ["git", "status", "--porcelain"],
            cwd=ROOT,
            text=True,
        ).strip()),
        "dataset_sha256": hashlib.sha256(
            DATASET.read_bytes()
        ).hexdigest(),
        "package_versions": {
            p: version(p)
            for p in [
                "ragas",
                "langchain-ollama",
                "langchain-huggingface",
                "sentence-transformers",
                "chromadb",
                "pandas",
                "requests",
            ]
        },
        "refusal_evaluation": {
            "method": "heuristic_manual_review_required",
            "total": len(outside),
            "evaluated": len(valid_outside),
            "refusals_detected": refusal_count,
            "refusal_rate": (
                refusal_count / len(valid_outside)
                if valid_outside else None
            ),
        },
        "top_k": top_k,
        "outside_only": outside_only,
        "judge_model": JUDGE_MODEL,
        "embedding_model": EMBEDDING_MODEL,
        "total_questions": len(results),
        "answerable_questions": sum(
            r["answerable"] for r in results
        ),
        "unanswerable_questions": sum(
            not r["answerable"] for r in results
        ),
        "questions_with_errors": sum(
            bool(r["errors"]) for r in results
        ),
        "answerable_without_context": sum(
            r["answerable"] and not r["retrieved_contexts"]
            for r in results
        ),
        "duration_seconds": time.perf_counter() - started,
        "metrics": {},
    }

    for name in metrics:
        values = [
            r[name] for r in results
            if r[name] is not None
        ]

        summary["metrics"][name] = {
            "mean": sum(values) / len(values) if values else None,
            "valid_scores": len(values),
            "coverage": (
                len(values) / summary["answerable_questions"]
                if summary["answerable_questions"] else None
            ),
        }

    timestamp = run_id

    prefix = f"ragas_top_k_{top_k}_{timestamp}"

    (REPORTS / f"{prefix}_results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    (REPORTS / f"{prefix}_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    pd.DataFrame(results).to_csv(
        REPORTS / f"{prefix}_results.csv",
        index=False,
        encoding="utf-8-sig",
    )

    print("\n" + "=" * 60)
    print("RESULTATS RAGAS")
    print("=" * 60)
    print(json.dumps(summary, indent=2))
    print("Rapports :", REPORTS)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--top-k", type=int, choices=[1, 2, 3, 4], default=4
    )
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--outside-only", action="store_true")
    args = parser.parse_args()

    if args.limit is not None and args.limit <= 0:
        parser.error("--limit doit etre positif")

    asyncio.run(evaluate(args.top_k, args.limit, args.outside_only))
