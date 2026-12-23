#!/usr/bin/env bash
set -euo pipefail
: "${HEALTH_URL:?Set environment-specific API health URL}"
for i in {1..60}; do
  if curl --fail --silent --max-time 5 "$HEALTH_URL" >/dev/null; then exit 0; fi
  sleep 5
done
exit 1
