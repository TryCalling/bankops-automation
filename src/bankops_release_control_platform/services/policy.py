from __future__ import annotations

import re

from bankops_release_control_platform.models import (
    Environment,
    PromotionRecord,
    PromotionStatus,
    Release,
)
from bankops_release_control_platform.schemas import ReleaseCreate

SEMVER_RE = re.compile(r"^v?\d+\.\d+\.\d+$")
VALID_RISKS = {"low", "medium", "high"}
VALID_STRATEGIES = {"rolling", "canary", "blue-green"}
ORDERED_ENVIRONMENTS = [Environment.sit, Environment.uat, Environment.prod]


class PolicyViolation(ValueError):
    pass


def validate_release_manifest(payload: ReleaseCreate) -> None:
    if not SEMVER_RE.match(payload.version):
        raise PolicyViolation("version must use semantic versioning, for example 1.2.3")
    if payload.risk_level not in VALID_RISKS:
        raise PolicyViolation("risk_level must be one of: low, medium, high")
    if payload.promotion_strategy not in VALID_STRATEGIES:
        raise PolicyViolation("promotion_strategy must be rolling, canary, or blue-green")
    if len(payload.git_commit) < 7:
        raise PolicyViolation("git_commit should be at least 7 characters")

    expected_prefix = ORDERED_ENVIRONMENTS[: len(payload.target_environments)]
    if payload.target_environments != expected_prefix:
        raise PolicyViolation("target_environments must follow sit -> uat -> prod order")


def ensure_promotion_allowed(
    release: Release,
    environment: Environment,
    stage: PromotionRecord,
    stages: dict[Environment, PromotionRecord],
) -> None:
    if environment not in stages:
        raise PolicyViolation(f"{environment.value} is not configured for this release")

    target_index = ORDERED_ENVIRONMENTS.index(environment)
    if target_index > 0:
        previous_environment = ORDERED_ENVIRONMENTS[target_index - 1]
        previous_stage = stages.get(previous_environment)
        if previous_stage is None or previous_stage.status != PromotionStatus.promoted.value:
            raise PolicyViolation(
                f"{previous_environment.value} must be promoted before {environment.value}"
            )

    if environment in {Environment.uat, Environment.prod}:
        if stage.status != PromotionStatus.approved.value:
            raise PolicyViolation(f"{environment.value} requires approval before promotion")

    if environment == Environment.prod and release.risk_level == "high":
        if not stage.approval_notes:
            raise PolicyViolation("prod release with high risk must include approval notes")
