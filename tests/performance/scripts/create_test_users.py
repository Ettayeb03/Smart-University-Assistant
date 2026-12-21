"""Create dedicated student accounts through the actual FastAPI registration API."""

import argparse
import csv
import json
import os
from pathlib import Path
import secrets
import urllib.request
import urllib.error
import uuid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--count", type=int, default=10)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "data/users.csv")
    parser.add_argument("--authorized-test-environment", action="store_true")
    args = parser.parse_args()
    if not args.authorized_test_environment:
        parser.error("Explicit confirmation to create dedicated test data in the target database is required.")
    if not 1 <= args.count <= 100 or not 1 <= args.port <= 65535:
        parser.error("Count must be 1..100, port valid.")
    base = f"http://127.0.0.1:{args.port}"

    def request(path, payload=None):
        req = urllib.request.Request(
            base + path,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as result:
                return result.status, json.load(result)
        except urllib.error.HTTPError as ex:
            raise RuntimeError(f"{path}: HTTP {ex.code}") from None

    _, health = request("/health")
    if health.get("status") != "healthy" or health.get("service") != "emsi-assistant":
        raise RuntimeError("Wrong or unhealthy backend")
    path = args.output.resolve()
    if path.name != "users.csv":
        parser.error("Use users.csv (ignored by Git).")
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = []
    if path.exists():
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != ["email", "password"]:
                raise RuntimeError("Unexpected CSV header")
            existing = list(reader)
        if any(not x["email"].startswith("jmeter-") or not x["password"] for x in existing):
            raise RuntimeError("Refusing to reuse a file containing non-JMeter accounts")
        if len({x["email"] for x in existing}) != len(existing):
            raise RuntimeError("Duplicate accounts")
        for row in existing:
            code, data = request("/auth/login", row)
            if code != 200 or not data.get("access_token"):
                raise RuntimeError("Existing test account not valid for this backend")
    if len(existing) >= args.count:
        print(f"{len(existing)} existing accounts verified; no new accounts created.")
        return 0
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND
    fd = os.open(path, flags, 0o600)
    with os.fdopen(fd, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["email", "password"])
        if not existing and path.stat().st_size == 0:
            writer.writeheader()
            f.flush()
        for i in range(len(existing), args.count):
            row = {"email": f"jmeter-{uuid.uuid4().hex}@example.com", "password": secrets.token_urlsafe(24)}
            code, data = request("/auth/register", dict(full_name=f"JMeter Test {i + 1}", **row))
            if code != 201 or data.get("role") != "student" or data.get("email") != row["email"]:
                raise RuntimeError("Unexpected account registration response")
            writer.writerow(row)
            f.flush()
            print(f"Account {i + 1}/{args.count} created (credentials not displayed).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
