from __future__ import annotations

from pathlib import Path

from bankops_release_control_platform.db import get_session_factory, init_database
from bankops_release_control_platform.models import Environment
from bankops_release_control_platform.schemas import ApprovalRequest, PromotionRequest
from bankops_release_control_platform.services.release_service import ReleaseService


def test_release_promotion_flow(monkeypatch, tmp_path: Path) -> None:
    db_path = tmp_path / "service.db"
    storage_root = tmp_path / "generated"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.setenv("STORAGE_ROOT", str(storage_root))
    monkeypatch.setenv("RELEASE_OUTPUT_DIR", str(storage_root / "releases"))
    monkeypatch.setenv("AUTO_CREATE_SCHEMA", "true")

    from bankops_release_control_platform.config import get_settings
    from bankops_release_control_platform.db import reset_database_cache

    get_settings.cache_clear()
    reset_database_cache()
    init_database()

    manifest_path = tmp_path / "release.yaml"
    manifest_path.write_text(
        """
application: payment-gateway
version: 1.4.2
image_repository: ghcr.io/trycalling/payment-gateway
image_tag: 1.4.2
git_commit: a1b2c3d4
change_request: CHG-2026-0425
risk_level: medium
promotion_strategy: rolling
release_notes: Release candidate
rollback_version: 1.4.1
created_by: tester
target_environments:
  - sit
  - uat
  - prod
""".strip(),
        encoding="utf-8",
    )

    with get_session_factory()() as db:
        service = ReleaseService(db)
        payload = service.load_manifest(manifest_path)
        release = service.create_release(payload)
        release = service.promote(
            release.id,
            PromotionRequest(actor="platform.bot", environment=Environment.sit),
        )
        release = service.approve(
            release.id,
            ApprovalRequest(actor="qa.lead", environment=Environment.uat, notes="QA approved"),
        )
        release = service.promote(
            release.id,
            PromotionRequest(actor="platform.bot", environment=Environment.uat),
        )

        assert release.current_environment == Environment.uat.value
        assert release.promotions[1].status == "promoted"
        assert release.promotions[1].gitops_manifest_path is not None
