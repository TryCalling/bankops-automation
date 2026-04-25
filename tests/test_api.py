from __future__ import annotations


def test_api_create_approve_and_promote(client) -> None:
    payload = {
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
        "created_by": "tester",
        "target_environments": ["sit", "uat", "prod"],
    }

    create_response = client.post("/api/v1/releases", json=payload)
    assert create_response.status_code == 201, create_response.text
    release_id = create_response.json()["id"]

    sit_response = client.post(
        f"/api/v1/releases/{release_id}/promote",
        json={"actor": "platform.bot", "environment": "sit"},
    )
    assert sit_response.status_code == 200, sit_response.text

    approve_response = client.post(
        f"/api/v1/releases/{release_id}/approve",
        json={"actor": "qa.lead", "environment": "uat", "notes": "Looks good"},
    )
    assert approve_response.status_code == 200, approve_response.text

    uat_response = client.post(
        f"/api/v1/releases/{release_id}/promote",
        json={"actor": "platform.bot", "environment": "uat"},
    )
    assert uat_response.status_code == 200, uat_response.text
    assert uat_response.json()["current_environment"] == "uat"

    audit_response = client.get(f"/api/v1/releases/{release_id}/audit")
    assert audit_response.status_code == 200, audit_response.text
    assert len(audit_response.json()) >= 3
