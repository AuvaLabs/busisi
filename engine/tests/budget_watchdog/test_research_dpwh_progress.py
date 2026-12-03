from datetime import date

import pytest

from engine.budget_watchdog.research_dpwh_progress import (
    check_lamo_bid,
    progress_research_data,
)


def row(contract_id: str, status: str, progress: int, title: str = "A road") -> dict:
    return {
        "contractId": contract_id,
        "infraYear": "2025",
        "description": title,
        "status": status,
        "progress": progress,
        "location": {"region": "Region II", "province": "Sample DEO"},
        "completionDate": None,
    }


def test_counts_contracts_once_and_keeps_title_labels_separate() -> None:
    rows = [
        row("25AA0001", "On-Going", 100, "A road, Phase I, Package 6"),
        row("25AA0002", "Completed", 0, "A bridge"),
        row("25AA0003", "On-Going", 99),
        row("25AA0004", "On-Going", -1),
    ]
    data, cases = progress_research_data(rows, case_ids=("25AA0001", "25AA0003"))
    assert data["totals"]["records"] == 4
    assert data["totals"]["ongoing_at_100"] == 1
    assert data["totals"]["completed_below_100"] == 1
    assert data["totals"]["invalid_progress"] == 1
    assert data["title_labels"]["ongoing_at_100"] == {"phase": 1, "package": 1, "both": 1}
    assert data["regions"][0]["records"] == 4
    assert cases["25AA0003"]["progress"] == "99"
    assert cases["25AA0003"]["mismatch"] is None


def test_rejects_duplicate_contracts_and_missing_case() -> None:
    one = row("25AA0001", "Completed", 100)
    with pytest.raises(ValueError, match="duplicate"):
        progress_research_data([one, one], case_ids=())
    with pytest.raises(ValueError, match="missing"):
        progress_research_data([one], case_ids=("25AA0002",))


def test_preserves_reported_date_without_claiming_acceptance() -> None:
    item = row("25AA0001", "Completed", 0)
    item["completionDate"] = date(2025, 4, 1)
    _, cases = progress_research_data([item], case_ids=("25AA0001",))
    assert cases["25AA0001"]["reported_completion_date"] == "2025-04-01"


def test_bid_extract_rejects_missing_contract_scope() -> None:
    with pytest.raises(ValueError, match="Lamo"):
        check_lamo_bid(b"<html><body>Invitation to Bid 25BJ0015</body></html>")
