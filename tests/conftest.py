from __future__ import annotations

import shutil

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path, monkeypatch):
    storage_root = tmp_path / "generated"
    db_path = tmp_path / "release-control.db"

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.setenv("STORAGE_ROOT", str(storage_root))
    monkeypatch.setenv("RELEASE_OUTPUT_DIR", str(storage_root / "releases"))
    monkeypatch.setenv("ENABLE_METRICS", "false")
    monkeypatch.setenv("AUTO_CREATE_SCHEMA", "true")

    from bankops_release_control_platform.api import app
    from bankops_release_control_platform.config import get_settings
    from bankops_release_control_platform.db import reset_database_cache

    get_settings.cache_clear()
    reset_database_cache()

    with TestClient(app) as test_client:
        yield test_client

    get_settings.cache_clear()
    reset_database_cache()
    shutil.rmtree(storage_root, ignore_errors=True)
