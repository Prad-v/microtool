# Microtool Workflow Engine — User Guide (v0.1)

## Overview
- Backend: FastAPI + Temporal (stubbed) + Postgres
- Frontend: React/Vite portal
- Deploy: Helm charts (`infra/helm/*`); Local: Docker Compose
- Metrics: Prometheus format at `/metrics`; health at `/healthz`

## Quickstart (Local)
1. `docker compose up --build`
2. Portal: http://localhost:3000, API: http://localhost:8000
3. Tests:  
   - Backend: `docker compose run --rm tests-backend`  
   - Frontend: `docker compose run --rm tests-frontend`
4. DB migrations (prod/stage): `cd backend && alembic upgrade head`

## API Summary
- Workflows: `GET/POST /api/workflows`, `GET /api/workflows/{id}`, versions `POST /api/workflows/{id}/versions`, publish/disable.
- Runs: `POST /api/runs`, `GET /api/runs`, `/api/runs/{id}`, `/api/runs/{id}/status`, `/api/runs/{id}/cancel` (supports `lock_key`).
- Approvals: `GET /api/approvals`, `GET /api/approvals/{id}`, `POST /api/approvals/{id}/decision`.
- Schedules: `POST/GET /api/schedules`, `GET /api/schedules/{id}`, `POST /api/schedules/{id}/pause|resume`, `DELETE /api/schedules/{id}`.
- Tools: `POST/GET /api/tools`, `GET /api/tools/{id}`.
- Audit: `GET /api/audit`.
- Metrics/Health: `/metrics`, `/healthz`.

## UI Flows (Portal)
- Catalog: create/list workflow definitions.
- Run Now: start a run (version lookup by definition + version); view runs list and status.
- Approvals: view inbox with status.
- Schedules: create schedule (one_time/cron/interval, overlap policy), view list.
- Tools: view registry entries.

## Configuration
- Env vars (backend):
  - `DATABASE_URL` (e.g., `postgresql+asyncpg://workflow:workflow@postgres:5432/workflow`)
  - `LOG_LEVEL` (default: info)
- Helm values:
  - `infra/helm/workflow-api/values*.yaml`, `workflow-portal`, `workers`, `temporal`
  - Use `values-dev.yaml` for non-prod overrides; `values-prod.yaml` for production (resource limits, HA).

## CI/CD
- GitHub Actions:
  - `ci.yml`: dockerized backend/frontend tests, helm lint
  - `docker-build.yml`: builds backend/frontend/workers images
  - `chart-version-bump.yml`: bumps Helm chart patch versions; can set `IMAGE_TAG` to pin images

## Security & Policy
- Policy stub (`policy.ensure_allowed`) enforces create gates for runs/schedules/tools (returns 403 on deny).
- Scoped locks prevent conflicting runs when `lock_key` is supplied.

## Troubleshooting
- Migrations: ensure `DATABASE_URL` is set; run `alembic upgrade head`.
- Helm lint: `helm lint infra/helm/<chart>`.
- Metrics missing: verify `/metrics` reachable and Prometheus scrapes path.

