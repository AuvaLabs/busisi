import hashlib
import json
import sqlite3
import threading
import time
from dataclasses import asdict
from pathlib import Path

import pytest
from ops.harness import budget_watchdog_project_image_publish as publisher

from engine.budget_watchdog.project_image_release import CoverageRelease, coverage_release_statement


def test_uploads_verified_media_with_bounded_parallelism(monkeypatch, tmp_path) -> None:
    active = 0
    peak = 0
    calls: list[list[str]] = []
    lock = threading.Lock()

    def run(arguments: list[str]) -> None:
        nonlocal active, peak
        with lock:
            active += 1
            peak = max(peak, active)
            calls.append(arguments)
        time.sleep(0.02)
        with lock:
            active -= 1

    monkeypatch.setattr(publisher, "_run", run)
    uploads = [
        (f"project-images/24TEST/{index}.jpg", Path(tmp_path / f"{index}.jpg"))
        for index in range(publisher.R2_UPLOAD_WORKERS + 2)
    ]

    publisher._upload_media(uploads)

    assert peak == publisher.R2_UPLOAD_WORKERS
    assert len(calls) == len(uploads)
    assert all(call[:5] == ["npx", "wrangler", "r2", "object", "put"] for call in calls)
    assert {call[5].removeprefix("busisi-project-evidence/") for call in calls} == {
        key for key, _ in uploads
    }


def test_skips_executor_when_there_is_no_media(monkeypatch) -> None:
    def fail(_arguments: list[str]) -> None:
        raise AssertionError("no upload command should run")

    monkeypatch.setattr(publisher, "_run", fail)

    publisher._upload_media([])


def test_propagates_media_upload_failure(monkeypatch, tmp_path) -> None:
    def fail(_arguments: list[str]) -> None:
        raise RuntimeError("upload failed")

    monkeypatch.setattr(publisher, "_run", fail)

    with pytest.raises(RuntimeError, match="upload failed"):
        publisher._upload_media([("project-images/24TEST/1.jpg", tmp_path / "1.jpg")])


def test_verified_bundle_does_not_require_previously_uploaded_media(tmp_path) -> None:
    sql = "SELECT 1;\n"
    (tmp_path / "project-images.sql").write_text(sql, encoding="utf-8")
    manifest = {
        "coverage_release": {"release_id": "release-1"},
        "media": [
            {
                "archive_key": "project-images/24OLD/old.jpg",
                "byte_size": 123,
                "sha256": "a" * 64,
            }
        ],
        "publish_media": [],
        "sql_sha256": hashlib.sha256(sql.encode()).hexdigest(),
    }
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    loaded, uploads = publisher._load_verified_bundle(tmp_path)

    assert loaded["coverage_release"]["release_id"] == "release-1"
    assert uploads == []


@pytest.fixture
def publication_workspace(monkeypatch, tmp_path):
    publications = tmp_path / "publications"
    cloudflare = tmp_path / "cloudflare"
    migrations = cloudflare / "migrations"
    migrations.mkdir(parents=True)
    (migrations / "0001.sql").write_text("SELECT 1;")
    monkeypatch.setattr(publisher, "PUBLICATIONS", publications)
    monkeypatch.setattr(publisher, "CLOUDFLARE", cloudflare)
    monkeypatch.setattr(publisher, "ARCHIVED_RELEASES", tmp_path, raising=False)
    calls = []
    executed_sql = []

    def run(arguments):
        calls.append(arguments)
        if "execute" in arguments:
            path = next(
                Path(arg.removeprefix("--file=")) for arg in arguments if arg.startswith("--file=")
            )
            executed_sql.append(path.read_text())

    monkeypatch.setattr(publisher, "_run", run)

    def bundle(release_id, sql):
        path = tmp_path / release_id
        path.mkdir()
        release = CoverageRelease(
            release_id,
            "2026-12-18T00:00:00+00:00",
            "a" * 64,
            1,
            1,
            1,
            0,
            0,
            0,
            0,
            0,
            1,
            0,
        )
        release_sql = coverage_release_statement(release) + "\n"
        complete_sql = sql + release_sql
        (path / "project-images.sql").write_text(complete_sql)
        (path / "manifest.json").write_text(
            json.dumps(
                {
                    "coverage_release": asdict(release),
                    "media": [],
                    "publish_media": [],
                    "sql_sha256": hashlib.sha256(complete_sql.encode()).hexdigest(),
                }
            )
        )
        return path

    return publications, migrations, calls, executed_sql, bundle


def _publish_approved(bundle):
    return publisher.publish_bundle(bundle, approved_cloudflare_usage=True)


def test_identical_published_sql_does_not_repeat_database_import(publication_workspace):
    publications, _, calls, executed_sql, bundle = publication_workspace
    _publish_approved(bundle("first", "SELECT 1;\n"))
    _publish_approved(bundle("second", "SELECT 1;\n"))

    assert len(calls) == 3
    assert executed_sql[0].startswith("SELECT 1;")
    assert executed_sql[1].startswith("INSERT OR IGNORE INTO coverage_releases")
    assert "'second'" in executed_sql[1]
    assert "SELECT 1" not in executed_sql[1]
    marker = json.loads((publications / "second.json").read_text())
    assert marker["release_id"] == "second"
    assert marker["reused_sql"] is True


def test_changed_sql_or_migrations_require_database_import(publication_workspace):
    _, migrations, calls, _, bundle = publication_workspace
    _publish_approved(bundle("first", "SELECT 1;\n"))
    _publish_approved(bundle("second", "SELECT 2;\n"))
    (migrations / "0002.sql").write_text("SELECT 2;")
    _publish_approved(bundle("third", "SELECT 2;\n"))

    assert len(calls) == 6


def test_failed_import_prevents_reuse_of_older_successful_hash(publication_workspace, monkeypatch):
    publications, _, calls, _, bundle = publication_workspace
    _publish_approved(bundle("first", "SELECT 1;\n"))

    def fail_import(arguments):
        if "execute" in arguments:
            raise RuntimeError("import interrupted")

    monkeypatch.setattr(publisher, "_run", fail_import)
    with pytest.raises(RuntimeError, match="import interrupted"):
        _publish_approved(bundle("failed", "SELECT 2;\n"))
    assert not (publications / "failed.json").exists()

    monkeypatch.setattr(publisher, "_run", calls.append)
    _publish_approved(bundle("restored", "SELECT 1;\n"))
    assert len(calls) == 4
    marker = json.loads((publications / "restored.json").read_text())
    assert marker["reused_sql"] is False


def test_release_metadata_mismatch_is_rejected(publication_workspace):
    _, _, calls, _, bundle = publication_workspace
    path = bundle("first", "SELECT 1;\n")
    manifest_path = path / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["coverage_release"]["verified_images"] = 2
    manifest_path.write_text(json.dumps(manifest))

    with pytest.raises(ValueError, match="release statement"):
        _publish_approved(path)
    assert calls == []


def coverage_snapshot(note="first", image_status="verified", include_empty=True):
    return (
        "DELETE FROM project_images;\n"  # noqa: S608
        "DELETE FROM project_image_coverage;\n"
        "INSERT INTO project_image_coverage VALUES ('24TEST', 1, 1, 1, "
        f"'verified_exact', '{'a' * 64}', '{'b' * 64}', '2026-12-18', '{note}');\n"
        + (
            "INSERT INTO project_image_coverage VALUES ('24EMPTY', 0, 0, 0, "  # noqa: S608
            f"'no_images', '{'a' * 64}', '{'b' * 64}', '2026-12-18', 'none');\n"
            if include_empty
            else ""
        )
        + f"INSERT INTO project_images VALUES ('{'c' * 64}', '24TEST', '1', 1, "  # noqa: S608
        "'progress', 'available', '2026-12-18', '2026', NULL, NULL, 'not_reported', "
        f"'https://example.test/image', '', '{'d' * 64}', 'image/jpeg', 100, 10, 10, "
        f"'project-images/24TEST/1.jpg', '{image_status}');\n"
    )


def test_coverage_delta_matches_full_replacement(publication_workspace):
    publications, _, calls, executed_sql, bundle = publication_workspace
    old = bundle("a" * 64, coverage_snapshot())
    new = bundle("b" * 64, coverage_snapshot(note="rechecked"))
    _publish_approved(old)
    _publish_approved(new)

    assert len(calls) == 3
    assert "DELETE FROM" not in executed_sql[1]
    assert "INSERT INTO project_images" not in executed_sql[1]
    assert "ON CONFLICT" in executed_sql[1]
    assert "'24EMPTY'" not in executed_sql[1]
    marker = json.loads((publications / ("b" * 64 + ".json")).read_text())
    assert marker["publication_mode"] == "coverage_delta"
    assert marker["coverage_delta_rows"] == 1

    migrations = Path(__file__).resolve().parents[3] / "cloudflare/busisi/migrations"
    with sqlite3.connect(":memory:") as incremental, sqlite3.connect(":memory:") as full:
        for connection in (incremental, full):
            connection.executescript((migrations / "0021_project_images.sql").read_text())
            connection.executescript((migrations / "0022_coverage_automation.sql").read_text())
            connection.execute("PRAGMA foreign_keys=ON")
        incremental.executescript(executed_sql[0])
        incremental.executescript(executed_sql[1])
        full.executescript((new / "project-images.sql").read_text())
        for table, key in (
            ("project_image_coverage", "contract_id"),
            ("project_images", "image_id"),
        ):
            query = f"SELECT * FROM {table} ORDER BY {key}"  # noqa: S608
            assert incremental.execute(query).fetchall() == full.execute(query).fetchall()
        assert incremental.execute("SELECT count(*) FROM coverage_releases").fetchone() == (2,)
        assert incremental.execute("PRAGMA foreign_key_check").fetchall() == []


@pytest.mark.parametrize(
    "snapshot",
    [coverage_snapshot(image_status="quarantine"), coverage_snapshot(include_empty=False)],
)
def test_noncoverage_change_falls_back_to_verified_full_import(publication_workspace, snapshot):
    _, _, calls, executed_sql, bundle = publication_workspace
    _publish_approved(bundle("first", coverage_snapshot()))
    _publish_approved(bundle("second", snapshot))
    assert len(calls) == 4
    assert executed_sql[1].startswith("DELETE FROM project_images;")


def test_new_coverage_row_can_be_inserted_without_rewriting_images(publication_workspace):
    publications, _, calls, executed_sql, bundle = publication_workspace
    _publish_approved(bundle("first", coverage_snapshot(include_empty=False)))
    _publish_approved(bundle("second", coverage_snapshot()))

    assert len(calls) == 3
    assert "'24EMPTY'" in executed_sql[1]
    assert "'24TEST'" not in executed_sql[1]
    marker = json.loads((publications / "second.json").read_text())
    assert marker["coverage_delta_rows"] == 1


def test_corrupted_previous_archive_requires_full_replacement(publication_workspace):
    _, _, calls, executed_sql, bundle = publication_workspace
    old = bundle("first", coverage_snapshot())
    _publish_approved(old)
    (old / "project-images.sql").write_text(coverage_snapshot(note="corrupted"))
    _publish_approved(bundle("second", coverage_snapshot(note="rechecked")))

    assert len(calls) == 4
    assert executed_sql[1].startswith("DELETE FROM project_images;")


def test_invalid_utf8_in_previous_archive_requires_full_replacement(publication_workspace):
    _, _, calls, executed_sql, bundle = publication_workspace
    old = bundle("first", coverage_snapshot())
    _publish_approved(old)
    sql = old / "project-images.sql"
    sql.write_bytes(sql.read_bytes().replace(b"first", b"\xff"))
    _publish_approved(bundle("second", coverage_snapshot(note="rechecked")))

    assert len(calls) == 4
    assert executed_sql[1].startswith("DELETE FROM project_images;")


def test_missing_previous_digest_requires_full_replacement(publication_workspace):
    publications, _, calls, executed_sql, bundle = publication_workspace
    _publish_approved(bundle("first", coverage_snapshot()))
    marker = publications / "first.json"
    record = json.loads(marker.read_text())
    del record["sql_sha256"]
    marker.write_text(json.dumps(record))
    _publish_approved(bundle("second", coverage_snapshot(note="rechecked")))

    assert len(calls) == 4
    assert executed_sql[1].startswith("DELETE FROM project_images;")


def test_retry_when_no_new_coverage_rows_are_due(publication_workspace, monkeypatch):
    publications, _, calls, _, bundle = publication_workspace
    _publish_approved(bundle("first", coverage_snapshot()))
    candidate = bundle("second", coverage_snapshot(note="rechecked"))
    original_run = publisher._run

    def interrupted(arguments):
        if "execute" in arguments:
            raise RuntimeError("import interrupted")

    monkeypatch.setattr(publisher, "_run", interrupted)
    with pytest.raises(RuntimeError, match="import interrupted"):
        _publish_approved(candidate)
    assert (publications / "database-import.pending").exists()

    monkeypatch.setattr(publisher, "_run", original_run)
    assert (
        publisher.resume_pending_publication(candidate, "second", approved_cloudflare_usage=True)
        == "second"
    )
    assert len(calls) == 4
    assert not (publications / "database-import.pending").exists()
    assert publisher.resume_pending_publication(candidate, "second") is None
    assert len(calls) == 4


def test_unapproved_publication_issues_no_cloudflare_commands(publication_workspace):
    publications, _, calls, _, bundle = publication_workspace
    candidate = bundle("unapproved", coverage_snapshot())

    with pytest.raises(PermissionError, match="approval"):
        publisher.publish_bundle(candidate)
    assert calls == []
    assert not (publications / "database-import.pending").exists()
    assert not (publications / "unapproved.json").exists()
