import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.monitoring import install_monitoring

app = FastAPI()
install_monitoring(app)

@app.get("/health")
def health():
    return {"status": "ok"}

client = TestClient(app)
assert client.get("/health").status_code == 200
assert client.get("/missing").status_code == 404
metrics = client.get("/metrics")
assert metrics.status_code == 200
assert 'http_requests_total{status="200"} 1.0' in metrics.text
assert 'http_requests_total{status="404"} 1.0' in metrics.text
assert "http_request_duration_seconds_bucket" in metrics.text
print("PASS: monitoring endpoint, status counters and latency histogram")
