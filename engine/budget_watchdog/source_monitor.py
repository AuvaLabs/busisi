"""Deterministic parsing and drift comparison for regularly checked sources."""

from __future__ import annotations

import json
import re
from datetime import date, datetime
from html.parser import HTMLParser
from typing import Any
from urllib.parse import parse_qsl, urlencode, urljoin, urlparse, urlunparse

from engine.budget_watchdog.pcab import parse_pcab_regular_licenses

_GIT_SHA = re.compile(r"^[0-9a-f]{40}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_DBM_ORIGIN = "https://www.dbm.gov.ph"
_HGAB_FISCAL_YEAR = 2027


class SourceMonitorError(ValueError):
    """Raised when a monitored source cannot support a safe comparison."""


def review_pcab_transition(
    reviewed_payload: bytes,
    observed_payload: bytes,
    *,
    reviewed_sha256: str,
    observed_sha256: str,
    observed_on: str,
    quarantine_invalid_numbers: bool = False,
) -> dict[str, Any]:
    """Classify a PCAB count drop using two fully validated archived snapshots."""
    try:
        comparison_date = date.fromisoformat(observed_on)
    except ValueError as exc:
        raise SourceMonitorError("PCAB transition date must use ISO format") from exc
    reviewed = parse_pcab_regular_licenses(
        reviewed_payload,
        retrieved_on=comparison_date,
        source_sha256=reviewed_sha256,
    )
    observed = parse_pcab_regular_licenses(
        observed_payload,
        retrieved_on=comparison_date,
        source_sha256=observed_sha256,
        quarantine_invalid_numbers=quarantine_invalid_numbers,
    )

    def by_record(snapshot: Any) -> dict[str, tuple[Any, ...]]:
        return {
            item.record_id: (
                item.firm_name,
                item.license_number,
                item.amo,
                item.category,
                item.valid_to,
                item.gov_infra,
            )
            for licenses in snapshot.licenses_by_number.values()
            for item in licenses
        }

    reviewed_rows = by_record(reviewed)
    observed_rows = by_record(observed)
    removed_ids = sorted(reviewed_rows.keys() - observed_rows.keys())
    added_ids = sorted(observed_rows.keys() - reviewed_rows.keys())
    retained_ids = reviewed_rows.keys() & observed_rows.keys()
    removed_expired = [
        record_id for record_id in removed_ids if reviewed_rows[record_id][4] <= comparison_date
    ]
    removed_active = sorted(set(removed_ids) - set(removed_expired))
    changed = sorted(
        record_id
        for record_id in retained_ids
        if reviewed_rows[record_id] != observed_rows[record_id]
    )
    passed = not removed_active and not changed and not observed.quarantined
    return {
        "passed": passed,
        "observed_on": comparison_date.isoformat(),
        "reviewed_sha256": reviewed_sha256,
        "observed_sha256": observed_sha256,
        "reviewed_records": reviewed.record_count,
        "observed_records": observed.record_count,
        "quarantined": observed.quarantine_records(),
        "removed_expired_records": len(removed_expired),
        "removed_active_records": len(removed_active),
        "added_records": len(added_ids),
        "changed_retained_records": len(changed),
        "recommended_floor": reviewed.record_count - len(removed_expired) if passed else None,
        "removed_active_ids": removed_active,
        "changed_retained_ids": changed,
    }


def _review_count(transition: dict[str, Any], field: str) -> int:
    value = transition.get(field)
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise SourceMonitorError("PCAB baseline review counts are invalid")
    return value


def _review_ids(transition: dict[str, Any], field: str, expected_count: int) -> tuple[str, ...]:
    value = transition.get(field, [] if expected_count == 0 else None)
    if (
        not isinstance(value, list)
        or len(value) != expected_count
        or any(not isinstance(item, str) or not item.isdigit() for item in value)
        or len(value) != len(set(value))
    ):
        raise SourceMonitorError("PCAB baseline review verified ids are invalid")
    return tuple(value)


def validate_pcab_baseline_review(pcab: dict[str, Any]) -> None:
    """Reject a reviewed PCAB floor whose saved transition is inconsistent."""

    transition = pcab.get("reviewed_transition")
    details = pcab.get("required_detail_records")
    minimum = pcab.get("minimum_records")
    if not isinstance(transition, dict) or not isinstance(details, list):
        raise SourceMonitorError("PCAB baseline review metadata is missing")
    count_fields = (
        "active_detail_records",
        "added_records",
        "changed_retained_records",
        "observed_records",
        "removed_active_records",
        "removed_expired_records",
        "reviewed_records",
    )
    counts = {field: _review_count(transition, field) for field in count_fields}
    if counts["active_detail_records"] != len(details):
        raise SourceMonitorError("PCAB baseline review detail count is inconsistent")
    detail_ids: set[str] = set()
    for item in details:
        if not isinstance(item, dict):
            raise SourceMonitorError("PCAB baseline review detail ids are invalid")
        record_id = item.get("record_id")
        if not isinstance(record_id, str) or not record_id.isdigit() or record_id in detail_ids:
            raise SourceMonitorError("PCAB baseline review detail ids are invalid")
        detail_ids.add(record_id)
    verified_active = _review_ids(
        transition,
        "verified_active_omission_ids",
        counts["removed_active_records"],
    )
    verified_changed = _review_ids(
        transition,
        "verified_changed_ids",
        counts["changed_retained_records"],
    )
    if (
        not set(verified_active) <= detail_ids
        or not set(verified_changed) <= detail_ids
        or set(verified_active) & set(verified_changed)
    ):
        raise SourceMonitorError("PCAB baseline review verified ids are inconsistent")
    for field in ("reviewed_sha256", "observed_sha256"):
        value = transition.get(field)
        if not isinstance(value, str) or _SHA256.fullmatch(value) is None:
            raise SourceMonitorError("PCAB baseline review hash is invalid")
    observed_on = transition.get("observed_on")
    if not isinstance(observed_on, str):
        raise SourceMonitorError("PCAB baseline review date is invalid")
    try:
        date.fromisoformat(observed_on)
    except ValueError as exc:
        raise SourceMonitorError("PCAB baseline review date is invalid") from exc
    expected_floor = (
        counts["reviewed_records"]
        - counts["removed_expired_records"]
        - counts["removed_active_records"]
    )
    expected_observed = expected_floor + counts["added_records"]
    if minimum != expected_floor or counts["observed_records"] != expected_observed:
        raise SourceMonitorError("PCAB baseline review arithmetic is inconsistent")


def _object(payload: bytes, label: str) -> dict[str, Any]:
    try:
        value = json.loads(payload)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SourceMonitorError(f"{label} must be valid JSON") from exc
    if not isinstance(value, dict):
        raise SourceMonitorError(f"{label} must be a JSON object")
    return value


def parse_huggingface_metadata(payload: bytes, dataset_id: str) -> dict[str, str]:
    """Return stable revision fields from the public Hugging Face dataset API."""
    value = _object(payload, "dataset metadata")
    revision = value.get("sha")
    modified = value.get("lastModified")
    if value.get("id") != dataset_id:
        raise SourceMonitorError("dataset identifier changed")
    if value.get("private") is True or value.get("disabled") is True:
        raise SourceMonitorError("dataset is no longer publicly available")
    if not isinstance(revision, str) or _GIT_SHA.fullmatch(revision) is None:
        raise SourceMonitorError("dataset revision is invalid")
    if not isinstance(modified, str):
        raise SourceMonitorError("dataset modification time is invalid")
    try:
        datetime.fromisoformat(modified.replace("Z", "+00:00"))
    except ValueError as exc:
        raise SourceMonitorError("dataset modification time is invalid") from exc
    return {
        "dataset_id": dataset_id,
        "revision": revision,
        "last_modified": modified,
    }


def parse_hgab_overview(payload: bytes) -> dict[str, Any]:
    """Return stable identity fields from the FY2027 stage-comparison overview."""
    value = _object(payload, "HGAB overview")
    metadata = value.get("meta")
    data = value.get("data")
    if not isinstance(metadata, dict) or not isinstance(data, dict):
        raise SourceMonitorError("HGAB overview metadata is invalid")
    if metadata.get("dataset") != "hgab" or metadata.get("fiscal_year") != _HGAB_FISCAL_YEAR:
        raise SourceMonitorError("HGAB overview identity changed")
    revision = metadata.get("source_commit")
    built_at = metadata.get("built_at")
    if not isinstance(revision, str) or _GIT_SHA.fullmatch(revision) is None:
        raise SourceMonitorError("HGAB source commit is invalid")
    if not isinstance(built_at, str):
        raise SourceMonitorError("HGAB build time is invalid")
    try:
        datetime.fromisoformat(built_at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise SourceMonitorError("HGAB build time is invalid") from exc
    datasets = data.get("datasets")
    if not isinstance(datasets, list) or not datasets:
        raise SourceMonitorError("HGAB overview has no datasets")
    keys = [item.get("key") for item in datasets if isinstance(item, dict)]
    if len(keys) != len(datasets) or not all(isinstance(key, str) and key for key in keys):
        raise SourceMonitorError("HGAB dataset identity is invalid")
    if len(keys) != len(set(keys)):
        raise SourceMonitorError("HGAB overview has duplicate datasets")
    return {"source_commit": revision, "built_at": built_at, "datasets": keys}


def _canonical_dbm_url(value: str) -> str:
    absolute = urljoin(f"{_DBM_ORIGIN}/", value)
    parsed = urlparse(absolute)
    if parsed.scheme != "https" or parsed.hostname != "www.dbm.gov.ph":
        raise SourceMonitorError("DBM catalogue link escaped the official origin")
    query = urlencode(sorted(parse_qsl(parsed.query, keep_blank_values=True)))
    return urlunparse(("https", "www.dbm.gov.ph", parsed.path, "", query, ""))


class _DbmPanelParser(HTMLParser):
    def __init__(self, year: int) -> None:
        super().__init__(convert_charrefs=True)
        self._panel_id = f"rlta-panel-{year}"
        self._active = False
        self._depth = 0
        self._href: str | None = None
        self._text: list[str] = []
        self.records: list[dict[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "div":
            if not self._active and attributes.get("id") == self._panel_id:
                self._active = True
                self._depth = 1
            elif self._active:
                self._depth += 1
        if self._active and tag == "a" and attributes.get("href"):
            self._href = attributes["href"]
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if self._active and tag == "a" and self._href is not None:
            label = " ".join("".join(self._text).split())
            if label:
                self.records.append({"label": label, "url": _canonical_dbm_url(self._href)})
            self._href = None
            self._text = []
        if self._active and tag == "div":
            self._depth -= 1
            if self._depth == 0:
                self._active = False


def parse_dbm_release_catalog(
    payload: bytes, year: int, *, allow_empty: bool = False
) -> tuple[dict[str, str], ...]:
    """Extract stable official article links from one DBM release-year panel."""
    try:
        document = payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SourceMonitorError("DBM release catalogue must be UTF-8") from exc
    parser = _DbmPanelParser(year)
    parser.feed(document)
    records = tuple(parser.records)
    if not records and not allow_empty:
        raise SourceMonitorError(f"DBM release catalogue has no {year} records")
    labels = [record["label"] for record in records]
    if len(labels) != len(set(labels)):
        raise SourceMonitorError("DBM release catalogue has duplicate labels")
    return records


def _pcab_quarantine(value: Any) -> dict[str, tuple[str, str, str]]:
    if not isinstance(value, list):
        raise SourceMonitorError("PCAB quarantined records must be a list")
    records: dict[str, tuple[str, str, str]] = {}
    for item in value:
        if not isinstance(item, dict):
            raise SourceMonitorError("PCAB quarantined record must be an object")
        record_id = item.get("record_id")
        number = item.get("license_number")
        name = item.get("firm_name")
        validity = item.get("valid_to")
        if (
            not isinstance(record_id, str)
            or not record_id.isdigit()
            or record_id in records
            or not isinstance(number, str)
            or not number.strip()
            or number.strip().isdigit()
            or not isinstance(name, str)
            or not name.strip()
            or not isinstance(validity, str)
        ):
            raise SourceMonitorError("PCAB quarantined record identity is invalid")
        try:
            date.fromisoformat(validity)
        except ValueError as exc:
            raise SourceMonitorError("PCAB quarantined record validity is invalid") from exc
        records[record_id] = (name, number, validity)
    return records


def _pcab_detail_records(
    value: Any,
    *,
    observed: bool,
) -> dict[str, tuple[str, str, str, str]]:
    if value is None:
        return {}
    if not isinstance(value, list):
        raise SourceMonitorError("PCAB detail records must be a list")
    records: dict[str, tuple[str, str, str, str]] = {}
    for item in value:
        if not isinstance(item, dict):
            raise SourceMonitorError("PCAB detail record must be an object")
        record_id = item.get("record_id")
        firm_name = item.get("firm_name")
        license_number = item.get("license_number")
        valid_to = item.get("valid_to")
        if (
            not isinstance(record_id, str)
            or not record_id.isdigit()
            or not isinstance(firm_name, str)
            or not firm_name.strip()
            or not isinstance(license_number, str)
            or not license_number.isdigit()
            or not isinstance(valid_to, str)
        ):
            raise SourceMonitorError("PCAB detail record identity is invalid")
        try:
            date.fromisoformat(valid_to)
        except ValueError as exc:
            raise SourceMonitorError("PCAB detail record validity is invalid") from exc
        status = item.get("status", "valid") if observed else "valid"
        if status not in {"valid", "expired", "suspended", "revoked"}:
            raise SourceMonitorError("PCAB detail record status is invalid")
        if record_id in records:
            raise SourceMonitorError("PCAB detail record id is duplicated")
        records[record_id] = (status, firm_name.strip(), license_number, valid_to)
    return records


def _compare_pcab_records(
    baseline_pcab: dict[str, Any], observed_pcab: dict[str, Any]
) -> list[str]:
    required = _pcab_detail_records(baseline_pcab.get("required_detail_records"), observed=False)
    observed = _pcab_detail_records(observed_pcab.get("detail_records"), observed=True)
    differences = []
    expected_quarantine = _pcab_quarantine(baseline_pcab.get("quarantined", []))
    observed_quarantine = _pcab_quarantine(observed_pcab.get("quarantined", []))
    accounted_records = observed_pcab["records"] + len(observed_quarantine)
    if observed_pcab.get("source_records", accounted_records) != accounted_records:
        raise SourceMonitorError("PCAB validated and quarantined records do not reconcile")
    if expected_quarantine != observed_quarantine:
        differences.append("pcab: quarantined records changed")
    if set(required) != set(observed):
        differences.append("pcab: required detail record set changed")
    for record_id in sorted(set(required) & set(observed), key=int):
        if required[record_id] != observed[record_id]:
            differences.append(f"pcab: required detail record {record_id} changed")
    return differences


def compare_observations(baseline: dict[str, Any], observed: dict[str, Any]) -> tuple[str, ...]:
    """Compare only stable source identities and catalogue records."""
    differences: list[str] = []
    baseline_datasets = baseline.get("datasets", {})
    observed_datasets = observed.get("datasets", {})
    if set(baseline_datasets) != set(observed_datasets):
        differences.append("datasets: monitored set changed")
    for key in sorted(set(baseline_datasets) & set(observed_datasets)):
        if baseline_datasets[key].get("revision") != observed_datasets[key].get("revision"):
            differences.append(f"datasets:{key}: revision changed")
    for key in ("dbm_releases", "dbm_next_releases"):
        if baseline.get(key) != observed.get(key):
            differences.append(f"{key}: catalogue changed")
    for key in ("revision", "total"):
        if baseline.get("districts", {}).get(key) != observed.get("districts", {}).get(key):
            differences.append(f"districts: {key} changed")
    if baseline.get("hgab_2027", {}).get("source_commit") != observed.get("hgab_2027", {}).get(
        "source_commit"
    ):
        differences.append("hgab_2027: source commit changed")
    baseline_pcab = baseline.get("pcab", {})
    if baseline_pcab.get("reviewed_transition") is not None:
        validate_pcab_baseline_review(baseline_pcab)
    minimum_pcab_records = baseline_pcab.get("minimum_records")
    observed_pcab_records = observed.get("pcab", {}).get("records")
    if (
        not isinstance(minimum_pcab_records, int)
        or isinstance(minimum_pcab_records, bool)
        or minimum_pcab_records <= 0
    ):
        raise SourceMonitorError("PCAB baseline record floor is invalid")
    if not isinstance(observed_pcab_records, int) or isinstance(observed_pcab_records, bool):
        raise SourceMonitorError("PCAB observed record count is invalid")
    if observed_pcab_records < minimum_pcab_records:
        differences.append("pcab: records fell below the reviewed floor")
    differences.extend(_compare_pcab_records(baseline_pcab, observed["pcab"]))
    return tuple(differences)
