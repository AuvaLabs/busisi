"""Rebuild the DPWH progress article from its two saved sources."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow.parquet as pq
from engine.budget_watchdog.research_dpwh_progress import (
    BID_SHA,
    DELIVERY_SHA,
    SLUG,
    YEARS,
    build_progress_release,
    check_lamo_bid,
    progress_research_data,
)
from engine.budget_watchdog.research_editor import (
    verify_published_package,
    write_research_release,
)

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / "data/budget_watchdog/archive"
OUTPUT = ROOT / f"cloudflare/busisi/public/data/research/{SLUG}/v1"
COLUMNS = [
    "contractId",
    "infraYear",
    "description",
    "status",
    "progress",
    "location",
    "completionDate",
]
EXPECTED_CASES = {
    "25OB0135": ("LABASAN RIVER (EAST BANK), PHASE 1, PACKAGE 4", "On-Going", "99.71", None),
    "25OB0136": ("LABASAN RIVER (EAST BANK), PHASE 1, PACKAGE 5", "On-Going", "100.0", None),
    "25OB0137": ("LABASAN RIVER (EAST BANK), PHASE 1, PACKAGE 6", "On-Going", "100.0", None),
    "24HA0162": ("(PHASE II), BARANGAY BUNGAHAN", "Completed", "0.0", "2025-06-10"),
    "25BJ0015": ("LAMO BR. (B01256LZ)", "Completed", "0.0", "2025-04-01"),
}


def _checked_blob(archive: Path, sha: str) -> Path:
    path = archive / "blobs" / sha
    with path.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != sha:
            raise ValueError(f"archived source failed authentication: {sha}")
    return path


def _validate_controls(data: dict, cases: dict) -> None:
    expected = {
        "records": 56_887,
        "ongoing_at_100": 5_744,
        "completed_below_100": 7,
        "invalid_progress": 2,
    }
    if data["totals"] != expected:
        raise ValueError(f"DPWH progress control totals changed: {data['totals']}")
    labels = data["title_labels"]
    if labels != {
        "ongoing_at_100": {"phase": 303, "package": 228, "both": 9},
        "completed_below_100": {"phase": 2, "package": 0, "both": 0},
    }:
        raise ValueError(f"DPWH progress title controls changed: {labels}")
    for totals in (data["regions"], data["years"]):
        if {key: sum(item[key] for item in totals) for key in expected} != expected:
            raise ValueError("DPWH progress groups do not reconcile with control totals")
    for contract_id, (title, status, progress, completion) in EXPECTED_CASES.items():
        row = cases[contract_id]
        actual = (row["status"], row["progress"], row["reported_completion_date"])
        if title not in row["title"] or actual != (status, progress, completion):
            raise ValueError(f"DPWH progress case changed: {contract_id}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    delivery = _checked_blob(args.archive, DELIVERY_SHA)
    check_lamo_bid(_checked_blob(args.archive, BID_SHA).read_bytes())
    rows = pq.read_table(delivery, columns=COLUMNS, filters=[("infraYear", "in", YEARS)])
    data, cases = progress_research_data(rows.to_pylist())
    _validate_controls(data, cases)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=OUTPUT.parent) as workspace:
        stage = Path(workspace) / "package"
        manifest = write_research_release(build_progress_release(data, cases), stage)
        if OUTPUT.exists():
            if verify_published_package(OUTPUT) != manifest:
                raise ValueError("research v1 already exists with different contents")
        else:
            stage.rename(OUTPUT)
    print(json.dumps({"package_sha256": manifest["package_sha256"], "controls": data["totals"]}))


if __name__ == "__main__":
    main()
