# Architecture

BankOps Release Control Platform is designed for teams that need a practical release workflow across SIT, UAT, and PROD.

## Main components

- FastAPI admin API for release creation, approvals, promotion, and audit visibility
- Typer CLI for local automation and scripting
- SQLAlchemy persistence layer for releases, stage approvals, and audit events
- GitOps artifact generator for Argo CD application manifests and rollback plans
- Optional Telegram notifications for release milestones
- Docker, Docker Compose, and Kubernetes assets for deployment readiness

## Operational story

This project is meant to show how a bank-style release process can be automated safely:

1. Register a release candidate.
2. Validate metadata and rollout policy.
3. Approve higher environments.
4. Generate GitOps manifests for environment promotion.
5. Keep rollback plans and audit history together.
