"""Publish one verified project-image bundle to private R2 and public D1."""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from engine.budget_watchdog.project_image_release import CoverageRelease, coverage_release_statement
from ops.harness.budget_watchdog_project_image_delta import coverage_delta

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "budget_watchdog"
DEFAULT_BUNDLE = DATA / "project-image-d1-bundle"
PUBLICATIONS = DATA / "project-image-publications"
ARCHIVED_RELEASES = DATA / "project-image-releases"
CLOUDFLARE = ROOT / "cloudflare" / "busisi"
R2_UPLOAD_WORKERS = 6


def _digest(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _load_verified_bundle(bundle: Path) -> tuple[dict[str, Any], list[tuple[str, Path]]]:
    manifest_path = bundle / "manifest.json"
    sql_path = bundle / "project-images.sql"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    release = manifest.get("coverage_release")
    if not isinstance(release, dict) or not isinstance(release.get("release_id"), str):
        raise ValueError("bundle has no gated coverage release")
    if _digest(sql_path) != manifest.get("sql_sha256"):
        raise ValueError("bundle SQL does not match its manifest")
    by_key = {item["archive_key"]: item for item in manifest.get("media", [])}
    uploads = []
    for key in manifest.get("publish_media", []):
        item = by_key.get(key)
        if item is None:
            raise ValueError("publishable media is absent from the bundle manifest")
        path = bundle / "media" / f"{item['sha256']}.jpg"
        if (
            not path.is_file()
            or path.stat().st_size != item["byte_size"]
            or _digest(path) != item["sha256"]
        ):
            raise ValueError("publishable media does not match its manifest")
        uploads.append((key, path))
    return manifest, uploads


def _run(arguments: list[str]) -> None:
    subprocess.run(arguments, cwd=CLOUDFLARE, check=True)  # noqa: S603


def _upload_media(uploads: list[tuple[str, Path]]) -> None:
    def upload(item: tuple[str, Path]) -> None:
        key, path = item
        _run(
            [
                "npx",
                "wrangler",
                "r2",
                "object",
                "put",
                f"busisi-project-evidence/{key}",
                f"--file={path}",
                "--remote",
                "--config",
                "wrangler.jsonc",
            ]
        )

    if not uploads:
        return
    worker_count = min(R2_UPLOAD_WORKERS, len(uploads))
    with ThreadPoolExecutor(max_workers=worker_count) as executor:
        tuple(executor.map(upload, uploads))


def _migration_digest() -> str:
    hasher = hashlib.sha256()
    for migration in sorted((CLOUDFLARE / "migrations").glob("*.sql")):
        hasher.update(migration.name.encode())
        hasher.update(bytes.fromhex(_digest(migration)))
    return hasher.hexdigest()


def _last_publication() -> dict[str, Any]:
    latest = max(
        PUBLICATIONS.glob("*.json"),
        key=lambda path: (path.stat().st_mtime_ns, path.name),
        default=None,
    )
    if latest is None:
        return {}
    document = json.loads(latest.read_text(encoding="utf-8"))
    if not isinstance(document, dict) or document.get("release_id") != latest.stem:
        raise ValueError("latest publication marker is invalid")
    return document


def _snapshot_identity(sql_path: Path, manifest: dict[str, Any]) -> tuple[str, bytes]:
    release = CoverageRelease(**manifest["coverage_release"])
    release_sql = (coverage_release_statement(release) + "\n").encode()
    remaining = sql_path.stat().st_size - len(release_sql)
    if remaining <= 0:
        raise ValueError("bundle is missing its complete data SQL")
    hasher = hashlib.sha256()
    with sql_path.open("rb") as stream:
        while remaining:
            chunk = stream.read(min(1024 * 1024, remaining))
            if not chunk:
                raise ValueError("bundle data SQL ended unexpectedly")
            hasher.update(chunk)
            remaining -= len(chunk)
        if stream.read() != release_sql:
            raise ValueError("bundle release statement does not match its manifest")
    return hasher.hexdigest(), release_sql


def _execute_sql(path: Path) -> None:
    _run(
        [
            "npx",
            "wrangler",
            "d1",
            "execute",
            "busisi-publication",
            "--remote",
            f"--file={path}",
            "--config",
            "wrangler.jsonc",
        ]
    )


def _publish_sql(bundle: Path) -> None:
    _run(
        [
            "npx",
            "wrangler",
            "d1",
            "migrations",
            "apply",
            "busisi-publication",
            "--remote",
            "--config",
            "wrangler.jsonc",
        ]
    )
    _execute_sql(bundle / "project-images.sql")


def _publish_partial_sql(sql: bytes) -> None:
    with tempfile.NamedTemporaryFile(suffix=".sql") as temporary:
        temporary.write(sql)
        temporary.flush()
        _execute_sql(Path(temporary.name))


def _write_marker(marker: Path, document: dict[str, Any]) -> None:
    temporary = marker.with_suffix(".pending")
    temporary.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(marker)


def _publish_locked(bundle: Path, *, approved_cloudflare_usage: bool) -> str:
    manifest, uploads = _load_verified_bundle(bundle)
    release_id = manifest["coverage_release"]["release_id"]
    marker = PUBLICATIONS / f"{release_id}.json"
    pending = PUBLICATIONS / "database-import.pending"
    if marker.is_file() and not pending.exists():
        return release_id

    if not approved_cloudflare_usage:
        raise PermissionError("Cloudflare usage requires explicit approval before publication")
    snapshot_digest, release_sql = _snapshot_identity(bundle / "project-images.sql", manifest)
    migration_digest = _migration_digest()
    previous = _last_publication()
    trusted_previous = (
        not pending.exists()
        and previous.get("snapshot_sql_sha256")
        and isinstance(previous.get("sql_sha256"), str)
        and previous.get("migration_sha256") == migration_digest
    )
    reused_sql = bool(trusted_previous and previous["snapshot_sql_sha256"] == snapshot_digest)
    delta = None
    if trusted_previous and not reused_sql:
        delta = coverage_delta(
            ARCHIVED_RELEASES / previous["release_id"] / "project-images.sql",
            previous["sql_sha256"],
            bundle / "project-images.sql",
            manifest["sql_sha256"],
        )
    _upload_media(uploads)
    # An interrupted import may have changed D1 without producing a success marker.
    pending.touch()
    if reused_sql:
        _publish_partial_sql(release_sql)
        mode = "release_only"
    elif delta is not None:
        _publish_partial_sql(delta[0] + release_sql)
        mode = "coverage_delta"
    else:
        _publish_sql(bundle)
        mode = "full"
    _write_marker(
        marker,
        {
            "release_id": release_id,
            "sql_sha256": manifest["sql_sha256"],
            "snapshot_sql_sha256": snapshot_digest,
            "migration_sha256": migration_digest,
            "uploaded_media": len(uploads),
            "reused_sql": reused_sql,
            "publication_mode": mode,
            "coverage_delta_rows": delta[1] if delta is not None else 0,
        },
    )
    pending.unlink(missing_ok=True)
    return release_id


def publish_bundle(
    bundle: Path = DEFAULT_BUNDLE,
    *,
    approved_cloudflare_usage: bool = False,
) -> str:
    PUBLICATIONS.mkdir(parents=True, exist_ok=True)
    with (PUBLICATIONS / "publication.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _publish_locked(bundle, approved_cloudflare_usage=approved_cloudflare_usage)


def resume_pending_publication(
    bundle: Path,
    release_id: str,
    *,
    approved_cloudflare_usage: bool = False,
) -> str | None:
    """Retry an unpublished or interrupted release even when no tasks are due."""
    marker = PUBLICATIONS / f"{release_id}.json"
    pending = PUBLICATIONS / "database-import.pending"
    if marker.is_file() and not pending.exists():
        return None
    return publish_bundle(bundle, approved_cloudflare_usage=approved_cloudflare_usage)


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bundle", type=Path, default=DEFAULT_BUNDLE)
    parser.add_argument("--approved-cloudflare-usage", action="store_true")
    return parser.parse_args()


def main() -> int:
    options = arguments()
    release_id = publish_bundle(
        options.bundle, approved_cloudflare_usage=options.approved_cloudflare_usage
    )
    print(json.dumps({"passed": True, "release_id": release_id}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
