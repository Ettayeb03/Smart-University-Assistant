"""Évaluation continue (CT) du corpus EMSI et de la recherche documentaire.

Le script est volontairement léger : il n'utilise ni PyTorch, ni ChromaDB, ni Ollama.
Il vérifie, de façon déterministe, que :
  1. le corpus JSONL est valide (champs obligatoires, domaine emsi.ma, date de collecte) ;
  2. un moteur lexical BM25 construit sur les mêmes chunks que le RAG retrouve la bonne
     information pour chaque question de `evaluation/retrieval_eval.json`.

Il sert de garde-fou : un corpus rafraîchi qui dégrade la recherche n'est pas commité.
Les métriques sont écrites en JSON + Markdown pour être archivées par GitHub Actions.

Usage :
    python scripts/evaluate_retrieval.py --k 5 --min-hit-rate 0.8 --report-dir reports
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

# Settings exige ces variables ; l'évaluation ne se connecte à aucun service.
os.environ.setdefault("DB_PASSWORD", "evaluation-only")
os.environ.setdefault("JWT_SECRET_KEY", "evaluation-only-secret-key-with-at-least-32-characters")

from scripts.index_emsi_rag import DATA_PATH, build_chunks, load_documents  # noqa: E402

DATASET_PATH = PROJECT_ROOT / "evaluation" / "retrieval_eval.json"
STOPWORDS = {
    "le", "la", "les", "l", "un", "une", "des", "de", "du", "d", "et", "en", "a", "au", "aux", "ce", "ces",
    "que", "qui", "quoi", "quel", "quels", "quelle", "quelles", "est", "sont", "pour", "par", "sur", "dans",
    "il", "elle", "ils", "se", "s", "qu", "y", "ou", "comment", "combien", "existe", "t",
}


def fold(text: str) -> str:
    """Minuscules sans accents."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def tokenize(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", fold(text)) if t not in STOPWORDS]


class BM25:
    """BM25 minimal (k1=1.5, b=0.75) sans dépendance externe."""

    def __init__(self, texts: list[str], k1: float = 1.5, b: float = 0.75) -> None:
        self.k1, self.b = k1, b
        self.tokens = [tokenize(t) for t in texts]
        self.lengths = [len(t) for t in self.tokens]
        self.avg_len = (sum(self.lengths) / len(self.lengths)) if self.lengths else 0.0
        self.term_freqs = [Counter(t) for t in self.tokens]
        doc_freq: Counter[str] = Counter()
        for freqs in self.term_freqs:
            doc_freq.update(freqs.keys())
        n = len(texts)
        self.idf = {t: math.log(1 + (n - df + 0.5) / (df + 0.5)) for t, df in doc_freq.items()}

    def rank(self, query: str) -> list[tuple[int, float]]:
        query_terms = tokenize(query)
        scores = []
        for index, freqs in enumerate(self.term_freqs):
            score = 0.0
            for term in query_terms:
                tf = freqs.get(term, 0)
                if not tf:
                    continue
                norm = 1 - self.b + self.b * self.lengths[index] / (self.avg_len or 1)
                score += self.idf[term] * tf * (self.k1 + 1) / (tf + self.k1 * norm)
            scores.append((index, score))
        return sorted(scores, key=lambda item: (-item[1], item[0]))


def evaluate(chunks: list[dict], cases: list[dict], k: int) -> dict:
    bm25 = BM25([chunk["text"] for chunk in chunks])
    results = []
    for case in cases:
        ranking = [(i, s) for i, s in bm25.rank(case["question"]) if s > 0][:k]
        expected_categories = set(case["expected_categories"])
        keywords = [fold(keyword) for keyword in case["expected_keywords"]]
        first_rank = None
        category_hit = False
        for rank, (index, _score) in enumerate(ranking, start=1):
            chunk = chunks[index]
            in_category = chunk["metadata"]["category"] in expected_categories
            category_hit = category_hit or in_category
            if in_category and any(keyword in fold(chunk["text"]) for keyword in keywords):
                first_rank = rank
                break
        results.append(
            {
                "id": case["id"],
                "question": case["question"],
                "passed": first_rank is not None,
                "rank": first_rank,
                "category_hit": category_hit,
                "top_categories": [chunks[i]["metadata"]["category"] for i, _ in ranking],
            }
        )
    total = len(results) or 1
    passed = sum(r["passed"] for r in results)
    return {
        "k": k,
        "questions": len(results),
        "passed": passed,
        "hit_rate": round(passed / total, 4),
        "category_hit_rate": round(sum(r["category_hit"] for r in results) / total, 4),
        "mrr": round(sum(1 / r["rank"] for r in results if r["rank"]) / total, 4),
        "results": results,
    }


def corpus_stats(documents: list[dict], chunks: list[dict]) -> dict:
    lengths = [len(d["text"]) for d in documents]
    return {
        "documents": len(documents),
        "chunks": len(chunks),
        "categories": sorted({d.get("category", "?") for d in documents}),
        "min_document_chars": min(lengths),
        "collected_at": sorted({d["collected_at"] for d in documents}),
    }


def to_markdown(report: dict) -> str:
    metrics, stats = report["metrics"], report["corpus"]
    status = "✅ SUCCÈS" if report["gate_passed"] else "❌ ÉCHEC"
    lines = [
        f"## Évaluation continue (CT) — {status}",
        "",
        f"- Corpus : **{stats['documents']}** documents, **{stats['chunks']}** passages",
        f"- Hit-rate@{metrics['k']} : **{metrics['hit_rate']:.0%}** (seuil {report['min_hit_rate']:.0%})",
        f"- Hit catégorie : **{metrics['category_hit_rate']:.0%}** · MRR : **{metrics['mrr']:.2f}**",
        "",
        "| Question | Résultat | Rang |",
        "|---|---|---|",
    ]
    for r in metrics["results"]:
        lines.append(f"| {r['question']} | {'✅' if r['passed'] else '❌'} | {r['rank'] or '–'} |")
    return "\n".join(lines) + "\n"


def run(corpus: Path, dataset: Path, k: int, min_hit_rate: float, report_dir: Path | None) -> dict:
    documents = load_documents(corpus)  # lève ValueError si le corpus est invalide
    chunks = build_chunks(documents)
    cases = json.loads(dataset.read_text(encoding="utf-8"))["cases"]
    metrics = evaluate(chunks, cases, k)
    report = {
        "corpus": corpus_stats(documents, chunks),
        "metrics": metrics,
        "min_hit_rate": min_hit_rate,
        "gate_passed": metrics["hit_rate"] >= min_hit_rate,
    }
    if report_dir:
        report_dir.mkdir(parents=True, exist_ok=True)
        (report_dir / "retrieval_eval.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (report_dir / "retrieval_eval.md").write_text(to_markdown(report), encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--corpus", type=Path, default=DATA_PATH)
    parser.add_argument("--dataset", type=Path, default=DATASET_PATH)
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--min-hit-rate", type=float, default=0.8)
    parser.add_argument("--report-dir", type=Path, default=None)
    args = parser.parse_args(argv)

    report = run(args.corpus, args.dataset, args.k, args.min_hit_rate, args.report_dir)
    markdown = to_markdown(report)
    print(markdown)
    summary_file = os.getenv("GITHUB_STEP_SUMMARY")
    if summary_file:
        with open(summary_file, "a", encoding="utf-8") as handle:
            handle.write(markdown)
    return 0 if report["gate_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
