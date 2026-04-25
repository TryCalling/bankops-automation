from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bankops_release_control_platform.db import Base


class Environment(StrEnum):
    draft = "draft"
    sit = "sit"
    uat = "uat"
    prod = "prod"


class ReleaseStatus(StrEnum):
    draft = "draft"
    pending_approval = "pending_approval"
    approved = "approved"
    promoted = "promoted"
    released = "released"
    blocked = "blocked"
    rolled_back = "rolled_back"


class PromotionStatus(StrEnum):
    pending = "pending"
    approved = "approved"
    promoted = "promoted"
    rolled_back = "rolled_back"


class Release(Base):
    __tablename__ = "releases"
    __table_args__ = (UniqueConstraint("application", "version", name="uq_release_app_version"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    application: Mapped[str] = mapped_column(String(100))
    version: Mapped[str] = mapped_column(String(40))
    image_repository: Mapped[str] = mapped_column(String(255))
    image_tag: Mapped[str] = mapped_column(String(120))
    git_commit: Mapped[str] = mapped_column(String(64))
    change_request: Mapped[str] = mapped_column(String(120))
    risk_level: Mapped[str] = mapped_column(String(32))
    promotion_strategy: Mapped[str] = mapped_column(String(32))
    release_notes: Mapped[str] = mapped_column(Text)
    rollback_version: Mapped[str] = mapped_column(String(40))
    current_environment: Mapped[str] = mapped_column(
        String(32),
        default=Environment.draft.value,
    )
    status: Mapped[str] = mapped_column(String(32), default=ReleaseStatus.draft.value)
    created_by: Mapped[str] = mapped_column(String(80))
    manifest_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    release_pack_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )

    promotions: Mapped[list[PromotionRecord]] = relationship(
        back_populates="release",
        cascade="all, delete-orphan",
        order_by="PromotionRecord.id",
    )
    audits: Mapped[list[AuditEvent]] = relationship(
        back_populates="release",
        cascade="all, delete-orphan",
        order_by="AuditEvent.id",
    )


class PromotionRecord(Base):
    __tablename__ = "promotion_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    release_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("releases.id", ondelete="CASCADE"),
    )
    environment: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(32), default=PromotionStatus.pending.value)
    approval_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    approved_by: Mapped[str | None] = mapped_column(String(80), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    promoted_by: Mapped[str | None] = mapped_column(String(80), nullable=True)
    promoted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    gitops_manifest_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    rollback_plan_path: Mapped[str | None] = mapped_column(String(500), nullable=True)

    release: Mapped[Release] = relationship(back_populates="promotions")


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    release_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("releases.id", ondelete="CASCADE"),
    )
    actor: Mapped[str] = mapped_column(String(80))
    action: Mapped[str] = mapped_column(String(80))
    details: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
    )

    release: Mapped[Release] = relationship(back_populates="audits")
