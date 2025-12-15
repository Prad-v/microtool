# SRE Microtool Workflow Engine — Functional Specification (Temporal + React + Python)

**Document version:** 1.0  
**Date:** 2025-12-14  
**Primary audience:** SRE platform engineers, security, and service owners  
**Scope:** Platform to author, schedule, execute, approve, and audit “microtool workflows” for SRE operations.  
**Workflow backend:** Temporal (durable orchestration)  
**Frontend:** React  
**Backend:** Python (FastAPI recommended)

---

## 1. Goals

### 1.1 Business goals
- Enable SRE teams to build and run **microtool workflows** safely and quickly (precheck → approval → actions → postcheck).
- Reduce operational risk via **policy enforcement**, **scoped access**, **approvals**, **audit**, and **idempotent execution**.
- Support **long-running** and **hierarchical** operations (fan-out per tenant/cluster/region with controlled concurrency).
- Provide **Schedule Now / Schedule Later** (one-time and recurring) with maintenance/blackout windows.

### 1.2 Non-goals (v1)
- Full visual workflow builder (drag-and-drop) beyond basic step editor.
- Implementing a custom workflow runtime (Temporal is the runtime).
- Complex financial chargeback or advanced multi-billing.
- Executing arbitrary user-provided code without guardrails (must be tool plugins or sandboxed runners).

---

## 2. Users & Personas

- **SRE Author**: creates workflow templates from approved steps/tools; validates and publishes versions.
- **SRE Runner**: runs workflows ad-hoc (Run Now) or creates schedules (Schedule Later).
- **Approver**: approves gates for sensitive workflows; may be oncall or team lead.
- **Security/Compliance Reviewer**: audits execution history and approval trails.
- **Platform Admin**: manages global policies, namespaces, task queues, connectors, secrets integration.

---

## 3. Functional Requirements

### 3.1 Workflow authoring & catalog
- Create workflow definition with:
  - **Metadata**: name, description, owner team, tags, risk level, scope type.
  - **Parameters**: JSONSchema form for UI validation and rendering.
  - **Steps** grouped by phases:
    - `precheck[]` (optional)
    - `approval_gates[]` (optional; may depend on precheck evidence)
    - `actions[]` (required)
    - `postcheck[]` (optional)
  - **Hierarchical actions**:
    - fan-out per scope dimension (tenant/cluster/region) with concurrency limits
    - child execution modeled as **Temporal Child Workflows** (recommended)
- Versioning:
  - immutable versions (v1, v2…)
  - publish/rollback metadata
  - disable/deprecate versions
- Catalog search & filtering (name, tags, owner, risk, connectors used)

### 3.2 Run Now (ad-hoc execution)
- Start a new workflow run with selected workflow version and parameters.
- Enforce:
  - authn/authz (RBAC/ABAC + policy)
  - scope restrictions (tenant/env/cluster)
  - concurrency limits (per scope lock/dedupe)
- Provide real-time run UI:
  - step graph, status, logs, artifacts, approval pending state
- Support cancellation and pause/resume (signals).

### 3.3 Schedule Later (one-time & recurring)
- Create schedules:
  - **One-time**: run at a specific timestamp; or run after delay
  - **Recurring**: cron and/or fixed interval
- Schedule controls:
  - activate / pause / resume / delete
  - edit schedule inputs, timing, overlap policy, windows
- Enforce:
  - policy checks at creation time
  - optional approval-before-activation for high-risk schedules
- Handle **blackout windows** and **maintenance windows**:
  - skip or delay triggers
- Overlap policies when a trigger fires while a run is active:
  - `SKIP` (default for periodic checks)
  - `BUFFER` (run once after current completes)
  - `CANCEL_OLD` (rare; for safe read-only workflows)
  - `ALLOW_ALL` (only if safe & policy allows)

### 3.4 Approvals (human-in-the-loop)
- Approval gate supports:
  - required roles/groups
  - quorum (N-of-M), timeouts, escalation
  - reason capture
  - break-glass (time-bound, heavily audited)
- Approvals integrated via:
  - UI inbox
  - optional Slack/Email notifications
- Temporal integration:
  - workflows wait on **Signals** for approval decisions
  - timer-based expiration and escalation

### 3.5 Audit & evidence tracking
- Immutable business audit events for:
  - schedule changes
  - run requests
  - approvals and decisions
  - step start/finish/fail
  - cancellations, breaks, policy denials
- Evidence collection:
  - precheck “plan” outputs, diffs, validation results
  - action outputs (structured JSON + logs)
  - postcheck verification reports
- Store artifacts in object storage with retention policies.

### 3.6 Policy enforcement & safety
- Policy points:
  - schedule create/update
  - run start
  - before approval gate
  - before executing high-risk actions
- Restrictions:
  - allowed connectors per workflow risk tier
  - allowed scope types for users/teams
  - maximum concurrency per scope
  - parameter allowlists/denylists
- “Scoped locks” prevent conflicting operations:
  - lock keys: `env/prod + tenant/123 + cluster/a + action/upgrade`

### 3.7 Tool/plugin model
- Tools are **registered plugins**, not arbitrary scripts.
- Tool contract includes:
  - input schema, output schema
  - required permissions (declared)
  - idempotency behavior
  - timeouts and retry class (safe/unsafe)
- Execution:
  - Activities call a tool runner (K8s Job / sandbox runtime) with strict isolation.

---

## 4. Non-Functional Requirements

- **Reliability**: workflows durable across restarts; retriable activities; minimal manual recovery.
- **Scalability**: multiple task queues; horizontal scaling of workers; backpressure.
- **Security**: least privilege, short-lived creds, network policies, audit immutability.
- **Observability**: metrics, logs, traces; correlation IDs for runs and external systems.
- **Compliance**: immutable audit logs, retention controls, evidence integrity (hashes).
- **Performance**: UI status updates < 3s; schedule drift monitoring; queue latency SLOs.

---

## 5. System Architecture

### 5.1 Components
1. **React Portal (Frontend)**
   - workflow catalog, editor, run screens, approvals inbox, schedules UI, audit search
2. **Workflow API (Python/FastAPI)**
   - governance layer; authz/policy; registry; schedules; approvals; audit
3. **Temporal Cluster**
   - namespace(s), persistence DB, optional visibility store
4. **Worker Fleet (Python Temporal Workers)**
   - executes activities (precheck/action/postcheck tool calls)
5. **Tool Runner**
   - executes tools in sandbox (prefer K8s Jobs)
6. **Metadata DB (Postgres)**
   - definitions, versions, schedules, approvals, run metadata pointers
7. **Artifacts/Evidence Store**
   - object storage (S3/GCS/MinIO) + optional index
8. **Secrets/JIT Credentials**
   - Vault/KMS + OIDC/STSv2 short-lived tokens
9. **Policy Engine**
   - embedded OPA or internal policy module (v1 can be internal)
10. **Observability Stack**
   - Prometheus metrics, centralized logs, tracing (OTEL)

### 5.2 Temporal usage model
- **Workflows**: deterministic orchestration, waiting on signals, child workflows, timers
- **Activities**: non-deterministic operations (API calls, tool execution, artifact writes, notifications)
- **Signals**:
  - approval decisions, pause/resume, override, user notes
- **Child workflows**:
  - hierarchical action fan-out (per tenant/cluster/region)
- **Schedules**:
  - use **Temporal Schedules** for one-time and recurring triggers (recommended)

---

## 6. Primary User Flows

### 6.1 Author workflow
1. Author selects template → edits metadata/params/steps → validates
2. Dry-run validation (schema, tool references, policy preview)
3. Publish version (immutable) → appears in catalog

### 6.2 Run Now
1. Runner selects workflow version → fills parameters → policy validated
2. API starts Temporal workflow (records run metadata + audit event)
3. Prechecks run → evidence produced → approval gate may wait
4. Actions run (possibly hierarchical) → postchecks → finalize
5. UI displays results; artifacts and audit accessible

### 6.3 Schedule Later
1. Runner creates schedule (time/cron, inputs, overlap policy, windows)
2. API enforces policy, writes schedule record, creates Temporal schedule
3. Trigger fires → Temporal starts workflow runs
4. Same runtime/approval flow as ad-hoc

### 6.4 Approvals
1. Workflow requests approval → Approval Service creates approval request
2. Approver approves/rejects in UI (or Slack) with reason
3. Approval decision sent to workflow via signal
4. Workflow continues or fails safely (with audit trail)

---

## 7. Data Model (Postgres)

> Minimal schema; add columns as needed for your org.

### 7.1 `workflow_definitions`
- `id` (uuid)
- `name`, `description`, `owner_team`, `tags[]`, `risk_tier`
- `created_at`, `created_by`

### 7.2 `workflow_versions`
- `id` (uuid)
- `workflow_definition_id` (fk)
- `version` (int)
- `definition_json` (jsonb) — full YAML/JSON normalized
- `published_at`, `published_by`
- `status` (active/deprecated/disabled)

### 7.3 `workflow_runs`
- `id` (uuid)
- `workflow_definition_id`, `workflow_version_id`
- `requested_by`, `requested_at`
- `scope_json` (jsonb)
- `params_json` (jsonb)
- `temporal_namespace`, `temporal_workflow_id`, `temporal_run_id`
- `status` (running/succeeded/failed/canceled)
- `last_heartbeat_at`

### 7.4 `approvals`
- `id` (uuid)
- `workflow_run_id` (fk)
- `gate_name`
- `required_groups[]`, `quorum`
- `status` (pending/approved/rejected/expired)
- `requested_at`, `expires_at`
- `decisions_json` (jsonb) — who/when/reason

### 7.5 `schedules`
- `id` (uuid)
- `name`, `owner_team`
- `workflow_definition_id`, `workflow_version_id`
- `scope_json`, `params_json`
- `type` (one_time/cron/interval)
- `start_at` (timestamp) nullable
- `cron_expr` nullable
- `interval_seconds` nullable
- `overlap_policy` (skip/buffer/cancel_old/allow_all)
- `blackout_policy_json` (jsonb) nullable
- `state` (active/paused/pending_approval/deleted)
- `temporal_schedule_id`
- `created_at`, `created_by`

### 7.6 `audit_events` (append-only)
- `id` (uuid)
- `ts`
- `actor`
- `event_type`
- `entity_type` (run/schedule/approval/workflow_version)
- `entity_id`
- `payload_json` (jsonb)
- `integrity_hash` (optional)

### 7.7 `artifacts`
- `id` (uuid)
- `workflow_run_id`
- `step_id`
- `type` (log/json/plan/diff/report)
- `object_uri`
- `sha256`
- `created_at`

---

## 8. API Specification (Backend — FastAPI)

### 8.1 Auth
- OIDC JWT bearer tokens
- Extract `user`, `groups`, `scopes`
- Enforce policy before execution

### 8.2 Endpoints (v1)

#### Workflows
- `GET /api/workflows` — list catalog
- `POST /api/workflows` — create definition
- `GET /api/workflows/{id}` — get definition
- `POST /api/workflows/{id}/versions` — create version (draft)
- `POST /api/workflows/{id}/versions/{version}/publish`
- `POST /api/workflows/{id}/versions/{version}/disable`

#### Runs
- `POST /api/runs` — Run Now  
  Body: `workflow_id`, `version`, `scope`, `params`, `reason`
- `GET /api/runs/{run_id}` — run metadata
- `GET /api/runs/{run_id}/status` — status summary + step graph
- `GET /api/runs/{run_id}/artifacts` — list artifacts
- `POST /api/runs/{run_id}/cancel`
- `POST /api/runs/{run_id}/signal` — pause/resume/override

#### Approvals
- `GET /api/approvals` — inbox
- `GET /api/approvals/{id}`
- `POST /api/approvals/{id}/decision` — approve/reject/break-glass  
  Sends Temporal signal to workflow

#### Schedules
- `POST /api/schedules` — Schedule Later (one-time/cron/interval)
- `GET /api/schedules`
- `GET /api/schedules/{id}`
- `PATCH /api/schedules/{id}` — update schedule timing/inputs/policy
- `POST /api/schedules/{id}/pause`
- `POST /api/schedules/{id}/resume`
- `DELETE /api/schedules/{id}`
- `GET /api/schedules/{id}/runs` — runs created by schedule

#### Audit
- `GET /api/audit` — search by entity, time range, actor, event_type

### 8.3 Realtime updates
- Option A: WebSocket `/ws/runs/{run_id}` streaming status/progress
- Option B: Server-Sent Events (SSE) `/sse/runs/{run_id}`
- Option C: Polling with ETags (simplest v1)

---

## 9. Temporal Workflow Design

### 9.1 Workflow types
- `MicrotoolWorkflow` (core template)
- `MicrotoolChildWorkflow` (per-scope fan-out)
- Optional: `ResourceLockWorkflow` (mutex pattern)

### 9.2 MicrotoolWorkflow state machine
1. Validate input + record audit
2. `precheck[]` activities (collect evidence)
3. If approval required:
   - create approval request (activity)
   - `await signal ApprovalDecision` with timer escalation
4. Execute `actions[]`:
   - sequential or hierarchical fan-out to child workflows
5. Execute `postcheck[]`
6. Finalize:
   - publish artifacts, notify, audit completion

### 9.3 Activity categories & policies
- **Safe read** (retry ok): backoff retries
- **Mutating ops** (retry limited): no automatic retry unless idempotent
- **External job**: start job + poll + heartbeat
- Use Temporal activity timeouts:
  - `StartToClose`, `ScheduleToClose`, `HeartbeatTimeout`

### 9.4 Signals
- `ApprovalDecisionSignal(approval_id, decision, reason, actor)`
- `PauseSignal(reason)` / `ResumeSignal(actor)`
- `OverrideSignal(type, payload)`
- `AddNoteSignal(note)`

### 9.5 Idempotency
- All activities accept `idempotency_key` = `run_id + step_id`.
- External tool invocations must be safe to repeat OR must be “at-most-once” via tool runner idempotency store.

---

## 10. Scheduling (Temporal Schedules)

### 10.1 Schedule mapping strategy
- Each platform schedule record maps to a `temporal_schedule_id`:
  - deterministic ID: `sched_{uuid}`
- For each trigger, the schedule starts a workflow run with:
  - unique `workflow_id` strategy:
    - `wf_{schedule_id}_{trigger_time_epoch}` (prevents duplicates)
  - overlap policy applied (skip/buffer/cancel_old/allow_all)

### 10.2 Blackout / maintenance windows
- Scheduler Service checks window rules before enabling schedule OR before each trigger (depending on implementation).
- If trigger occurs during blackout:
  - **Skip** (default) or **delay to next window** (configurable)

### 10.3 Drift monitoring
- Emit metrics:
  - schedule trigger drift = (actual start - expected trigger)
  - skipped triggers due to blackout
  - overlap skips

---

## 11. Tool Runner & Sandbox

### 11.1 Tool packaging
- Tools distributed as container images (preferred) or signed bundles.
- Tool metadata includes:
  - input/output schema
  - required permissions
  - resource profile (cpu/mem)
  - timeout and retry class

### 11.2 Execution options (choose one for v1)
**Recommended v1:** Kubernetes Job per tool step
- Worker submits Job with:
  - input payload as configmap/secret or object-store pointer
  - service account for scoped access
  - network policies restricting egress
- Worker polls Job status; collects logs and outputs into artifacts store

### 11.3 Access control
- Per-run identity:
  - short-lived token via Vault/KMS/OIDC exchange
- No static long-lived credentials in workflow definitions.

---

## 12. Security

- **Authentication**: OIDC (SSO), JWT validation in API
- **Authorization**:
  - RBAC roles: author, runner, approver, auditor, admin
  - ABAC constraints: allowed scopes (tenant/env/cluster)
  - Optional OPA policies for fine-grain controls
- **Least privilege**:
  - service accounts per domain worker / per tool runner
  - short-lived creds with audience restrictions
- **Data protection**:
  - encrypt secrets at rest; redact sensitive logs
  - artifact integrity via SHA256
- **Break-glass**:
  - time-bound permission escalation
  - mandatory reason + ticket + post-review audit event

---

## 13. Observability

- Metrics
  - API: request latency, error rates
  - Temporal: workflow start rate, task queue depth, activity retries, stuck workflows
  - Schedules: drift, overlaps, blackout skips
  - Approvals: pending count, time-to-approve
- Logs
  - structured JSON logs with `run_id`, `workflow_id`, `schedule_id`
- Traces
  - OTEL spans across API → Temporal → worker → tool runner

---

## 14. Deployment & Runtime

### 14.1 Helm Chart Deployment Strategy

All production-ready workloads **must** be deployed using Helm charts. Helm provides:
- Consistent deployment patterns across environments
- Version management and rollback capabilities
- Configuration management via values files
- Dependency management between services
- CI/CD integration for automated versioning

### 14.2 Helm Chart Structure

Each service component has its own Helm chart under `infra/helm/`:

```
infra/helm/
  workflow-api/
    Chart.yaml
    values.yaml          # Default values (safe, no secrets)
    values-dev.yaml      # Development overrides
    values-prod.yaml     # Production overrides
    templates/
      deployment.yaml
      service.yaml
      configmap.yaml
      secret.yaml
      ingress.yaml
      serviceaccount.yaml
      networkpolicy.yaml
      hpa.yaml
    charts/              # Subchart dependencies
  workflow-portal/
    Chart.yaml
    values.yaml
    values-dev.yaml
    values-prod.yaml
    templates/
      deployment.yaml
      service.yaml
      ingress.yaml
      configmap.yaml
  workers/
    Chart.yaml
    values.yaml
    values-dev.yaml
    values-prod.yaml
    templates/
      deployment.yaml
      serviceaccount.yaml
      hpa.yaml
  temporal/
    Chart.yaml
    values.yaml
    values-dev.yaml
    values-prod.yaml
    templates/
      # Temporal server components
      frontend.yaml
      matching.yaml
      history.yaml
      worker.yaml
      persistence.yaml
```

### 14.3 Chart.yaml Requirements

Each chart must include:
- `name`: service identifier
- `version`: semantic version (MAJOR.MINOR.PATCH)
- `appVersion`: application version (container image tag)
- `description`: service purpose
- `dependencies`: external chart dependencies (e.g., postgres, redis)

Example:
```yaml
apiVersion: v2
name: workflow-api
description: Workflow API service for microtool engine
type: application
version: 1.2.3
appVersion: "v1.2.3"
dependencies:
  - name: postgresql
    version: "~12.0.0"
    repository: "https://charts.bitnami.com/bitnami"
    condition: postgresql.enabled
```

### 14.4 Values File Organization

**Default values (`values.yaml`):**
- Safe defaults that work across environments
- No secrets or sensitive data
- Resource limits appropriate for small-scale testing
- Feature flags disabled by default

**Environment-specific overrides:**
- `values-dev.yaml`: Development environment
  - Lower resource requests/limits
  - Debug logging enabled
  - Local service endpoints
  - Test credentials (non-sensitive)
- `values-prod.yaml`: Production environment
  - Production resource sizing
  - High availability configurations
  - Production service endpoints
  - External secret references (Vault, KMS)

**Values file structure example:**
```yaml
# values.yaml (default)
replicaCount: 1
image:
  repository: workflow-api
  tag: "latest"
  pullPolicy: IfNotPresent
resources:
  requests:
    cpu: 100m
    memory: 256Mi
  limits:
    cpu: 500m
    memory: 512Mi
env:
  LOG_LEVEL: "INFO"
database:
  host: "postgresql"
  port: 5432
  name: "workflow_db"

# values-prod.yaml (production overrides)
replicaCount: 3
image:
  tag: "v1.2.3"  # Pinned version
resources:
  requests:
    cpu: 500m
    memory: 1Gi
  limits:
    cpu: 2000m
    memory: 2Gi
env:
  LOG_LEVEL: "WARN"
database:
  host: "postgresql-prod.internal"
  sslMode: "require"
```

### 14.5 CI/CD Integration & Versioning

**Automated version management:**
- On successful commit to `main` branch:
  - CI/CD pipeline automatically bumps Helm chart version in `Chart.yaml`
  - Updates image tag in `values.yaml` (or `values-prod.yaml`)
  - Versioning follows semantic versioning:
    - **PATCH** (1.2.3 → 1.2.4): Bug fixes, minor updates
    - **MINOR** (1.2.3 → 1.3.0): New features, backward compatible
    - **MAJOR** (1.2.3 → 2.0.0): Breaking changes

**CI/CD pipeline steps:**
1. Build container images with tags
2. Run tests (in Docker containers)
3. On test success:
   - Update `Chart.yaml` version
   - Update `values.yaml` image tag
   - Commit version bump (or create release PR)
4. Package Helm chart: `helm package infra/helm/<service>`
5. Push chart to Helm repository (ChartMuseum, OCI registry, or Git)
6. Deploy to target environment using updated chart

**Version bump automation example:**
```yaml
# .github/workflows/ci.yml or similar
- name: Bump Helm Chart Version
  run: |
    cd infra/helm/workflow-api
    # Auto-increment patch version
    helm package . --version $(semver bump patch $(helm show chart . | grep '^version:' | awk '{print $2}'))
```

### 14.6 Deployment Process

**Local development (Docker Compose):**
- Use `docker-compose.yml` for local testing
- Never deploy directly to host machine
- All dependencies containerized

**Production deployment (Helm):**
```bash
# Install/upgrade workflow-api
helm upgrade --install workflow-api \
  infra/helm/workflow-api \
  --namespace workflow-engine \
  --create-namespace \
  -f infra/helm/workflow-api/values-prod.yaml \
  --set image.tag=v1.2.3 \
  --wait

# Verify deployment
helm list -n workflow-engine
kubectl get pods -n workflow-engine
```

**Rollback:**
```bash
# Rollback to previous version
helm rollback workflow-api -n workflow-engine

# Rollback to specific revision
helm rollback workflow-api 3 -n workflow-engine
```

### 14.7 Chart Dependencies

**External dependencies:**
- PostgreSQL: Bitnami PostgreSQL chart (optional, can use external DB)
- Redis: Bitnami Redis chart (optional, for caching)
- MinIO: MinIO chart (optional, for artifact storage)
- Temporal: Self-hosted Temporal chart or external managed service

**Dependency management:**
```bash
# Update dependencies
helm dependency update infra/helm/workflow-api

# Build with dependencies
helm package infra/helm/workflow-api
```

### 14.8 Kubernetes Resources

Each Helm chart templates include:

**Core resources:**
- `Deployment`: Application pods with rolling updates
- `Service`: ClusterIP/NodePort/LoadBalancer for service discovery
- `ConfigMap`: Non-sensitive configuration
- `Secret`: Sensitive data (references external secret management)
- `ServiceAccount`: RBAC identity for pods
- `NetworkPolicy`: Network isolation rules

**Optional resources:**
- `Ingress`: External access (for API and portal)
- `HorizontalPodAutoscaler`: Auto-scaling based on metrics
- `PodDisruptionBudget`: Availability guarantees
- `PersistentVolumeClaim`: Stateful data (if needed)

**Security standards:**
- PodSecurity standards (restricted/privileged based on needs)
- NetworkPolicies restricting ingress/egress
- Resource limits on all containers
- Read-only root filesystems where possible
- Non-root user execution

### 14.9 Environment Separation

**Namespace strategy:**
- `workflow-engine-dev`: Development environment
- `workflow-engine-staging`: Staging environment
- `workflow-engine-prod`: Production environment

**Temporal namespace separation:**
- Separate Temporal namespaces per environment (recommended)
- Temporal namespace naming: `workflow-engine-{env}`
- Prevents cross-environment workflow interference

**Configuration isolation:**
- Separate values files per environment
- Environment-specific secrets in external secret management
- Different resource quotas per namespace

### 14.10 Deployment Components

**Services deployed via Helm:**

1. **workflow-portal** (React Frontend)
   - Static site served via Nginx or similar
   - Ingress for external access
   - ConfigMap for API endpoint configuration

2. **workflow-api** (FastAPI Backend)
   - FastAPI application with multiple replicas
   - Service account for Temporal client access
   - ConfigMap for application settings
   - Secrets for database credentials (external references)

3. **workers** (Temporal Workers)
   - Horizontal scaling via HPA
   - Task queue configuration
   - Service account for tool runner access

4. **temporal** (Temporal Server - if self-hosted)
   - Frontend, Matching, History, Worker services
   - Persistence layer (PostgreSQL/Cassandra)
   - Optional visibility store

5. **Supporting services** (optional, via dependencies)
   - PostgreSQL for metadata and Temporal persistence
   - Redis for caching (optional)
   - MinIO for artifact storage (optional)

### 14.11 Helm Repository

**Chart distribution:**
- Charts packaged and stored in Helm repository
- Options:
  - OCI registry (Docker registry with Helm support)
  - ChartMuseum
  - Git repository with GitHub Pages
  - Private Helm repository

**Chart installation from repository:**
```bash
# Add repository
helm repo add workflow-engine https://charts.example.com/workflow-engine
helm repo update

# Install from repository
helm install workflow-api workflow-engine/workflow-api \
  --namespace workflow-engine \
  -f values-prod.yaml
```

---

## 15. Repository Layout (Cursor-friendly)

```
workflow-engine/
  README.md
  docs/
    functional-spec.md
    api.md
    workflow-definition-schema.md
  frontend/
    package.json
    src/
      app/
      pages/
      components/
      api/
  backend/
    pyproject.toml
    app/
      main.py
      api/
        routes/
        deps.py
      services/
        registry.py
        policy.py
        schedules.py
        approvals.py
        audit.py
        artifacts.py
      db/
        models.py
        migrations/
      temporal/
        workflows.py
        activities.py
        worker.py
  infra/
    helm/
      workflow-api/
        Chart.yaml
        values.yaml
        values-dev.yaml
        values-prod.yaml
        templates/
      workflow-portal/
        Chart.yaml
        values.yaml
        values-dev.yaml
        values-prod.yaml
        templates/
      workers/
        Chart.yaml
        values.yaml
        values-dev.yaml
        values-prod.yaml
        templates/
      temporal/
        Chart.yaml
        values.yaml
        values-dev.yaml
        values-prod.yaml
        templates/
    k8s/
      networkpolicies/
      rbac/
    docker-compose.yml          # Local development
    docker-compose.override.yml # Local overrides
  tools/
    sample-tools/
      k8s-healthcheck/
      rollout-restart/
```

---

## 16. Acceptance Criteria (v1 MVP)

- ✅ Create workflow definition with params and steps; publish immutable version
- ✅ Run Now starts Temporal workflow; UI shows status and artifacts
- ✅ Approval gate blocks execution and resumes via signal
- ✅ Schedule Later supports one-time and cron schedules; pause/resume
- ✅ Audit events recorded for run/schedule/approval lifecycle
- ✅ Scoped lock prevents conflicting runs for the same scope key
- ✅ Tool execution via sandbox (K8s Job) with artifacts captured
- ✅ Observability dashboards show queue depth, drift, stuck approvals, failures
- ✅ Helm charts for all services with environment-specific values files
- ✅ CI/CD automatically bumps Helm chart versions on successful commits
- ✅ Production deployment via Helm with rollback capability
- ✅ Local development via Docker Compose (no host dependencies)

---

## 17. Open Decisions (track in backlog)
- Slack approvals: interactive messages vs deep-link to UI
- Visibility store: Elasticsearch/OpenSearch vs Postgres-only visibility
- Resource locking: DB/Redis lock service vs mutex workflow pattern
- Multi-tenancy isolation: per-tenant namespaces vs per-tenant scope enforcement only
- Artifact indexing: simple list vs full-text search

---

## 18. Phased Implementation Plan (with Tests)

### Phase 0 — Foundation (Dev Env, CI/CD, Helm & Testing Skeleton)
- Deliverables:
  - Docker Compose for local dev (`docker-compose.yml`, override for local)
  - Helm chart scaffolds for `workflow-api`, `workflow-portal`, `workers`, `temporal` with values files
  - CI/CD pipelines:
    - Build & push images
    - Run backend/frontend tests in Docker
    - Lint/format gates
    - Auto bump Helm chart versions and image tags on main
  - Repo structure confirmed (tests under `tests/` only)
- Backend tests:
  - Pytest skeleton in `tests/backend/` (FastAPI app smoke + health endpoint)
  - Contract test harness for Temporal worker bootstrap (mock Temporal server)
- Frontend tests:
  - React testing library + Playwright scaffolding in `tests/frontend/`
  - Basic render smoke for shell app

### Phase 1 — Workflow Catalog & Definitions
- Deliverables:
  - API: create/list/get workflow definitions + versions
  - Postgres models/migrations for definitions & versions
  - Frontend: catalog list + detail page; create definition form with JSONSchema-driven params
  - Helm values wired for DB/temporal endpoints; secrets externalized
- Backend tests (pytest, under `tests/backend/`):
  - API contract tests for definitions/versions (happy path + validation errors)
  - DB migration tests (forward/backward)
- Frontend tests:
  - Component tests for catalog list and create form validation
  - Playwright e2e: create definition, view detail

### Phase 2 — Run Now (Ad-hoc Execution) + Audit
- Deliverables:
  - API: `POST /api/runs`, status, artifacts, cancel, signal
  - Temporal workflow (`MicrotoolWorkflow`) minimal path (precheck/action/postcheck stubs)
  - Audit events for run lifecycle
  - UI run form + run status page (polling or SSE)
- Backend tests:
  - API contract tests for run creation/status/cancel
  - Temporal worker integration tests with mocked activities; idempotency key checks
  - Audit event append-only tests
- Frontend tests:
  - Component tests for run form validation
  - Playwright: start run, see status updates stubbed via mock API

### Phase 3 — Approvals (Human-in-the-loop)
- Deliverables:
  - API: approvals inbox, get approval, decision endpoint; Temporal signal handling
  - UI: approvals inbox, approve/reject flows
  - Escalation timer hooks (stubbed)
- Backend tests:
  - Approval decision pathway (pending → approved/rejected/expired)
  - Signal delivery to workflow (mock Temporal client)
- Frontend tests:
  - Component tests for inbox and decision modals
  - Playwright: approve/reject flow with mocked backend

### Phase 4 — Scheduling (Schedule Later)
- Deliverables:
  - API: create/list/get/update/pause/resume/delete schedules; list runs for schedule
  - Temporal Schedules integration; overlap policy handling
  - UI: schedule create/edit pages; list with status
- Backend tests:
  - Schedule CRUD contract tests
  - Overlap policy enforcement tests
  - Temporal schedule creation mocked tests
- Frontend tests:
  - Form validation for schedule creation/edit
  - Playwright: create schedule, view list, pause/resume (mocked backend)

### Phase 5 — Policy Enforcement & Scoped Locks
- Deliverables:
  - Policy service integration points (API and worker)
  - Scoped locks for conflicting runs
- Backend tests:
  - Policy allow/deny paths on run/schedule creation
  - Scoped lock acquisition/release; conflict prevention tests

### Phase 6 — Tool Runner & Sandbox (K8s Jobs)
- Deliverables:
  - Tool registry model + API exposure
  - Worker submits K8s Job per step; artifact upload path
  - Minimal sample tools packaged as images
- Backend tests:
  - Registry contract tests
  - Job submission logic mocked against Kubernetes client
  - Artifact upload + sha256 integrity tests
- Frontend tests:
  - Tool selection UX smoke; schema-driven input forms

### Phase 7 — Observability & Hardening
- Deliverables:
  - Metrics (API, worker, scheduler), structured logging, tracing (OTEL)
  - NetworkPolicies, PodSecurity defaults, resource limits in Helm
  - HA settings in `values-prod.yaml`
- Backend tests:
  - Logging/metrics emission smoke (unit-level)
  - Security headers/authn middlewares
- Frontend tests:
  - Basic telemetry hook tests (if applicable)

### Testing & Quality Gates (applies to all phases)
- All tests live under `tests/` only:
  - `tests/backend/` for pytest-based API/worker tests
  - `tests/frontend/` for unit/component + Playwright e2e
- Tests run in Docker (no host deps) via `docker compose run test` targets.
- CI blocks merge on test or lint failures; coverage thresholds enforced.
- Helm chart lint (`helm lint`) and template smoke (`helm template --validate`) in CI.

### Deployment & Environments
- Local: Docker Compose for dev/testing; optional `helm install --dry-run` for templates.
- Staging/Prod: Helm deploy with environment-specific values; rollback enabled.

### Documentation
- Update `docs/` and static site each phase with API changes, config/values, and runbooks.

---

## 19. Current Implementation Snapshot (Dec 2025)

- Backend API (FastAPI)
  - Workflows: definitions/versions CRUD + publish/disable
  - Runs: create/list/get/status/cancel with optional scoped locks
  - Approvals: inbox/list/get/decision
  - Schedules: create/list/get/pause/resume/delete
  - Tools: registry create/list/get
  - Audit: list events
  - Metrics: `/metrics` (Prometheus) and `/healthz`
- Data model (Alembic `0001_initial`):
  - workflow_definitions, workflow_versions, workflow_runs, approvals, audit_events, schedules, scoped_locks, tools
- Policy & locks
  - `policy.ensure_allowed` gates run/schedule/tool creation (403 on deny)
  - Scoped locks enforce single-holder per `lock_key`
- Observability
  - Request counter `http_requests_total` exposed via `/metrics`
- Frontend (React/Vite)
  - Catalog create/list, Run Now form, Approvals inbox, Schedules create/list, Tool registry view
- Tests
  - Backend: workflows, runs, approvals, schedules, tools, metrics; policy-deny and lock-conflict cases
  - Frontend: catalog/run/schedule flows with mocked fetch
- Infra/CI
  - Helm charts for api/portal/workers/temporal with dev/prod values
  - GitHub Actions: dockerized backend/frontend tests, helm lint, docker builds, chart version bump workflow
- Local dev
  - `docker compose up --build`
  - Tests: `docker compose run --rm tests-backend`, `docker compose run --rm tests-frontend`
  - Migrations: `alembic upgrade head` (use migrations for prod; `create_all` only for dev/test)

---

## Appendix A — Example Workflow Definition (YAML)

```yaml
id: "wf_rollout_restart"
name: "Rollout Restart with Pre/Post Checks"
owner_team: "sre-platform"
risk_tier: "medium"
parameters_schema:
  type: object
  required: [cluster, namespace, deployment]
  properties:
    cluster: { type: string }
    namespace: { type: string }
    deployment: { type: string }

phases:
  precheck:
    - id: "p1"
      tool: "k8s.healthcheck"
      input:
        cluster: "{{cluster}}"
        namespace: "{{namespace}}"
        deployment: "{{deployment}}"
  approval_gates:
    - id: "a1"
      name: "Prod approval"
      required_groups: ["sre-oncall"]
      quorum: 1
      expires_in_minutes: 60
  actions:
    - id: "r1"
      tool: "k8s.rollout_restart"
      input:
        cluster: "{{cluster}}"
        namespace: "{{namespace}}"
        deployment: "{{deployment}}"
  postcheck:
    - id: "pc1"
      tool: "k8s.verify_rollout"
      input:
        cluster: "{{cluster}}"
        namespace: "{{namespace}}"
        deployment: "{{deployment}}"
```

---

## Appendix B — Cursor Development Notes
- Start by scaffolding:
  - FastAPI API endpoints + Postgres models
  - Temporal worker running a `MicrotoolWorkflow`
  - A simple React UI: catalog → run form → run status page
  - Helm charts for each service component
- Keep workflow templates stable; add tools via plugin registry and activities.
- Treat policy checks as a service with a consistent interface; stub in v1, OPA later.
- **Helm chart development:**
  - Create Helm charts early in development
  - Use `values-dev.yaml` for local testing via `helm install --dry-run`
  - Ensure all secrets use external references (Vault/KMS), never hardcode
  - Test chart upgrades and rollbacks in staging before production
  - Integrate Helm version bumping into CI/CD pipeline
