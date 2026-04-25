from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from bankops_release_control_platform.config import get_settings
from bankops_release_control_platform.models import Environment, PromotionRecord, Release
from bankops_release_control_platform.schemas import ReleaseCreate


def _release_dir(application: str, version: str) -> Path:
    settings = get_settings()
    base = settings.release_output_dir / application / version
    base.mkdir(parents=True, exist_ok=True)
    return base


def write_source_manifest(payload: ReleaseCreate) -> str:
    release_dir = _release_dir(payload.application, payload.version)
    manifest_path = release_dir / "source-release.yaml"
    rendered = yaml.safe_dump(payload.model_dump(mode="json"), sort_keys=False)
    manifest_path.write_text(rendered, encoding="utf-8")
    return str(manifest_path)


def write_release_pack(release: Release, promotions: list[PromotionRecord]) -> str:
    release_dir = _release_dir(release.application, release.version)
    pack_path = release_dir / "release-pack.yaml"
    document = {
        "release": {
            "id": release.id,
            "application": release.application,
            "version": release.version,
            "image": {
                "repository": release.image_repository,
                "tag": release.image_tag,
            },
            "gitCommit": release.git_commit,
            "changeRequest": release.change_request,
            "riskLevel": release.risk_level,
            "promotionStrategy": release.promotion_strategy,
            "rollbackVersion": release.rollback_version,
            "currentEnvironment": release.current_environment,
            "status": release.status,
        },
        "environments": [
            {
                "environment": promotion.environment,
                "status": promotion.status,
                "approvedBy": promotion.approved_by,
                "approvedAt": promotion.approved_at.isoformat() if promotion.approved_at else None,
                "promotedBy": promotion.promoted_by,
                "promotedAt": promotion.promoted_at.isoformat() if promotion.promoted_at else None,
                "gitopsManifestPath": promotion.gitops_manifest_path,
                "rollbackPlanPath": promotion.rollback_plan_path,
            }
            for promotion in promotions
        ],
    }
    pack_path.write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf-8")
    return str(pack_path)


def write_gitops_manifest(release: Release, environment: Environment) -> tuple[str, dict[str, Any]]:
    release_dir = _release_dir(release.application, release.version) / environment.value
    release_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = release_dir / "argocd-application.yaml"

    manifest = {
        "apiVersion": "argoproj.io/v1alpha1",
        "kind": "Application",
        "metadata": {
            "name": f"{release.application}-{environment.value}",
            "namespace": "argocd",
            "labels": {
                "app.kubernetes.io/name": release.application,
                "bankops.dev/environment": environment.value,
                "bankops.dev/version": release.version,
            },
        },
        "spec": {
            "project": "default",
            "source": {
                "repoURL": get_settings().gitops_repo_url,
                "targetRevision": "HEAD",
                "path": f"deploy/{release.application}/{environment.value}",
                "helm": {
                    "valuesObject": {
                        "image": {
                            "repository": release.image_repository,
                            "tag": release.image_tag,
                        },
                        "releaseMetadata": {
                            "version": release.version,
                            "changeRequest": release.change_request,
                            "gitCommit": release.git_commit,
                        },
                        "rollout": {
                            "strategy": release.promotion_strategy,
                        },
                    },
                },
            },
            "destination": {
                "server": "https://kubernetes.default.svc",
                "namespace": release.application,
            },
            "syncPolicy": {
                "syncOptions": ["CreateNamespace=true"],
            },
        },
    }
    manifest_path.write_text(yaml.safe_dump(manifest, sort_keys=False), encoding="utf-8")
    return str(manifest_path), manifest


def write_rollback_plan(release: Release, environment: Environment) -> tuple[str, dict[str, Any]]:
    release_dir = _release_dir(release.application, release.version) / environment.value
    release_dir.mkdir(parents=True, exist_ok=True)
    rollback_path = release_dir / "rollback-plan.yaml"

    plan = {
        "apiVersion": "bankops.dev/v1alpha1",
        "kind": "RollbackPlan",
        "metadata": {
            "name": f"{release.application}-{environment.value}-rollback",
        },
        "spec": {
            "application": release.application,
            "environment": environment.value,
            "currentVersion": release.version,
            "targetVersion": release.rollback_version,
            "steps": [
                "Verify incident or rollback trigger approval",
                "Promote previous stable image tag through GitOps manifest update",
                "Sync Argo CD application and monitor rollout health",
                "Validate service metrics, logs, and smoke tests",
                "Update release notes and stakeholder communication",
            ],
        },
    }
    rollback_path.write_text(yaml.safe_dump(plan, sort_keys=False), encoding="utf-8")
    return str(rollback_path), plan
