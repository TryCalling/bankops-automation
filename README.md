# bankops-release-control-platform

Production-style DevOps release control platform for banking-style `SIT -> UAT -> PROD` promotion workflows.

## Why this project exists

This repository is built to match the kind of work that appears in platform engineering, release management, and junior DevOps roles:

- release creation and change tracking
- environment approval gates
- promotion across SIT, UAT, and PROD
- GitOps manifest generation for Kubernetes and Argo CD
- rollback plan generation
- audit trails for operational visibility
- API and CLI automation for repeatable workflows

## Core features

- FastAPI admin API for release creation, approval, promotion, and audit history
- Typer CLI for local automation and scripting
- SQLAlchemy persistence layer with releases, stage records, and audit events
- Alembic migration scaffold
- Argo CD application manifest generation
- Rollback plan generation per environment
- Docker and Docker Compose setup for local service runs
- Kubernetes deployment manifests
- Optional Telegram notifications for release milestones
- CI pipeline for lint, type checks, tests, and Docker smoke build

## Architecture

```mermaid
flowchart LR
    OP["Operator / Release Manager"] --> API["FastAPI Admin API"]
    API --> DB["PostgreSQL / SQLite"]
    API --> POLICY["Release Policy Checks"]
    POLICY --> GITOPS["GitOps Manifest Generator"]
    GITOPS --> ARGO["Argo CD / Kubernetes"]
    POLICY --> ROLLBACK["Rollback Plan Generator"]
    API --> AUDIT["Audit Trail"]
    CLI["Typer CLI"] --> API
    API --> TG["Telegram Alerts"]
```

## Release flow

1. Register a release candidate from JSON or YAML.
2. Validate metadata like version, change request, rollback version, and strategy.
3. Promote to `sit`.
4. Approve `uat` and `prod` when required.
5. Generate Argo CD application manifests and rollback plans.
6. Keep audit records for each approval and promotion.

## API endpoints

- `GET /api/v1/health/live`
- `GET /api/v1/health/ready`
- `POST /api/v1/releases`
- `POST /api/v1/releases/from-manifest`
- `GET /api/v1/releases`
- `GET /api/v1/releases/{release_id}`
- `GET /api/v1/releases/{release_id}/audit`
- `POST /api/v1/releases/{release_id}/approve`
- `POST /api/v1/releases/{release_id}/promote`
- `GET /metrics`

## CLI commands

- `bankops-release-control create-release examples/release.yaml`
- `bankops-release-control list-releases`
- `bankops-release-control show-release RELEASE_ID`
- `bankops-release-control approve RELEASE_ID uat qa.lead --notes "QA approved"`
- `bankops-release-control promote RELEASE_ID sit platform.bot`
- `bankops-release-control serve`

## Quick start

### 1. Local Python setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e '.[dev]'
cp .env.example .env
pytest
uvicorn bankops_release_control_platform.api:app --reload
```

### 2. Docker Compose

```bash
docker compose up --build
```

### 3. Example release creation

```bash
bankops-release-control create-release examples/release.yaml
```

### 4. Example API call

```bash
curl -X POST http://localhost:8000/api/v1/releases \
  -H 'Content-Type: application/json' \
  -d '{
    "application": "payment-gateway",
    "version": "1.4.2",
    "image_repository": "ghcr.io/trycalling/payment-gateway",
    "image_tag": "1.4.2",
    "git_commit": "a1b2c3d4",
    "change_request": "CHG-2026-0425",
    "risk_level": "medium",
    "promotion_strategy": "rolling",
    "release_notes": "Release candidate",
    "rollback_version": "1.4.1",
    "created_by": "sroytry",
    "target_environments": ["sit", "uat", "prod"]
  }'
```

## Generated artifacts

For each release, the platform writes structured files under `generated/releases/<application>/<version>/`:

- `source-release.yaml`
- `release-pack.yaml`
- `<environment>/argocd-application.yaml`
- `<environment>/rollback-plan.yaml`

## Repository structure

```text
.
|-- .github/workflows/ci.yml
|-- Dockerfile
|-- docker-compose.yml
|-- alembic/
|-- docs/
|-- examples/
|-- infra/kubernetes/
|-- src/bankops_release_control_platform/
|   |-- api.py
|   |-- cli.py
|   |-- config.py
|   |-- db.py
|   |-- logging_config.py
|   |-- models.py
|   |-- schemas.py
|   `-- services/
|       |-- gitops.py
|       |-- notifications.py
|       |-- policy.py
|       `-- release_service.py
`-- tests/
```

## What this demonstrates on a CV

- DevOps-style release orchestration
- GitOps and Kubernetes deployment thinking
- approval and promotion workflow automation
- rollback planning and audit visibility
- Python backend API and CLI tooling
- stronger alignment with platform engineering and junior DevOps roles

## Next improvements

- Jenkinsfile generator for the same release metadata
- Role-based authentication for approval endpoints
- Slack or Microsoft Teams release notifications
- environment-specific policy packs and blackout windows
