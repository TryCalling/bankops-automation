from __future__ import annotations

from collections.abc import Generator
from functools import lru_cache
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from bankops_release_control_platform.config import get_settings


class Base(DeclarativeBase):
    pass


@lru_cache(maxsize=4)
def _engine_for(database_url: str) -> Engine:
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(database_url, future=True, connect_args=connect_args)


@lru_cache(maxsize=4)
def _session_factory_for(database_url: str) -> sessionmaker[Session]:
    return sessionmaker(bind=_engine_for(database_url), autoflush=False, expire_on_commit=False)


def get_engine() -> Engine:
    database_url = get_settings().database_url
    if database_url.startswith("sqlite:///"):
        db_file = Path(database_url.removeprefix("sqlite:///"))
        db_file.parent.mkdir(parents=True, exist_ok=True)
    return _engine_for(database_url)


def get_session_factory() -> sessionmaker[Session]:
    return _session_factory_for(get_settings().database_url)


def reset_database_cache() -> None:
    _session_factory_for.cache_clear()
    _engine_for.cache_clear()


def init_database() -> None:
    from bankops_release_control_platform.models import (  # noqa: F401
        AuditEvent,
        PromotionRecord,
        Release,
    )

    Base.metadata.create_all(bind=get_engine())


def get_db() -> Generator[Session, None, None]:
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
