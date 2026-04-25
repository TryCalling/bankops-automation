from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from bankops_release_control_platform.models import Environment


class ReleaseCreate(BaseModel):
    application: str
    version: str
    image_repository: str
    image_tag: str
    git_commit: str
    change_request: str
    risk_level: str = "medium"
    promotion_strategy: str = "rolling"
    release_notes: str
    rollback_version: str
    created_by: str = "platform.bot"
    target_environments: list[Environment] = Field(
        default_factory=lambda: [Environment.sit, Environment.uat, Environment.prod]
    )

    @field_validator(
        "application",
        "version",
        "image_repository",
        "image_tag",
        "git_commit",
        "change_request",
        "release_notes",
        "rollback_version",
        "created_by",
    )
    @classmethod
    def non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("value must not be empty")
        return cleaned


class ApprovalRequest(BaseModel):
    actor: str
    environment: Environment
    notes: str | None = None


class PromotionRequest(BaseModel):
    actor: str
    environment: Environment


class PromotionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    environment: str
    status: str
    approval_notes: str | None
    approved_by: str | None
    approved_at: datetime | None
    promoted_by: str | None
    promoted_at: datetime | None
    gitops_manifest_path: str | None
    rollback_plan_path: str | None


class AuditRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    actor: str
    action: str
    details: dict[str, object] | None
    created_at: datetime


class ReleaseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    application: str
    version: str
    image_repository: str
    image_tag: str
    git_commit: str
    change_request: str
    risk_level: str
    promotion_strategy: str
    release_notes: str
    rollback_version: str
    current_environment: str
    status: str
    created_by: str
    manifest_path: str | None
    release_pack_path: str | None
    created_at: datetime
    updated_at: datetime
    promotions: list[PromotionRead]


class ReleaseListResponse(BaseModel):
    items: list[ReleaseRead]
