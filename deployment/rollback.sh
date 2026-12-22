#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."
: "${DEPLOY_ENV:?}"
[[ "$DEPLOY_ENV" =~ ^(staging|production)$ ]]
export COMPOSE_PROJECT_NAME="emsi-$DEPLOY_ENV"
state="${DEPLOY_STATE_DIR:-$HOME/.emsi-deploy}/$DEPLOY_ENV"
test -f "$state/previous.env"
set -a
source "$state/previous.env"
set +a
docker compose -f docker-compose.yml -f deployment/compose.isolated.yml -f deployment/compose.release.yml up -d --no-build --wait --wait-timeout 600
bash deployment/healthcheck.sh
cp "$state/previous.env" "$state/current.env"
