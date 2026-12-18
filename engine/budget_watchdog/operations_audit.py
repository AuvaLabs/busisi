"""Pure operational invariants for the unattended Busisi evidence pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

_QUEUE_STALE_AFTER = timedelta(hours=36)
_SOURCE_STALE_AFTER = timedelta(hours=8)
_TIMER_MAX_DELAYS = {
    "busisi-project-image-coverage.timer": timedelta(hours=26),
    "busisi-acquisition-retry.timer": timedelta(hours=26),
    "busisi-weekly-coverage-audit.timer": timedelta(days=8),
    "busisi-monthly-reconciliation.timer": timedelta(days=35),
}


@dataclass(frozen=True, slots=True)
class OperationalFacts:
    queue_total: int
    queue_statuses: dict[str, int]
    expired_leases: int
    latest_queue_update: datetime | None
    release_completed: int
    publication_marker_exists: bool
    source_monitor_checked_at: datetime | None
    source_monitor_passed: bool
    timer_states: dict[str, tuple[str, datetime | None]]
    queue_checked: bool = True
    pipeline_busy: bool = False
    queue_acquisition_paused: bool = False
    running_timers: frozenset[str] = frozenset()
    publication_statuses: dict[str, int] | None = None


def _audit_queue(facts: OperationalFacts, now: datetime) -> list[str]:
    if not facts.queue_checked:
        return []
    issues: list[str] = []
    if sum(facts.queue_statuses.values()) != facts.queue_total:
        issues.append("queue status counts do not reconcile")
    if facts.expired_leases:
        issues.append("queue has expired in-progress leases")
    if not facts.queue_acquisition_paused and (
        facts.latest_queue_update is None or now - facts.latest_queue_update > _QUEUE_STALE_AFTER
    ):
        issues.append("queue has not recorded progress within 36 hours")
    publication_statuses = (
        facts.queue_statuses if facts.publication_statuses is None else facts.publication_statuses
    )
    if sum(publication_statuses.values()) != facts.queue_total:
        issues.append("publication evidence counts do not reconcile")
    completed = sum(
        publication_statuses.get(state, 0)
        for state in ("verified_exact", "no_images", "count_conflict")
    )
    if facts.release_completed > completed:
        issues.append("public release exceeds completed private queue evidence")
    return issues


def audit_operational_facts(facts: OperationalFacts, *, now: datetime) -> tuple[str, ...]:
    """Return every invariant failure without mutating operational state."""
    if now.tzinfo is None:
        raise ValueError("operational audit time must be timezone-aware")
    issues = _audit_queue(facts, now)
    if not facts.publication_marker_exists:
        issues.append("latest public release has no successful publication marker")
    if not facts.source_monitor_passed:
        issues.append("latest source monitor did not pass")
    if (
        facts.source_monitor_checked_at is None
        or now - facts.source_monitor_checked_at > _SOURCE_STALE_AFTER
    ):
        issues.append("source monitor evidence is older than 8 hours")
    for timer, maximum_delay in _TIMER_MAX_DELAYS.items():
        state, next_run = facts.timer_states.get(timer, ("missing", None))
        if state != "active":
            issues.append(f"{timer} is not active")
        elif next_run is None and (
            timer in facts.running_timers
            or (timer == "busisi-project-image-coverage.timer" and facts.pipeline_busy)
        ):
            continue
        elif next_run is None or next_run - now > maximum_delay:
            issues.append(f"{timer} next run is too far away")
    return tuple(issues)
