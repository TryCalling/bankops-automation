from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from bankops_release_control_platform.models import (
    AuditEvent,
    Environment,
    PromotionRecord,
    PromotionStatus,
    Release,
    ReleaseStatus,
)
from bankops_release_control_platform.schemas import (
    ApprovalRequest,
    PromotionRequest,
    ReleaseCreate,
)
from bankops_release_control_platform.services.gitops import (
    write_gitops_manifest,
    write_release_pack,
    write_rollback_plan,
    write_source_manifest,
)
from bankops_release_control_platform.services.notifications import TelegramNotifier
from bankops_release_control_platform.services.policy import (
    PolicyViolation,
    ensure_promotion_allowed,
    validate_release_manifest,
)


class ReleaseService:
    def __init__(self, db: Session):
        self.db = db
        self.notifier = TelegramNotifier()

    def list_releases(self) -> list[Release]:
        stmt = (
            select(Release)
            .options(selectinload(Release.promotions))
            .order_by(Release.created_at.desc())
        )
        return list(self.db.execute(stmt).scalars())

    def get_release(self, release_id: str) -> Release:
        stmt = (
            select(Release)
            .where(Release.id == release_id)
            .options(selectinload(Release.promotions), selectinload(Release.audits))
        )
        release = self.db.execute(stmt).scalar_one_or_none()
        if release is None:
            raise PolicyViolation("release not found")
        return release

    def load_manifest(self, manifest_path: Path) -> ReleaseCreate:
        payload = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
        return ReleaseCreate.model_validate(payload)

    def create_release(self, payload: ReleaseCreate) -> Release:
        validate_release_manifest(payload)
        existing = self.db.execute(
            select(Release).where(
                Release.application == payload.application,
                Release.version == payload.version,
            )
        ).scalar_one_or_none()
        if existing is not None:
            raise PolicyViolation("release with this application and version already exists")

        release = Release(
            application=payload.application,
            version=payload.version,
            image_repository=payload.image_repository,
            image_tag=payload.image_tag,
            git_commit=payload.git_commit,
            change_request=payload.change_request,
            risk_level=payload.risk_level,
            promotion_strategy=payload.promotion_strategy,
            release_notes=payload.release_notes,
            rollback_version=payload.rollback_version,
            current_environment=Environment.draft.value,
            status=ReleaseStatus.pending_approval.value,
            created_by=payload.created_by,
        )
        self.db.add(release)
        self.db.flush()

        for environment in payload.target_environments:
            self.db.add(
                PromotionRecord(
                    release_id=release.id,
                    environment=environment.value,
                    status=PromotionStatus.pending.value,
                )
            )

        release.manifest_path = write_source_manifest(payload)
        self._add_audit(
            release_id=release.id,
            actor=payload.created_by,
            action="release_created",
            details={
                "application": payload.application,
                "version": payload.version,
                "targets": [item.value for item in payload.target_environments],
            },
        )
        self.db.commit()

        refreshed = self.get_release(release.id)
        refreshed.release_pack_path = write_release_pack(refreshed, refreshed.promotions)
        self.db.commit()
        final_release = self.get_release(release.id)
        message = (
            f"Release {final_release.application} {final_release.version} "
            f"created by {payload.created_by}."
        )
        self.notifier.send(message)
        return final_release

    def approve(self, release_id: str, payload: ApprovalRequest) -> Release:
        release = self.get_release(release_id)
        stage = self._stage_map(release).get(payload.environment)
        if stage is None:
            raise PolicyViolation(f"{payload.environment.value} is not configured for this release")

        stage.status = PromotionStatus.approved.value
        stage.approved_by = payload.actor
        stage.approved_at = datetime.now(UTC)
        stage.approval_notes = payload.notes
        release.status = ReleaseStatus.approved.value
        self._add_audit(
            release_id=release.id,
            actor=payload.actor,
            action="stage_approved",
            details={
                "environment": payload.environment.value,
                "notes": payload.notes,
            },
        )
        release.release_pack_path = write_release_pack(release, release.promotions)
        self.db.commit()
        return self.get_release(release.id)

    def promote(self, release_id: str, payload: PromotionRequest) -> Release:
        release = self.get_release(release_id)
        stages = self._stage_map(release)
        stage = stages.get(payload.environment)
        if stage is None:
            raise PolicyViolation(f"{payload.environment.value} is not configured for this release")

        if payload.environment == Environment.sit and stage.status == PromotionStatus.pending.value:
            stage.status = PromotionStatus.approved.value
            stage.approved_by = "system:auto"
            stage.approved_at = datetime.now(UTC)

        ensure_promotion_allowed(release, payload.environment, stage, stages)

        manifest_path, _ = write_gitops_manifest(release, payload.environment)
        rollback_path, _ = write_rollback_plan(release, payload.environment)
        stage.status = PromotionStatus.promoted.value
        stage.promoted_by = payload.actor
        stage.promoted_at = datetime.now(UTC)
        stage.gitops_manifest_path = manifest_path
        stage.rollback_plan_path = rollback_path

        release.current_environment = payload.environment.value
        release.status = (
            ReleaseStatus.released.value
            if payload.environment == Environment.prod
            else ReleaseStatus.promoted.value
        )
        self._add_audit(
            release_id=release.id,
            actor=payload.actor,
            action="stage_promoted",
            details={
                "environment": payload.environment.value,
                "manifest_path": manifest_path,
                "rollback_plan_path": rollback_path,
            },
        )
        release.release_pack_path = write_release_pack(release, release.promotions)
        self.db.commit()

        promoted = self.get_release(release.id)
        message = (
            f"Release {promoted.application} {promoted.version} "
            f"promoted to {payload.environment.value}."
        )
        self.notifier.send(message)
        return promoted

    def list_audit_events(self, release_id: str) -> list[AuditEvent]:
        release = self.get_release(release_id)
        return release.audits

    def _stage_map(self, release: Release) -> dict[Environment, PromotionRecord]:
        return {Environment(item.environment): item for item in release.promotions}

    def _add_audit(
        self,
        *,
        release_id: str,
        actor: str,
        action: str,
        details: dict[str, object] | None,
    ) -> None:
        self.db.add(
            AuditEvent(
                release_id=release_id,
                actor=actor,
                action=action,
                details=details,
            )
        )
