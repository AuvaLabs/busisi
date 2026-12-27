from __future__ import annotations

import json
from pathlib import Path

import pytest

from engine.budget_watchdog.source_monitor import (
    SourceMonitorError,
    compare_observations,
    parse_dbm_release_catalog,
    parse_hgab_overview,
    parse_huggingface_metadata,
    review_pcab_transition,
    validate_pcab_baseline_review,
)


def test_parses_hgab_overview_identity() -> None:
    payload = json.dumps(
        {
            "meta": {
                "dataset": "hgab",
                "fiscal_year": 2027,
                "source_commit": "a" * 40,
                "built_at": "2026-10-26T08:46:14.383Z",
            },
            "data": {"datasets": [{"key": "dpwh"}, {"key": "fmr"}]},
        }
    ).encode()

    assert parse_hgab_overview(payload) == {
        "source_commit": "a" * 40,
        "built_at": "2026-10-26T08:46:14.383Z",
        "datasets": ["dpwh", "fmr"],
    }


def test_rejects_hgab_overview_with_wrong_year_or_invalid_commit() -> None:
    for year, commit in ((2026, "a" * 40), (2027, "bad")):
        payload = json.dumps(
            {
                "meta": {
                    "dataset": "hgab",
                    "fiscal_year": year,
                    "source_commit": commit,
                    "built_at": "2026-10-26T08:46:14.383Z",
                },
                "data": {"datasets": [{"key": "dpwh"}]},
            }
        ).encode()
        with pytest.raises(SourceMonitorError):
            parse_hgab_overview(payload)


@pytest.mark.parametrize(
    "value",
    [
        {"meta": [], "data": {}},
        {
            "meta": {
                "dataset": "hgab",
                "fiscal_year": 2027,
                "source_commit": "a" * 40,
                "built_at": "today",
            },
            "data": {"datasets": [{"key": "dpwh"}]},
        },
        {
            "meta": {
                "dataset": "hgab",
                "fiscal_year": 2027,
                "source_commit": "a" * 40,
                "built_at": "2026-10-26T00:00:00Z",
            },
            "data": {"datasets": []},
        },
        {
            "meta": {
                "dataset": "hgab",
                "fiscal_year": 2027,
                "source_commit": "a" * 40,
                "built_at": "2026-10-26T00:00:00Z",
            },
            "data": {"datasets": [{"key": "dpwh"}, {"key": "dpwh"}]},
        },
    ],
)
def test_rejects_malformed_hgab_overview_boundaries(value: dict) -> None:
    with pytest.raises(SourceMonitorError):
        parse_hgab_overview(json.dumps(value).encode())


def _pcab_document(rows: list[list[str]]) -> bytes:
    return json.dumps(
        {
            "page": 1,
            "total": 1,
            "records": len(rows),
            "rows": [{"id": row[0], "cell": row} for row in rows],
        }
    ).encode()


def test_reviews_pcab_expiry_churn_without_hiding_changed_active_rows() -> None:
    reviewed = _pcab_document(
        [
            ["1", "EXPIRED BUILDER", "100", "AMO", "D", "2026-11-04", "1"],
            ["2", "ACTIVE BUILDER", "200", "AMO", "A", "2027-01-01", "1"],
        ]
    )
    observed = _pcab_document(
        [
            ["2", "ACTIVE BUILDER", "200", "AMO", "A", "2027-01-01", "1"],
            ["3", "NEW BUILDER", "300", "AMO", "B", "2028-01-01", "1"],
        ]
    )

    result = review_pcab_transition(
        reviewed,
        observed,
        reviewed_sha256="a" * 64,
        observed_sha256="b" * 64,
        observed_on="2026-11-04",
    )

    assert result["passed"] is True
    assert result["reviewed_records"] == 2
    assert result["observed_records"] == 2
    assert result["removed_expired_records"] == 1
    assert result["removed_active_records"] == 0
    assert result["added_records"] == 1
    assert result["changed_retained_records"] == 0
    assert result["recommended_floor"] == 1


def test_rejects_pcab_transition_with_active_removal_or_changed_row() -> None:
    reviewed = _pcab_document(
        [
            ["1", "ACTIVE BUILDER", "100", "AMO", "D", "2027-01-01", "1"],
            ["2", "STABLE BUILDER", "200", "AMO", "A", "2027-01-01", "1"],
        ]
    )
    observed = _pcab_document(
        [
            ["2", "RENAMED BUILDER", "200", "AMO", "A", "2027-01-01", "1"],
        ]
    )

    result = review_pcab_transition(
        reviewed,
        observed,
        reviewed_sha256="a" * 64,
        observed_sha256="b" * 64,
        observed_on="2026-11-04",
    )

    assert result["passed"] is False
    assert result["removed_active_records"] == 1
    assert result["changed_retained_records"] == 1
    assert result["recommended_floor"] is None


def test_validates_reviewed_pcab_baseline_arithmetic() -> None:
    baseline = {
        "minimum_records": 18576,
        "required_detail_records": [{"record_id": str(value)} for value in range(12)],
        "reviewed_transition": {
            "active_detail_records": 12,
            "added_records": 28,
            "changed_retained_records": 0,
            "observed_on": "2026-11-16",
            "observed_records": 18604,
            "observed_sha256": "a" * 64,
            "removed_active_records": 0,
            "removed_expired_records": 81,
            "reviewed_records": 18657,
            "reviewed_sha256": "b" * 64,
        },
    }

    validate_pcab_baseline_review(baseline)


def test_validates_reviewed_pcab_active_omissions_and_changed_records() -> None:
    baseline = {
        "minimum_records": 18426,
        "required_detail_records": [
            {"record_id": "112411"},
            {"record_id": "130166"},
        ],
        "reviewed_transition": {
            "active_detail_records": 2,
            "added_records": 138,
            "changed_retained_records": 1,
            "observed_on": "2026-11-21",
            "observed_records": 18564,
            "observed_sha256": "a" * 64,
            "removed_active_records": 1,
            "removed_expired_records": 177,
            "reviewed_records": 18604,
            "reviewed_sha256": "b" * 64,
            "verified_active_omission_ids": ["112411"],
            "verified_changed_ids": ["130166"],
        },
    }

    validate_pcab_baseline_review(baseline)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("verified_active_omission_ids", []),
        ("verified_active_omission_ids", ["999999"]),
        ("verified_changed_ids", []),
        ("verified_changed_ids", ["999999"]),
    ],
)
def test_rejects_unverified_pcab_active_or_changed_rows(field: str, value: list[str]) -> None:
    transition = {
        "active_detail_records": 2,
        "added_records": 138,
        "changed_retained_records": 1,
        "observed_on": "2026-11-21",
        "observed_records": 18564,
        "observed_sha256": "a" * 64,
        "removed_active_records": 1,
        "removed_expired_records": 177,
        "reviewed_records": 18604,
        "reviewed_sha256": "b" * 64,
        "verified_active_omission_ids": ["112411"],
        "verified_changed_ids": ["130166"],
    }
    transition[field] = value
    baseline = {
        "minimum_records": 18426,
        "required_detail_records": [
            {"record_id": "112411"},
            {"record_id": "130166"},
        ],
        "reviewed_transition": transition,
    }

    with pytest.raises(SourceMonitorError, match="PCAB baseline review"):
        validate_pcab_baseline_review(baseline)


@pytest.mark.parametrize(
    ("details", "active_ids", "changed_ids"),
    [
        ([{"record_id": "112411"}, {"record_id": "112411"}], ["112411"], ["112411"]),
        ([{"record_id": "not-a-number"}, {"record_id": "130166"}], ["not-a-number"], ["130166"]),
        ([{"record_id": "112411"}, {"record_id": "130166"}], ["112411"], ["112411"]),
        ([{"record_id": "112411"}, {"record_id": "130166"}], ["112411"], ["13x166"]),
        ([{"record_id": "112411"}, {"record_id": "130166"}], ["112411"], "130166"),
    ],
)
def test_rejects_invalid_pcab_review_identity_sets(
    details: list[object],
    active_ids: list[str],
    changed_ids: object,
) -> None:
    baseline = {
        "minimum_records": 18426,
        "required_detail_records": details,
        "reviewed_transition": {
            "active_detail_records": 2,
            "added_records": 138,
            "changed_retained_records": 1,
            "observed_on": "2026-11-21",
            "observed_records": 18564,
            "observed_sha256": "a" * 64,
            "removed_active_records": 1,
            "removed_expired_records": 177,
            "reviewed_records": 18604,
            "reviewed_sha256": "b" * 64,
            "verified_active_omission_ids": active_ids,
            "verified_changed_ids": changed_ids,
        },
    }

    with pytest.raises(SourceMonitorError, match="PCAB baseline review"):
        validate_pcab_baseline_review(baseline)


@pytest.mark.parametrize(
    ("target", "field", "value"),
    [
        ("transition", "active_detail_records", True),
        ("transition", "active_detail_records", 1),
        ("transition", "observed_sha256", "not-a-hash"),
        ("transition", "observed_on", 20261121),
        ("transition", "observed_on", "21 November 2026"),
        ("baseline", "required_detail_records", [None, {"record_id": "130166"}]),
    ],
)
def test_rejects_malformed_pcab_review_metadata(target: str, field: str, value: object) -> None:
    transition: dict[str, object] = {
        "active_detail_records": 2,
        "added_records": 138,
        "changed_retained_records": 1,
        "observed_on": "2026-11-21",
        "observed_records": 18564,
        "observed_sha256": "a" * 64,
        "removed_active_records": 1,
        "removed_expired_records": 177,
        "reviewed_records": 18604,
        "reviewed_sha256": "b" * 64,
        "verified_active_omission_ids": ["112411"],
        "verified_changed_ids": ["130166"],
    }
    baseline: dict[str, object] = {
        "minimum_records": 18426,
        "required_detail_records": [
            {"record_id": "112411"},
            {"record_id": "130166"},
        ],
        "reviewed_transition": transition,
    }
    destination = transition if target == "transition" else baseline
    destination[field] = value

    with pytest.raises(SourceMonitorError, match="PCAB baseline review"):
        validate_pcab_baseline_review(baseline)


def test_rejects_duplicate_verified_pcab_review_ids() -> None:
    baseline = {
        "minimum_records": 18425,
        "required_detail_records": [
            {"record_id": "112411"},
            {"record_id": "130166"},
        ],
        "reviewed_transition": {
            "active_detail_records": 2,
            "added_records": 138,
            "changed_retained_records": 0,
            "observed_on": "2026-11-21",
            "observed_records": 18563,
            "observed_sha256": "a" * 64,
            "removed_active_records": 2,
            "removed_expired_records": 177,
            "reviewed_records": 18604,
            "reviewed_sha256": "b" * 64,
            "verified_active_omission_ids": ["112411", "112411"],
            "verified_changed_ids": [],
        },
    }

    with pytest.raises(SourceMonitorError, match="PCAB baseline review"):
        validate_pcab_baseline_review(baseline)


@pytest.mark.parametrize(
    ("field", "value"),
    [("minimum_records", 18577), ("observed_records", 18605)],
)
def test_rejects_inconsistent_reviewed_pcab_baseline(field: str, value: int) -> None:
    baseline = {
        "minimum_records": 18576,
        "required_detail_records": [{"record_id": str(value)} for value in range(12)],
        "reviewed_transition": {
            "active_detail_records": 12,
            "added_records": 28,
            "changed_retained_records": 0,
            "observed_on": "2026-11-16",
            "observed_records": 18604,
            "observed_sha256": "a" * 64,
            "removed_active_records": 0,
            "removed_expired_records": 81,
            "reviewed_records": 18657,
            "reviewed_sha256": "b" * 64,
        },
    }
    target = baseline if field == "minimum_records" else baseline["reviewed_transition"]
    target[field] = value

    with pytest.raises(SourceMonitorError, match="PCAB baseline review"):
        validate_pcab_baseline_review(baseline)


def test_monitors_reviewed_pcab_detail_only_records() -> None:
    baseline = {
        "datasets": {},
        "dbm_releases": [],
        "dbm_next_releases": [],
        "districts": {"revision": "a", "total": 1},
        "hgab_2027": {"source_commit": "b"},
        "pcab": {
            "minimum_records": 1,
            "required_detail_records": [
                {
                    "record_id": "115834",
                    "firm_name": "ACME BUILDERS",
                    "license_number": "40114",
                    "valid_to": "2028-02-24",
                }
            ],
        },
    }
    observed = {
        "datasets": {},
        "dbm_releases": [],
        "dbm_next_releases": [],
        "districts": {"revision": "a", "total": 1},
        "hgab_2027": {"source_commit": "b"},
        "pcab": {
            "records": 1,
            "detail_records": [
                {
                    "record_id": "115834",
                    "status": "valid",
                    "firm_name": "ACME BUILDERS",
                    "license_number": "40114",
                    "valid_to": "2028-02-24",
                    "sha256": "c" * 64,
                }
            ],
        },
    }

    assert compare_observations(baseline, observed) == ()

    observed["pcab"]["detail_records"][0]["status"] = "expired"
    assert compare_observations(baseline, observed) == (
        "pcab: required detail record 115834 changed",
    )


def test_rejects_missing_or_malformed_pcab_detail_only_records() -> None:
    baseline = {
        "datasets": {},
        "dbm_releases": [],
        "dbm_next_releases": [],
        "districts": {"revision": "a", "total": 1},
        "hgab_2027": {"source_commit": "b"},
        "pcab": {
            "minimum_records": 1,
            "required_detail_records": [{"record_id": "115834"}],
        },
    }
    observed = {
        "datasets": {},
        "dbm_releases": [],
        "dbm_next_releases": [],
        "districts": {"revision": "a", "total": 1},
        "hgab_2027": {"source_commit": "b"},
        "pcab": {"records": 1, "detail_records": []},
    }

    with pytest.raises(SourceMonitorError, match="detail record"):
        compare_observations(baseline, observed)


def test_parses_huggingface_revision_metadata() -> None:
    payload = json.dumps(
        {
            "id": "bettergovph/gaa",
            "sha": "a" * 40,
            "lastModified": "2026-01-29T09:21:01.000Z",
            "private": False,
            "disabled": False,
        }
    ).encode()

    result = parse_huggingface_metadata(payload, "bettergovph/gaa")

    assert result == {
        "dataset_id": "bettergovph/gaa",
        "revision": "a" * 40,
        "last_modified": "2026-01-29T09:21:01.000Z",
    }


def test_rejects_private_disabled_or_malformed_dataset_metadata() -> None:
    for value in (
        {"id": "bettergovph/gaa", "sha": "bad", "lastModified": "today"},
        {
            "id": "bettergovph/gaa",
            "sha": "a" * 40,
            "lastModified": "2026-01-01T00:00:00Z",
            "private": True,
        },
        {"id": "wrong/name", "sha": "a" * 40, "lastModified": "2026-01-01T00:00:00Z"},
    ):
        with pytest.raises(SourceMonitorError):
            parse_huggingface_metadata(json.dumps(value).encode(), "bettergovph/gaa")

    for payload in (b"not json", b"[]"):
        with pytest.raises(SourceMonitorError):
            parse_huggingface_metadata(payload, "bettergovph/gaa")

    for modified in (None, "today"):
        value = {
            "id": "bettergovph/gaa",
            "sha": "a" * 40,
            "lastModified": modified,
        }
        with pytest.raises(SourceMonitorError, match="modification time"):
            parse_huggingface_metadata(json.dumps(value).encode(), "bettergovph/gaa")


def test_rejects_invalid_pcab_transition_date() -> None:
    with pytest.raises(SourceMonitorError, match="ISO format"):
        review_pcab_transition(
            b"{}",
            b"{}",
            reviewed_sha256="a" * 64,
            observed_sha256="b" * 64,
            observed_on="today",
        )


def test_extracts_only_normalized_2026_dbm_release_entries() -> None:
    payload = b"""
    <div id="rlta-panel-2026"><div>
      <a href="/index.php?view=article&amp;id=1&amp;catid=307">January</a>
      <a href="https://www.dbm.gov.ph/index.php?view=article&amp;id=9&amp;catid=307"> September </a>
    </div></div>
    <div id="rlta-panel-2025"><a href="/old">January</a></div>
    """

    records = parse_dbm_release_catalog(payload, 2026)

    assert records == (
        {
            "label": "January",
            "url": "https://www.dbm.gov.ph/index.php?catid=307&id=1&view=article",
        },
        {
            "label": "September",
            "url": "https://www.dbm.gov.ph/index.php?catid=307&id=9&view=article",
        },
    )


def test_tracked_dbm_baseline_includes_the_checked_october_release() -> None:
    baseline_path = (
        Path(__file__).resolve().parents[3]
        / "ops/harness/fixtures/source_monitor_baseline.json"
    )
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))

    assert baseline["dbm_releases"][-1] == {
        "label": "October",
        "url": "https://www.dbm.gov.ph/index.php/status-of-allotment-releases?catid=307&id=4405&view=article",
    }


def test_rejects_missing_or_duplicate_dbm_catalog_entries() -> None:
    with pytest.raises(SourceMonitorError, match="2026"):
        parse_dbm_release_catalog(b"<div id='rlta-panel-2025'></div>", 2026)
    duplicate = b"""
    <div id="rlta-panel-2026">
      <a href="/one">January</a><a href="/two">January</a>
    </div>
    """
    with pytest.raises(SourceMonitorError, match="duplicate"):
        parse_dbm_release_catalog(duplicate, 2026)
    assert parse_dbm_release_catalog(b"<main></main>", 2027, allow_empty=True) == ()
    escaped = b'<div id="rlta-panel-2026"><a href="https://example.com/file">Bad</a></div>'
    with pytest.raises(SourceMonitorError, match="official origin"):
        parse_dbm_release_catalog(escaped, 2026)


def test_pcab_quarantine_is_reviewed_and_never_counts_toward_floor() -> None:
    row = {"record_id": "2", "firm_name": "OTHER", "license_number": "C", "valid_to": "2028-12-14"}
    baseline = {"pcab": {"minimum_records": 10, "quarantined": [row]}}
    observed = {"pcab": {"records": 10, "quarantined": [row]}}
    assert compare_observations(baseline, observed) == ()
    observed["pcab"]["records"] = 9
    observed["pcab"]["quarantined"] = [{**row, "record_id": "3"}]
    assert compare_observations(baseline, observed) == (
        "pcab: records fell below the reviewed floor",
        "pcab: quarantined records changed",
    )
    with pytest.raises(SourceMonitorError, match="quarantined"):
        compare_observations(baseline, {"pcab": {"records": 10, "quarantined": [row, row]}})
    with pytest.raises(SourceMonitorError, match="do not reconcile"):
        compare_observations(
            baseline, {"pcab": {"records": 10, "source_records": 10, "quarantined": [row]}}
        )


def test_compares_observations_without_hiding_added_or_changed_records() -> None:
    baseline = {
        "datasets": {"gaa": {"revision": "a" * 40}},
        "dbm_releases": [{"label": "January", "url": "https://example/1"}],
        "dbm_next_releases": [],
        "districts": {"revision": "b" * 40, "total": 254},
        "pcab": {"minimum_records": 10},
        "hgab_2027": {"source_commit": "d" * 40},
    }
    unchanged = {
        "datasets": {"gaa": {"revision": "a" * 40, "last_modified": "now"}},
        "dbm_releases": [{"label": "January", "url": "https://example/1"}],
        "dbm_next_releases": [],
        "districts": {"revision": "b" * 40, "total": 254, "built_at": "now"},
        "pcab": {"sha256": "c" * 64, "records": 11},
        "hgab_2027": {"source_commit": "d" * 40, "built_at": "now"},
    }
    assert compare_observations(baseline, unchanged) == ()

    changed = {
        **unchanged,
        "dbm_releases": [
            *unchanged["dbm_releases"],
            {"label": "February", "url": "https://example/2"},
        ],
    }
    differences = compare_observations(baseline, changed)
    assert differences == ("dbm_releases: catalogue changed",)

    regressed = {
        **unchanged,
        "pcab": {"sha256": "d" * 64, "records": 9},
    }
    assert compare_observations(baseline, regressed) == (
        "pcab: records fell below the reviewed floor",
    )

    hgab_changed = {
        **unchanged,
        "hgab_2027": {"source_commit": "e" * 40, "built_at": "later"},
    }
    assert compare_observations(baseline, hgab_changed) == ("hgab_2027: source commit changed",)
