"""Build a Markdown summary from actual JTL files only (never synthetic samples)."""

import argparse
import csv
import json
from pathlib import Path
from analyze_results import metrics


def main():
    p = argparse.ArgumentParser(description=__doc__)
    base = Path(__file__).resolve().parents[1]
    p.add_argument("--results", type=Path, default=base / "results")
    p.add_argument("--output", type=Path, default=base / "docs/PERFORMANCE_SUMMARY.md")
    a = p.parse_args()
    lines = [
        "# Synthèse des performances — Smart University Assistant",
        "",
        "Responsable : Ettayeb BENCHEKROUNE. Mesures provenant uniquement des fichiers JTL présents.",
        "",
        "| Exécution | Profil | Requêtes HTTP | Succès | Erreurs | Moyenne ms | P95 ms | Débit req/s | P95 IA ms |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    found = set()
    detail = []
    for path in sorted(a.results.glob("*/results.jtl")):
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        http = [x for x in rows if x.get("label", "").startswith("HTTP ")]
        if not http:
            continue
        stats = metrics(http)
        meta = path.parent / "run_metadata.json"
        config = json.loads(meta.read_text(encoding="utf-8-sig")) if meta.is_file() else {}
        profile = config.get("scenario", path.parent.name.split("_", 3)[-1])
        threads = config.get("users", max((int(x.get("allThreads") or 0) for x in http), default=0) or "?")
        found.add(profile)
        ai = [x for x in http if "/chat/ask" in x["label"] and "invalid" not in x["label"]]
        ai95 = f"{metrics(ai)['p95_ms']:.1f}" if ai else "—"
        lines.append(
            f"| {path.parent.name} | {profile} ({threads} threads) | {stats['total']} | {stats['success']} | {stats['error_pct']:.2f}% | {stats['mean_ms']:.1f} | {stats['p95_ms']:.1f} | {stats['requests_per_second']:.2f} | {ai95} |"
        )
        detail.append(f"- Source: `results/{path.parent.name}/results.jtl`.")
        if len(http) < 20:
            detail.append(f"  - Échantillon faible ({len(http)} requêtes), percentiles indicatifs.")
    missing = [
        x for x in ("smoke", "functional", "load", "stress", "endurance", "spike", "cold_warm") if x not in found
    ]
    lines.extend(
        [
            "",
            "## Couverture",
            "",
            f"Profils sans mesure : {', '.join(missing) or 'aucun'}.",
            "",
            "Les HTTP 401/422 attendus peuvent être des succès JMeter. Les résultats TX sont exclus pour éviter les doubles comptages. P95 IA agrège les appels chatbot valides, y compris les éventuels refus documentaires; il ne mesure pas séparément la génération.",
            "",
            "Une mesure de smoke ne permet pas de conclure sur les performances du RAG. Comparer les charges sur la même configuration et surveiller la RAM/GPU.",
            "",
            "## Sources JTL",
            "",
            *detail,
            "",
        ]
    )
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text("\n".join(lines), encoding="utf-8")
    print(f"Summary generated: {a.output}")


if __name__ == "__main__":
    main()
