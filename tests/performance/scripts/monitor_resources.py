"""Collecte facultative des ressources; lancez dans une autre console, Ctrl+C pour arreter."""

import argparse
import csv
import subprocess
import time
from pathlib import Path
import psutil

p = argparse.ArgumentParser()
p.add_argument("--output", type=Path, required=True)
p.add_argument("--pid", type=int)
p.add_argument("--interval", type=float, default=5)
p.add_argument("--duration", type=int, default=300)
a = p.parse_args()
a.output.parent.mkdir(parents=True, exist_ok=True)
proc = psutil.Process(a.pid) if a.pid else None
with a.output.open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["timestamp", "cpu_pct", "ram_pct", "backend_rss_mb", "backend_cpu_pct", "gpu_pct", "gpu_memory_mb"])
    end = time.monotonic() + a.duration
    while time.monotonic() < end:
        gpu = ["", ""]
        try:
            out = subprocess.check_output(
                ["nvidia-smi", "--query-gpu=utilization.gpu,memory.used", "--format=csv,noheader,nounits"],
                text=True,
                timeout=3,
            )
            gpu = out.splitlines()[0].split(",")
        except (OSError, subprocess.SubprocessError, IndexError):
            pass
        rss = cpu = ""
        if proc:
            try:
                rss = proc.memory_info().rss / 2**20
                cpu = proc.cpu_percent()
            except psutil.Error:
                pass
        w.writerow([time.time(), psutil.cpu_percent(), psutil.virtual_memory().percent, rss, cpu, *gpu])
        f.flush()
        time.sleep(a.interval)
