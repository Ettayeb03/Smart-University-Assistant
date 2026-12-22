#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."
: "${BACKEND_IMAGE:?}" "${FRONTEND_IMAGE:?}" "${DEPLOY_ENV:?}"
[[ "$DEPLOY_ENV" =~ ^(staging|production)$ ]]
export COMPOSE_PROJECT_NAME="emsi-$DEPLOY_ENV"
state="${DEPLOY_STATE_DIR:-$HOME/.emsi-deploy}/$DEPLOY_ENV"
mkdir -p "$state"
compose=(docker compose -f docker-compose.yml -f deployment/compose.isolated.yml -f deployment/compose.release.yml)
"${compose[@]}" config --quiet
"${compose[@]}" pull backend frontend
if [[ -f "$state/current.env" ]]; then cp "$state/current.env" "$state/previous.env"; fi
if ! "${compose[@]}" up -d --no-build --wait --wait-timeout 600 || ! bash deployment/healthcheck.sh; then
  if [[ -f "$state/previous.env" ]]; then bash deployment/rollback.sh; fi
  exit 1
fi
printf 'BACKEND_IMAGE=%s\nFRONTEND_IMAGE=%s\n' "$BACKEND_IMAGE" "$FRONTEND_IMAGE" > "$state/current.env"
