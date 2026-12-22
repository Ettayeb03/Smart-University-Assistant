import csv
import sys
import math

with open(sys.argv[1], newline="", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))
if not rows:
    raise SystemExit("No JMeter samples")
errors = sum(r["success"].lower() != "true" for r in rows) / len(rows)
times = sorted(int(r["elapsed"]) for r in rows)
p95 = times[math.ceil(.95 * len(times)) - 1]
print(f"samples={len(rows)} error_rate={errors:.2%} p95_ms={p95}")
if errors > .01 or p95 > 30000:
    raise SystemExit("Performance gate failed")
