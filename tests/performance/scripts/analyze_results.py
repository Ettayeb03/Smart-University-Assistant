"""Analyse JTL CSV. Les transactions TX sont exclues des statistiques HTTP."""

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, median


def percentile(values, p):
    ordered = sorted(values)
    rank = (len(ordered) - 1) * p
    lo = math.floor(rank)
    hi = math.ceil(rank)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (rank - lo)


def metrics(rows):
    times = [float(r["elapsed"]) for r in rows]
    failures = sum(r["success"].lower() != "true" for r in rows)
    start = min(int(r["timeStamp"]) for r in rows)
    end = max(int(r["timeStamp"]) + float(r["elapsed"]) for r in rows)
    result = dict(
        total=len(rows),
        success=len(rows) - failures,
        failed=failures,
        error_pct=100 * failures / len(rows),
        availability_pct=100 * (len(rows) - failures) / len(rows),
        mean_ms=mean(times),
        median_ms=median(times),
        min_ms=min(times),
        max_ms=max(times),
        p90_ms=percentile(times, 0.9),
        p95_ms=percentile(times, 0.95),
        p99_ms=percentile(times, 0.99),
        requests_per_second=len(rows) / max((end - start) / 1000, 0.001),
    )
    for field in ("Latency", "Connect"):
        vals = [float(r[field]) for r in rows if r.get(field, "").strip()]
        result[field.lower() + "_mean_ms"] = mean(vals) if vals else None
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jtl", type=Path, nargs="+")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-error-pct", type=float, default=1)
    parser.add_argument("--simple-p95", type=float, default=500)
    parser.add_argument("--ai-p95", type=float, default=15000)
    parser.add_argument("--enforce", action="store_true")
    a = parser.parse_args()
    a.output.mkdir(parents=True, exist_ok=True)
    all_stats = []
    failures = []
    series = {}
    for path in a.jtl:
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if not {"timeStamp", "elapsed", "label", "success"}.issubset(reader.fieldnames or []):
                raise ValueError(f"JTL sans colonnes indispensables: {path}")
            rows = list(reader)
        http = [r for r in rows if r["label"].startswith("HTTP ")]
        tx = [r for r in rows if r["label"].startswith("TX ")]
        if not http:
            raise ValueError(f"Aucun echantillon HTTP valide: {path}")
        scenario = path.parent.name if path.name == "results.jtl" else path.stem
        series[scenario] = http
        all_stats.append(dict(scenario=scenario, scope="http", endpoint="ALL", **metrics(http)))
        if tx:
            all_stats.append(dict(scenario=scenario, scope="transaction", endpoint="ALL", **metrics(tx)))
        groups = defaultdict(list)
        for r in http:
            groups[r["label"]].append(r)
        for label, items in sorted(groups.items()):
            m = metrics(items)
            all_stats.append(dict(scenario=scenario, scope="endpoint", endpoint=label, **m))
            if m["error_pct"] >= a.max_error_pct:
                failures.append(f"{scenario}: {label} error={m['error_pct']:.2f}%")
            if " invalid" not in label and " unauthorized" not in label and not label.endswith(" cold"):
                limit = a.ai_p95 if "/chat/ask" in label else a.simple_p95
                if m["p95_ms"] >= limit:
                    failures.append(f"{scenario}: {label} P95={m['p95_ms']:.1f} ms >= {limit}")
    with (a.output / "statistics.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(all_stats[0]))
        writer.writeheader()
        writer.writerows(all_stats)
    (a.output / "statistics.json").write_text(
        json.dumps(dict(metrics=all_stats, threshold_violations=failures), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("Matplotlib absent : CSV et JSON disponibles. Installer matplotlib pour les graphiques.")
        return 2 if a.enforce and failures else 0

    def bar(name, labels, data, ylabel):
        fig, ax = plt.subplots(figsize=(max(7, len(labels) * 0.7), 4.5))
        ax.bar(labels, data, color="#16758a")
        ax.set_ylabel(ylabel)
        ax.tick_params(axis="x", rotation=30)
        fig.tight_layout()
        fig.savefig(a.output / name, dpi=140)
        plt.close(fig)

    overall = [r for r in all_stats if r["scope"] == "http"]
    labels = [r["scenario"] for r in overall]
    for file, key, label in [
        ("mean.png", "mean_ms", "Temps moyen (ms)"),
        ("errors.png", "error_pct", "Erreur (%)"),
        ("throughput.png", "requests_per_second", "Requetes/s"),
        ("load_comparison.png", "p95_ms", "P95 (ms)"),
    ]:
        bar(file, labels, [r[key] for r in overall], label)
    fig, ax = plt.subplots(figsize=(9, 5))
    for key in ("p90_ms", "p95_ms", "p99_ms"):
        ax.plot(labels, [r[key] for r in overall], marker="o", label=key)
    ax.legend()
    ax.tick_params(axis="x", rotation=30)
    ax.set_ylabel("ms")
    fig.tight_layout()
    fig.savefig(a.output / "percentiles.png", dpi=140)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(9, 5))
    for label, rows in series.items():
        start = min(int(x["timeStamp"]) for x in rows)
        ordered = sorted(rows, key=lambda x: int(x["timeStamp"]))
        ax.plot(
            [(int(x["timeStamp"]) - start) / 1000 for x in ordered],
            [float(x["elapsed"]) for x in ordered],
            ".",
            label=label,
            alpha=0.5,
        )
    ax.set(xlabel="Secondes", ylabel="Temps de reponse (ms)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(a.output / "response_over_time.png", dpi=140)
    plt.close(fig)
    cw = [r for r in all_stats if r["endpoint"].endswith((" cold", " warm"))]
    if cw:
        bar(
            "cold_warm.png",
            [r["scenario"] + " " + r["endpoint"].split()[-1] for r in cw],
            [r["median_ms"] for r in cw],
            "Mediane (ms)",
        )
    print(f"{len(all_stats)} lignes statistiques; {len(failures)} ecarts aux seuils.")
    return 2 if a.enforce and failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
