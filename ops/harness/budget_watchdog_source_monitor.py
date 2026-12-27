"""Monitor public source revisions and catalogues without auto-publishing drift."""

from __future__ import annotations

import argparse
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from engine.budget_watchdog.acquisition import SourceFetcher
from engine.budget_watchdog.archive import ArtifactArchive
from engine.budget_watchdog.districts import acquire_district_snapshot
from engine.budget_watchdog.pcab import (
    acquire_pcab_license_details,
    acquire_pcab_regular_licenses,
)
from engine.budget_watchdog.source_monitor import (
    SourceMonitorError,
    compare_observations,
    parse_dbm_release_catalog,
    parse_hgab_overview,
    parse_huggingface_metadata,
)
from engine.budget_watchdog.sources import default_source_registry

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_BASELINE = ROOT / "ops" / "harness" / "fixtures" / "source_monitor_baseline.json"
DEFAULT_OUTPUT = ROOT / "data" / "budget_watchdog" / "source-monitor"
DATASETS = {
    "gaa": ("bettergov-gaa-snapshot", "bettergovph/gaa"),
    "delivery": (
        "bettergov-dpwh-snapshot",
        "bettergovph/dpwh-transparency-data",
    ),
    "philgeps": ("bettergov-philgeps-snapshot", "bettergovph/philgeps-data"),
}
DBM_CATALOG_PATH = "/index.php/status-of-allotment-releases"
MONITORED_YEAR = 2026
NEXT_MONITORED_YEAR = 2027
MAX_METADATA_BYTES = 2 * 1024 * 1024
MAX_CATALOG_BYTES = 2 * 1024 * 1024
BASELINE_SCHEMA_VERSION = 5
MAX_PCAB_RESPONSE_BYTES = 4 * 1024 * 1024
KNOWN_DISCOVERY_LIMITS = [
    {
        "source": "Commission on Audit report catalogues",
        "status": "official_source_blocks_unattended_acquisition",
        "effect": (
            "New COA reports require separate discovery and cannot be "
            "auto-published from this monitor."
        ),
    }
]


def _stable_observation(observed: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": BASELINE_SCHEMA_VERSION,
        "datasets": {
            key: {"revision": value["revision"]} for key, value in observed["datasets"].items()
        },
        "dbm_releases": observed["dbm_releases"],
        "dbm_next_releases": observed["dbm_next_releases"],
        "districts": {
            "revision": observed["districts"]["revision"],
            "total": observed["districts"]["total"],
        },
        "pcab": {
            "minimum_records": observed["pcab"]["records"],
            "required_detail_records": [
                {
                    "record_id": item["record_id"],
                    "firm_name": item["firm_name"],
                    "license_number": item["license_number"],
                    "valid_to": item["valid_to"],
                }
                for item in observed["pcab"].get("detail_records", [])
            ],
        },
        "hgab_2027": {
            "source_commit": observed["hgab_2027"]["source_commit"],
        },
        "known_discovery_limits": KNOWN_DISCOVERY_LIMITS,
    }


def _detail_record_ids(baseline: dict[str, Any] | None) -> tuple[str, ...]:
    if baseline is None:
        return ()
    records = baseline.get("pcab", {}).get("required_detail_records", [])
    if not isinstance(records, list):
        raise SourceMonitorError("PCAB required detail records must be a list")
    record_ids = tuple(
        item.get("record_id") if isinstance(item, dict) else None for item in records
    )
    if any(not isinstance(item, str) or not item.isdigit() for item in record_ids):
        raise SourceMonitorError("PCAB required detail record id is invalid")
    if len(record_ids) != len(set(record_ids)):
        raise SourceMonitorError("PCAB required detail record id is duplicated")
    return tuple(item for item in record_ids if isinstance(item, str))


def _observe(
    *,
    now: datetime,
    archive: ArtifactArchive,
    pcab_detail_record_ids: tuple[str, ...] = (),
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    registry = default_source_registry()
    metadata_fetcher = SourceFetcher(
        registry, max_response_bytes=MAX_METADATA_BYTES, max_attempts=3
    )
    artifacts: list[dict[str, Any]] = []
    datasets: dict[str, Any] = {}
    for key, (source_id, dataset_id) in DATASETS.items():
        acquisition = metadata_fetcher.fetch(
            source_id, f"/api/datasets/{dataset_id}", retrieved_at=now
        )
        artifact = archive.store(acquisition)
        datasets[key] = parse_huggingface_metadata(acquisition.payload, dataset_id)
        artifacts.append(
            {
                "source": key,
                "sha256": artifact.sha256,
                "byte_size": artifact.byte_size,
            }
        )

    catalogue = SourceFetcher(registry, max_response_bytes=MAX_CATALOG_BYTES, max_attempts=3).fetch(
        "dbm-saaodb", DBM_CATALOG_PATH, retrieved_at=now
    )
    catalogue_artifact = archive.store(catalogue)
    releases = parse_dbm_release_catalog(catalogue.payload, MONITORED_YEAR)
    next_releases = parse_dbm_release_catalog(
        catalogue.payload, NEXT_MONITORED_YEAR, allow_empty=True
    )
    artifacts.append(
        {
            "source": "dbm_release_catalogue",
            "sha256": catalogue_artifact.sha256,
            "byte_size": catalogue_artifact.byte_size,
        }
    )

    hgab = metadata_fetcher.fetch(
        "bettergov-budget", "/api/v1/hgab/2027", retrieved_at=now
    )
    hgab_artifact = archive.store(hgab)
    hgab_overview = parse_hgab_overview(hgab.payload)
    artifacts.append(
        {
            "source": "hgab_2027",
            "sha256": hgab_artifact.sha256,
            "byte_size": hgab_artifact.byte_size,
        }
    )

    district_artifacts, districts = acquire_district_snapshot(
        metadata_fetcher, archive, retrieved_at=now
    )
    artifacts.extend(
        {
            "source": f"districts:{index}",
            "sha256": artifact.sha256,
            "byte_size": artifact.byte_size,
        }
        for index, artifact in enumerate(district_artifacts)
    )

    pcab_fetcher = SourceFetcher(
        registry,
        max_response_bytes=MAX_PCAB_RESPONSE_BYTES,
        max_attempts=3,
    )
    pcab_artifact, pcab = acquire_pcab_regular_licenses(
        pcab_fetcher, archive, retrieved_at=now, quarantine_invalid_numbers=True
    )
    artifacts.append(
        {
            "source": "pcab",
            "sha256": pcab_artifact.sha256,
            "byte_size": pcab_artifact.byte_size,
        }
    )
    detail_artifacts, detail_records = acquire_pcab_license_details(
        pcab_fetcher,
        archive,
        pcab_detail_record_ids,
        retrieved_at=now,
    )
    artifacts.extend(
        {
            "source": f"pcab_detail:{detail.record_id}",
            "sha256": artifact.sha256,
            "byte_size": artifact.byte_size,
        }
        for artifact, detail in zip(detail_artifacts, detail_records, strict=True)
    )
    observed = {
        "datasets": datasets,
        "dbm_releases": list(releases),
        "dbm_next_releases": list(next_releases),
        "districts": {
            "revision": districts.source_commit,
            "built_at": districts.source_built_at,
            "total": districts.district_count,
            "offices": districts.office_count,
        },
        "pcab": {
            "sha256": pcab.source_sha256,
            "records": pcab.record_count,
            "source_records": pcab.record_count + len(pcab.quarantined),
            "quarantined": pcab.quarantine_records(),
            "retrieved_on": pcab.retrieved_on.isoformat(),
            "detail_records": [
                {
                    "record_id": item.record_id,
                    "status": item.status,
                    "firm_name": item.firm_name,
                    "license_number": item.license_number,
                    "valid_to": item.valid_to.isoformat(),
                    "sha256": item.source_sha256,
                }
                for item in detail_records
            ],
        },
        "hgab_2027": hgab_overview,
    }
    return observed, artifacts


def _write_report(output: Path, now: datetime, report: dict[str, Any]) -> Path:
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    run_dir = output / "runs" / stamp
    run_dir.mkdir(parents=True, exist_ok=False)
    report_path = run_dir / "report.json"
    document = json.dumps(report, indent=2, sort_keys=True) + "\n"
    report_path.write_text(document, encoding="utf-8")
    output.mkdir(parents=True, exist_ok=True)
    (output / "latest.json").write_text(document, encoding="utf-8")
    return report_path


def run_monitor(
    baseline_path: Path,
    output: Path,
    *,
    write_baseline: bool = False,
) -> tuple[dict[str, Any], int]:
    now = datetime.now(UTC)
    try:
        baseline = (
            json.loads(baseline_path.read_text(encoding="utf-8"))
            if baseline_path.is_file()
            else None
        )
        observed, artifacts = _observe(
            now=now,
            archive=ArtifactArchive(output / "archive"),
            pcab_detail_record_ids=_detail_record_ids(baseline),
        )
        stable = _stable_observation(observed)
        if write_baseline:
            if observed["pcab"]["quarantined"]:
                raise SourceMonitorError("PCAB quarantined records require individual review")
            baseline_path.parent.mkdir(parents=True, exist_ok=True)
            baseline_path.write_text(
                json.dumps(stable, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
        if baseline is None:
            raise SourceMonitorError("source monitor baseline does not exist")
        differences = compare_observations(baseline, observed)
        report = {
            "passed": not differences,
            "status": "drift_detected" if differences else "unchanged",
            "checked_at": now.isoformat(),
            "differences": list(differences),
            "observed": observed,
            "artifacts": artifacts,
            "known_discovery_limits": stable["known_discovery_limits"],
        }
        code = 2 if differences else 0
    except Exception as exc:
        report = {
            "passed": False,
            "status": "acquisition_or_validation_failure",
            "checked_at": now.isoformat(),
            "error": str(exc),
            "differences": ["A monitored source could not be acquired or validated."],
            "observed": {},
            "known_discovery_limits": KNOWN_DISCOVERY_LIMITS,
        }
        code = 3
    report["report_path"] = str(_write_report(output, now, report))
    return report, code


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--write-baseline", action="store_true")
    parser.add_argument("--reset-output", action="store_true")
    return parser.parse_args()


def main() -> int:
    options = arguments()
    if options.reset_output:
        shutil.rmtree(options.output, ignore_errors=True)
    report, code = run_monitor(
        options.baseline, options.output, write_baseline=options.write_baseline
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
