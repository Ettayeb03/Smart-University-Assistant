"""Finish JMeter benchmarks and regenerate reports from actual project JTL files.
Use on the owner's Windows console, on the explicitly authorized local backend.
"""

import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys
import time
import urllib.request


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def all_runs(base):
    for folder in sorted((base / "results").iterdir()):
        if not folder.is_dir():
            continue
        jtl, stat, meta = folder / "results.jtl", folder / "statistics.json", folder / "run_metadata.json"
        if not jtl.is_file() or not stat.is_file():
            continue
        stats = read_json(stat)
        config = read_json(meta) if meta.is_file() else {"scenario": folder.name.split("_", 3)[-1]}
        aggregate = next((x for x in stats["metrics"] if x["scope"] == "http"), None)
        if not aggregate:
            continue
        yield folder, config, stats, aggregate


def regen(base):
    subprocess.run([sys.executable, str(base / "scripts/generate_summary.py")], check=True)
    # Use actual measurements, including both failed and successful runs.
    runs = list(all_runs(base))
    lines = [
        "# Analyse finale des performances — Smart University Assistant EMSI",
        "",
        "Responsable : Ettayeb BENCHEKROUNE. Résultats extraits des JTL et statistiques locales.",
        "Windows, Java 21, Apache JMeter 5.6.3, NVIDIA Quadro RTX 3000 (6 Go).",
        "FastAPI, PostgreSQL, RAG ChromaDB, sentence-transformers et Ollama.",
        "",
        "## Résultats des exécutions",
        "",
        "| Exécution | Profil | Threads | HTTP | Échec | P95 global ms | P95 chatbot ms | Débit HTTP/s | Seuils |",
        "|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    validated = set()
    resource_rows = []
    cold = []
    warm = []
    for folder, cfg, stats, agg in runs:
        ep = [x for x in stats["metrics"] if x["scope"] == "endpoint" and x["endpoint"] == "HTTP POST /chat/ask"]
        ai = f"{ep[0]['p95_ms']:.1f}" if ep else "—"
        violations = stats.get("threshold_violations", [])
        report = base / "reports" / folder.name / "index.html"
        status = "Respectés" if not violations else "Dépassés"
        if agg["failed"] == 0 and report.is_file():
            validated.add(cfg.get("scenario", "?"))
        lines.append(
            f"| {folder.name} | {cfg.get('scenario', '?')} | {cfg.get('total_threads', cfg.get('users', '?'))} | {agg['total']} | {agg['failed']} | {agg['p95_ms']:.1f} | {ai} | {agg['requests_per_second']:.2f} | {status} |"
        )
        for x in stats["metrics"]:
            if x["endpoint"] == "HTTP POST /chat/ask cold":
                cold.append(x["mean_ms"])
            if x["endpoint"] == "HTTP POST /chat/ask warm":
                warm.append(x["mean_ms"])
        path = folder / "resources.csv"
        if path.is_file():
            with path.open(encoding="utf-8-sig", newline="") as f:
                rr = list(csv.DictReader(f))
            if rr:
                vals = [
                    max((float(r[k]) for r in rr if r.get(k, "")), default=None)
                    for k in ("cpu_pct", "ram_pct", "gpu_pct", "gpu_memory_mb", "backend_rss_mb")
                ]
                resource_rows.append([folder.name, len(rr)] + vals)
    lines.extend(
        [
            "",
            "Les transactions TX ne sont pas additionnées aux requêtes HTTP. Le seuil IA est 15 s, le seuil simple 500 ms et le taux d’erreur attendu < 1 %. Les dépassements sont conservés comme résultats, pas masqués.",
            "",
            "## Cold/Warm",
            "",
        ]
    )
    if cold and warm:
        for i, (c, w) in enumerate(zip(cold, warm, strict=False), 1):
            lines.append(f"- Mesure {i} : premier appel {c / 1000:.3f} s ; moyenne warm {w / 1000:.3f} s.")
    else:
        lines.append("Non mesuré.")
    lines.extend(
        [
            "",
            "Le premier appel dépend de l’état du modèle et du service RAG. L’API ne rend pas séparément les durées de retrieval et génération ; le TTFT ne peut pas être déduit.",
            "",
            "## Surveillance des ressources",
            "",
            "| Exécution | Échantillons | CPU max % | RAM max % | GPU max % | VRAM max MiB | Backend RSS max MiB |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in resource_rows:
        lines.append(
            "| " + " | ".join("—" if v is None else f"{v:.1f}" if isinstance(v, float) else str(v) for v in row) + " |"
        )
    if not resource_rows:
        lines.append("| Non mesuré | 0 | — | — | — | — | — |")
    missing = [
        k for k in ("smoke", "functional", "cold_warm", "load", "stress", "spike", "endurance") if k not in validated
    ]
    lines.extend(
        [
            "",
            "## Conclusion et limites",
            "",
            f"Profils sans exécution avec zéro erreur et rapport HTML : {', '.join(missing) or 'aucun'}.",
            "Les profils stress et spike sont limités par le nombre de comptes dédiés et le matériel. Une mesure réussie à faible charge ne valide pas 25, 50 ou 100 utilisateurs.",
            "Les jeux de questions peuvent produire des réponses RAG ou des refus documentaires; contrôler la comparabilité avant d’attribuer une variation de P95 à la concurrence.",
            "Recommandations : préchauffer le RAG, mesurer plusieurs répétitions, surveiller la file Ollama et la mémoire GPU, calibrer les seuils seulement à partir des données.",
            "La base courante n’est utilisée que sur autorisation; les comptes de test restent dédiés. Des conversations peuvent subsister si le parcours est interrompu avant le DELETE. Aucun compte réel n’est supprimé.",
            "",
        ]
    )
    path = base / "docs/PERFORMANCE_ANALYSIS.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    jtls = [str(folder / "results.jtl") for folder, *_ in runs]
    if jtls:
        out = base / "reports" / "comparison_final"
        subprocess.run(
            [sys.executable, str(base / "scripts/analyze_results.py"), *jtls, "--output", str(out)], check=True
        )
    if resource_rows:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        for folder, *_ in runs:
            path = folder / "resources.csv"
            if not path.is_file():
                continue
            with path.open(encoding="utf-8-sig", newline="") as f:
                rr = list(csv.DictReader(f))
            if not rr:
                continue
            zero = float(rr[0]["timestamp"])
            seconds = [float(r["timestamp"]) - zero for r in rr]
            fig, ax = plt.subplots(figsize=(10, 4.5))
            for key, label in [("cpu_pct", "CPU"), ("ram_pct", "RAM"), ("gpu_pct", "GPU")]:
                vals = [float(r[key]) if r.get(key) else float("nan") for r in rr]
                ax.plot(seconds, vals, label=label)
            ax.set(xlabel="Secondes", ylabel="Utilisation (%)", ylim=(0, 105))
            ax.legend()
            fig.tight_layout()
            fig.savefig(folder / "resources.png", dpi=140)
            plt.close(fig)
    print("Analysis, summary and comparative charts updated.")


def run_profile(base, scenario, users, ramp, duration, extra, port, backend_pid):
    import psutil

    run_dir = base / "results"
    before = {x.name for x in run_dir.iterdir()}
    cmd = [
        "powershell.exe",
        "-NoProfile",
        "-File",
        str(base / "scripts/run_tests.ps1"),
        "-Scenario",
        scenario,
        "-Port",
        str(port),
        "-Users",
        str(users),
        "-Ramp",
        str(ramp),
        "-Duration",
        str(duration),
        "-AuthorizedTestEnvironment",
        "-AllowHeavy",
        "-UsersFile",
        str(base / "data/users.csv"),
        *extra,
    ]
    print(f"\n{scenario}: {users} baseline threads, duration {duration}s, resources collected.")
    process = subprocess.Popen(cmd)
    owner = psutil.Process(process.pid)
    start = time.monotonic()
    backend = psutil.Process(backend_pid) if backend_pid else None
    samples = []
    over = 0
    stopped = None
    psutil.cpu_percent()

    def stop_owned():
        try:
            children = owner.children(recursive=True)
            for child in reversed(children):
                try:
                    child.terminate()
                except psutil.NoSuchProcess:
                    pass
            try:
                owner.terminate()
            except psutil.NoSuchProcess:
                pass
            _, alive = psutil.wait_procs(children + [owner], timeout=5)
            for child in alive:
                try:
                    child.kill()
                except psutil.NoSuchProcess:
                    pass
        except psutil.NoSuchProcess:
            pass

    def new_folder():
        candidates = [
            x for x in run_dir.iterdir() if x.is_dir() and x.name not in before and x.name.endswith("_" + scenario)
        ]
        return max(candidates, key=lambda x: x.name) if candidates else None

    try:
        while process.poll() is None:
            gpu = ["", ""]
            try:
                out = subprocess.check_output(
                    ["nvidia-smi", "--query-gpu=utilization.gpu,memory.used", "--format=csv,noheader,nounits"],
                    text=True,
                    timeout=3,
                )
                gpu = [v.strip() for v in out.splitlines()[0].split(",")]
            except (OSError, subprocess.SubprocessError, IndexError):
                pass
            cpu = psutil.cpu_percent()
            ram = psutil.virtual_memory().percent
            rss = bcpu = ""
            if backend:
                try:
                    rss = backend.memory_info().rss / 2**20
                    bcpu = backend.cpu_percent()
                except psutil.Error:
                    pass
            samples.append([time.time(), cpu, ram, rss, bcpu, *gpu])
            over = over + 1 if ram >= 95 else 0
            folder = new_folder()
            if folder and (folder / "results.jtl").is_file():
                try:
                    with (folder / "results.jtl").open(encoding="utf-8-sig", newline="") as f:
                        http = [
                            x
                            for x in csv.DictReader(f)
                            if (x.get("label") or "").startswith("HTTP ") and x.get("success") in ("true", "false")
                        ]
                    if len(http) >= 20 and sum(x["success"] == "false" for x in http) / len(http) >= 0.2:
                        stopped = "HTTP errors >=20%"
                except (OSError, csv.Error):
                    pass
            if over >= 6:
                stopped = "RAM >=95% for six samples"
            if time.monotonic() - start > duration + 420:
                stopped = "timeout beyond scheduled duration"
            if stopped:
                print("Safety stop:", stopped)
                stop_owned()
                break
            time.sleep(5)
        process.wait(timeout=10)
    except KeyboardInterrupt:
        stopped = "operator stopped"
        stop_owned()
        raise
    finally:
        folder = new_folder()
        if folder:
            with (folder / "resources.csv").open("w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(
                    ["timestamp", "cpu_pct", "ram_pct", "backend_rss_mb", "backend_cpu_pct", "gpu_pct", "gpu_memory_mb"]
                )
                w.writerows(samples)
            if stopped:
                (folder / "operator_stop.txt").write_text(stopped, encoding="utf-8")
    folder = new_folder()
    if stopped or process.returncode or not folder or not (folder / "statistics.json").is_file():
        raise RuntimeError(f"{scenario}: unsuccessful or stopped; inspect JTL and log before higher load.")
    stat = read_json(folder / "statistics.json")
    overall = next(x for x in stat["metrics"] if x["scope"] == "http")
    print(
        "Completed:",
        folder.name,
        "HTTP errors",
        overall["error_pct"],
        "%, threshold deviations",
        len(stat["threshold_violations"]),
    )
    if overall["error_pct"] >= 1:
        raise RuntimeError("Error rate >=1%; remaining heavy tests stopped for review.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--project", type=Path, required=True)
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--backend-pid", type=int)
    p.add_argument("--authorized-test-environment", action="store_true")
    p.add_argument("--allow-heavy", action="store_true")
    p.add_argument("--reports-only", action="store_true")
    p.add_argument("--repeat", action="store_true")
    a = p.parse_args()
    base = a.project.resolve() / "tests/performance"
    if not (base / "scripts/run_tests.ps1").is_file():
        p.error("Expected JMeter project not found")
    if a.reports_only:
        regen(base)
        return
    if not a.authorized_test_environment or not a.allow_heavy:
        p.error("Explicit test database authorization and heavy-test permission required.")
    import psutil

    accounts = base / "data/users.csv"
    with accounts.open(encoding="utf-8-sig", newline="") as f:
        if len(list(csv.DictReader(f))) < 10:
            raise RuntimeError("Ten distinct dedicated test accounts required.")
    with urllib.request.urlopen(f"http://127.0.0.1:{a.port}/health", timeout=5) as f:
        if json.load(f).get("status") != "healthy":
            raise RuntimeError("Backend is not healthy")
    if not a.backend_pid:
        try:
            a.backend_pid = next(
                (
                    c.pid
                    for c in psutil.net_connections(kind="tcp")
                    if c.status == "LISTEN" and c.laddr.port == a.port and c.pid
                ),
                None,
            )
        except (psutil.Error, OSError):
            pass
    if not a.backend_pid:
        print("Backend PID unavailable; global resources still collected.")
    profiles = [
        ("load", 10, 30, 120, []),
        ("stress", 10, 60, 300, []),
        ("spike", 5, 10, 180, ["-SpikeExtra", "5", "-SpikeDelay", "60", "-SpikeDuration", "60"]),
        ("endurance", 10, 60, 1800, []),
    ]
    try:
        for scenario, users, ramp, dur, extra in profiles:
            existing = [
                (folder, cfg, stats, agg)
                for folder, cfg, stats, agg in all_runs(base)
                if cfg.get("scenario") == scenario
                and cfg.get("users") == users
                and agg["error_pct"] < 1
                and (base / "reports" / folder.name / "index.html").is_file()
                and (folder / "resources.csv").is_file()
            ]
            if existing and not a.repeat:
                print("Already completed with resources:", scenario)
                continue
            run_profile(base, scenario, users, ramp, dur, extra, a.port, a.backend_pid)
    finally:
        regen(base)


if __name__ == "__main__":
    main()
