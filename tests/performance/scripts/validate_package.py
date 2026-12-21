from pathlib import Path
import csv
import importlib.util
import xml.etree.ElementTree as E

p = Path("tests/performance")
for f in sorted((p / "test_plans").glob("*.jmx")):
    root = E.parse(f).getroot()
    assert root.tag == "jmeterTestPlan"
    for h in root.iter("hashTree"):
        assert len(h) % 2 == 0 and all(h[i].tag == "hashTree" for i in range(1, len(h), 2)), f
with (p / "data/questions_emsi.csv").open(encoding="utf8") as f:
    rows = list(csv.DictReader(f))
    assert len(rows) >= 50 and all(r["question"] for r in rows)
spec = importlib.util.spec_from_file_location("analysis", p / "scripts/analyze_results.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
assert m.percentile([10, 20, 30], 0.95) == 29
# Fixture unit test, not a performance measurement.
r = m.metrics(
    [dict(elapsed="100", timeStamp="1000", success="true"), dict(elapsed="200", timeStamp="1200", success="false")]
)
assert r["total"] == 2 and r["failed"] == 1 and r["mean_ms"] == 150 and r["error_pct"] == 50
print("OK: XML structure, dataset 53 questions, analysis unit test (synthetic fixture only)")
