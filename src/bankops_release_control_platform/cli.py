from __future__ import annotations

import json
from pathlib import Path

import typer

from bankops_release_control_platform.db import get_session_factory, init_database
from bankops_release_control_platform.models import Environment, Release
from bankops_release_control_platform.schemas import ApprovalRequest, PromotionRequest
from bankops_release_control_platform.services.release_service import ReleaseService

app = typer.Typer(help="BankOps release control automation CLI")


def _serialize_release(release: Release) -> dict[str, object]:
    return {
        "id": release.id,
        "application": release.application,
        "version": release.version,
        "status": release.status,
        "current_environment": release.current_environment,
        "promotions": [
            {
                "environment": promotion.environment,
                "status": promotion.status,
                "approved_by": promotion.approved_by,
                "promoted_by": promotion.promoted_by,
            }
            for promotion in release.promotions
        ],
    }


@app.command("create-release")
def create_release(manifest_path: Path) -> None:
    init_database()
    with get_session_factory()() as db:
        service = ReleaseService(db)
        payload = service.load_manifest(manifest_path)
        release = service.create_release(payload)
        typer.echo(json.dumps(_serialize_release(release), indent=2))


@app.command("list-releases")
def list_releases() -> None:
    init_database()
    with get_session_factory()() as db:
        releases = ReleaseService(db).list_releases()
        typer.echo(
            json.dumps([_serialize_release(item) for item in releases], indent=2)
        )


@app.command("show-release")
def show_release(release_id: str) -> None:
    init_database()
    with get_session_factory()() as db:
        release = ReleaseService(db).get_release(release_id)
        typer.echo(json.dumps(_serialize_release(release), indent=2))


@app.command("approve")
def approve(
    release_id: str,
    environment: Environment,
    actor: str,
    notes: str = "",
) -> None:
    init_database()
    with get_session_factory()() as db:
        release = ReleaseService(db).approve(
            release_id,
            ApprovalRequest(actor=actor, environment=environment, notes=notes or None),
        )
        typer.echo(json.dumps(_serialize_release(release), indent=2))


@app.command("promote")
def promote(release_id: str, environment: Environment, actor: str) -> None:
    init_database()
    with get_session_factory()() as db:
        release = ReleaseService(db).promote(
            release_id,
            PromotionRequest(actor=actor, environment=environment),
        )
        typer.echo(json.dumps(_serialize_release(release), indent=2))


@app.command("serve")
def serve() -> None:
    from bankops_release_control_platform.api import run

    run()


def main() -> None:
    app()


if __name__ == "__main__":
    main()
