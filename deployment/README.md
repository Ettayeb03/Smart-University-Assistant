# CD - Ilyass
Requires Docker Compose 2.24.4+, Bash, curl, Python, JMeter 5.6.3 and Linux self-hosted runners labelled staging/production.
Configure GitHub environments, HEALTH_URL, protected production approval, runner-local .env and GHCR read credentials. Run CI and manually dispatch CT for the exact main SHA before CD.
State is stored outside checkout in DEPLOY_STATE_DIR (default $HOME/.emsi-deploy). Back up database and Chroma before upgrades.
Monitoring: set GRAFANA_PASSWORD and run docker compose -f docker-compose.yml -f deployment/compose.isolated.yml -f deployment/compose.monitoring.yml up -d prometheus grafana using the same project name as the deployment.
Default backend port is 18080; configure distinct BACKEND_PORT, FRONTEND_PORT, MLFLOW_PORT, PROMETHEUS_PORT and GRAFANA_PORT when environments share a host.
Rollback: set DEPLOY_ENV and HEALTH_URL then bash deployment/rollback.sh. This restores image versions, not database contents.
Local smoke test and production deployment are separate validation steps.

## Academic CD validation - GitHub Actions

Workflow: `.github/workflows/cd-academic.yml` on `feature/cd-monitoring`.
Successful run: https://github.com/Ettayeb03/Smart-University-Assistant/actions/runs/51193872086 (commit bd80d5e).

- Quality: CI gate and RAG evaluation passed.
- Build: official backend and frontend images built and published to GHCR.
- Staging: official Compose deployment, health check, JMeter smoke test and service restoration drill passed.
- Production simulation: isolated hosted runner deployment, backend/frontend health and metrics export passed.
- Evidence: `staging-jmeter`, `production-simulation-metrics` and Docker build reports are available on the run page.
- Local monitoring: Prometheus and Grafana validated separately.

Limitations: hosted environments are temporary, not permanent production hosting. The restoration drill does not prove rollback between distinct image versions. Smoke testing does not establish full load capacity or chatbot quality. GitHub Actions artifacts have limited retention.
