"""Calculate safe coverage-only updates between verified publication bundles."""

from __future__ import annotations

import hashlib
import re
import sqlite3
from pathlib import Path

_RESET = b"DELETE FROM project_images;\nDELETE FROM project_image_coverage;\n"
_COVERAGE_KEY = re.compile(rb"^INSERT INTO project_image_coverage VALUES \('([^']+)',")
_IMAGE_PREFIX = b"INSERT INTO project_images VALUES ("
_RELEASE_PREFIX = b"INSERT OR IGNORE INTO coverage_releases VALUES ("
_UPSERT = (
    b" ON CONFLICT(contract_id) DO UPDATE SET "
    b"summary_count=excluded.summary_count, endpoint_count=excluded.endpoint_count, "
    b"has_images=excluded.has_images, state=excluded.state, "
    b"detail_sha256=excluded.detail_sha256, list_sha256=excluded.list_sha256, "
    b"retrieved_at=excluded.retrieved_at, note=excluded.note;\n"
)


def _read_snapshot(path: Path, expected_sha256: str) -> tuple[dict[bytes, bytes], str] | None:
    """Recognize only the ordered, single-line statements from the bundle builder."""
    coverage = {}
    images = hashlib.sha256()
    complete = hashlib.sha256()
    in_images = False
    with path.open("rb") as stream:
        header = stream.read(len(_RESET))
        if header != _RESET:
            return None
        complete.update(header)
        for line in stream:
            complete.update(line)
            if line.startswith(_RELEASE_PREFIX):
                if stream.read(1) or complete.hexdigest() != expected_sha256:
                    return None
                return coverage, images.hexdigest()
            if line.startswith(_IMAGE_PREFIX) and line.endswith(b");\n"):
                in_images = True
                images.update(line)
                continue
            key = _COVERAGE_KEY.match(line)
            if in_images or key is None or not line.endswith(b");\n"):
                return None
            if key[1] in coverage or not sqlite3.complete_statement(line.decode("utf-8")):
                return None
            coverage[key[1]] = line
    return None


def coverage_delta(
    previous_path: Path,
    previous_sha256: str,
    current_path: Path,
    current_sha256: str,
) -> tuple[bytes, int] | None:
    """Return coverage upserts only when every old key and every image is retained."""
    if not previous_path.is_file():
        return None
    try:
        previous = _read_snapshot(previous_path, previous_sha256)
        current = _read_snapshot(current_path, current_sha256)
    except (OSError, UnicodeDecodeError):
        return None
    if previous is None or current is None:
        return None
    old_coverage, old_images = previous
    new_coverage, new_images = current
    if old_images != new_images or not old_coverage.keys() <= new_coverage.keys():
        return None
    rows = [
        line[:-2] + _UPSERT for key, line in new_coverage.items() if old_coverage.get(key) != line
    ]
    return b"".join(rows), len(rows)
