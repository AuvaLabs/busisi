import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from ops.harness import budget_watchdog_senate_monitor as senate_monitor_cli

from engine.budget_watchdog import senate_monitor
from engine.budget_watchdog.senate_monitor import (
    HttpPayload,
    SenateMonitorError,
    run_senate_monitor,
)

ROOT_FOLDER_HTML = b"""
<table><tbody>
<tr class="folder-item portal-library-row" data-folder-id="123">
  <td class="portal-library-name">House Bill No. 10858</td>
  <td data-label="Type">Folder</td><td data-label="Size">-</td><td data-label="Date">-</td>
</tr>
</tbody></table>
"""

ROOT_HTML = b"""
<table><tbody>
<tr class="folder-item portal-library-row" data-folder-id="123">
  <td class="portal-library-name">House Bill No. 10858</td>
  <td data-label="Type">Folder</td><td data-label="Size">-</td><td data-label="Date">-</td>
</tr>
<tr class="portal-library-row">
  <td class="portal-library-name">SEPO Budget Notes: An Assessment of the Macroeconomic and Fiscal Assumptions of the Proposed 2027 National Budget</td>
  <td data-label="Type">Document</td><td data-label="Size">988 B</td>
  <td data-label="Date">-</td><td><a data-file-id="417"></a></td>
</tr>
<tr class="portal-library-row">
  <td class="portal-library-name">SEPO POST-BUDGET BRIEFING HIGHLIGHTS: Summaries of Agency Budget Briefings Conducted by the Senate Committee on Finance</td>
  <td data-label="Type">Document</td><td data-label="Size">8.63 KB</td>
  <td data-label="Date">November 11, 2026</td><td><a data-file-id="423"></a></td>
</tr>
</tbody></table>
"""

EMPTY_ROOT_HTML = b"""
<html><body>
<table><tbody id="court-documents" data-type="Documents" data-offset="0"></tbody></table>
</body></html>
"""

FOLDER_MARKDOWN = b"""Title:

Markdown Content:
1- HB 10858 FOR 3RD READING VOL I-A Document 18 KB October 13, 2026
2- HB 10858 FOR 3RD READING VOL I-B Document 15 KB October 13, 2026
3- HB 10858 FOR 3RD READING VOL I-C Document 9.16 KB October 13, 2026
4-HB 10858 3RD READING VOL II Document 10 KB October 13, 2026
"""

FOLDER_ROWS = (
    ("384", "1- HB 10858 FOR 3RD READING VOL I-A", "18 KB"),
    ("385", "2- HB 10858 FOR 3RD READING VOL I-B", "15 KB"),
    ("386", "3- HB 10858 FOR 3RD READING VOL I-C", "9.16 KB"),
    ("387", "4-HB 10858 3RD READING VOL II", "10 KB"),
)


def _row(record_id: str, title: str, size: str) -> bytes:
    return f"""<tr class="portal-library-row">
      <td class="portal-library-name">{title}</td>
      <td data-label="Type">Document</td><td data-label="Size">{size}</td>
      <td data-label="Date">October 13, 2026</td>
      <td><a data-file-id="{record_id}"></a></td>
    </tr>""".encode()


def _fetcher(*, changed: bool = False):
    def fetch(url: str, headers: dict[str, str]) -> HttpPayload:
        if url.startswith("https://budget-transparency-portal.senate.gov.ph"):
            return HttpPayload(403, url, b"blocked", "text/html")
        if "/public/Documents" in url:
            return HttpPayload(200, url, ROOT_HTML, "text/html")
        if headers.get("X-Return-Format") != "html":
            markdown = FOLDER_MARKDOWN
            if changed:
                markdown += b"Senate Committee Report FY 2027 Document 20 KB November 1, 2026\n"
            return HttpPayload(200, url, markdown, "text/plain")
        offset = int(url.split("offset=", 1)[1].split("&", 1)[0])
        if offset < len(FOLDER_ROWS):
            return HttpPayload(200, url, _row(*FOLDER_ROWS[offset]), "text/html")
        return HttpPayload(
            200,
            url,
            _row("420", "Senate Committee Report FY 2027", "20 KB"),
            "text/html",
        )

    return fetch


def _baseline() -> Path:
    return (
        Path(__file__).resolve().parents[3]
        / "ops"
        / "harness"
        / "fixtures"
        / "senate_2027_catalog.json"
    )


def test_monitor_accepts_unchanged_secondary_catalogue(tmp_path) -> None:
    result = run_senate_monitor(_baseline(), tmp_path, fetch=_fetcher())

    assert result.changed is False
    assert result.direct_status == "blocked"
    assert result.discovery_mode == "secondary_renderer"
    assert result.expected_document_count == 6
    assert result.observed_document_count == 6
    assert result.differences == ()
    assert len(result.response_artifacts) == 3
    assert (tmp_path / "report.json").is_file()


def test_monitor_loads_async_root_listing_when_rendered_page_is_empty(tmp_path) -> None:
    def fetch(url: str, _headers: dict[str, str]) -> HttpPayload:
        if url.startswith("https://budget-transparency-portal.senate.gov.ph"):
            return HttpPayload(403, url, b"blocked", "text/html")
        if "/public/Documents" in url:
            return HttpPayload(200, url, EMPTY_ROOT_HTML, "text/html")
        if "folder=&" in url:
            return HttpPayload(200, url, ROOT_HTML, "text/html")
        return HttpPayload(200, url, FOLDER_MARKDOWN, "text/plain")

    result = run_senate_monitor(_baseline(), tmp_path, fetch=fetch)

    assert result.changed is False
    assert result.observed_document_count == 6
    assert [artifact.name for artifact in result.response_artifacts] == [
        "direct-root.html",
        "secondary-root.html",
        "secondary-root-listing.html",
        "folder-123-listing.md",
    ]


def test_monitor_retains_reviewed_historical_documents_without_expectation(
    tmp_path,
) -> None:
    baseline = json.loads(_baseline().read_text(encoding="utf-8"))
    baseline["monitor_excluded_source_record_ids"] = ["417", "423"]
    baseline_path = tmp_path / "catalog.json"
    baseline_path.write_text(json.dumps(baseline), encoding="utf-8")

    def fetch(url: str, headers: dict[str, str]) -> HttpPayload:
        payload = _fetcher()(url, headers)
        if "/public/Documents" in url and url.startswith("https://r.jina.ai"):
            return HttpPayload(200, url, ROOT_FOLDER_HTML, "text/html")
        return payload

    result = run_senate_monitor(baseline_path, tmp_path / "output", fetch=fetch)

    assert result.changed is False
    assert result.expected_document_count == 4
    assert result.observed_document_count == 4


def test_monitor_quarantines_new_catalogue_records(tmp_path) -> None:
    result = run_senate_monitor(_baseline(), tmp_path, fetch=_fetcher(changed=True))

    assert result.changed is True
    assert result.observed_document_count == 7
    assert len(result.differences) == 1
    assert result.differences[0].startswith("new source record unresolved:")
    assert result.differences[0].endswith(": Senate Committee Report FY 2027")


def test_monitor_reports_missing_or_changed_records(tmp_path) -> None:
    def fetch(url: str, headers: dict[str, str]) -> HttpPayload:
        payload = _fetcher()(url, headers)
        if "/index/file_card" in url and headers.get("X-Return-Format") != "html":
            return HttpPayload(
                200,
                url,
                FOLDER_MARKDOWN.replace(
                    b"3- HB 10858 FOR 3RD READING VOL I-C",
                    b"3- HB 10858 ALTERED TITLE",
                ),
                "text/plain",
            )
        return payload

    result = run_senate_monitor(_baseline(), tmp_path, fetch=fetch)

    assert result.changed is True
    assert result.differences[0] == "missing source record 386"
    assert result.differences[1].startswith("new source record unresolved:")
    assert result.differences[1].endswith(": 3- HB 10858 ALTERED TITLE")


def test_monitor_uses_official_catalogue_when_direct_access_works(tmp_path) -> None:
    def fetch(url: str, _headers: dict[str, str]) -> HttpPayload:
        if "/public/Documents" in url:
            return HttpPayload(200, url, ROOT_HTML, "text/html")
        offset = int(url.split("offset=", 1)[1].split("&", 1)[0])
        content = _row(*FOLDER_ROWS[offset]) if offset < len(FOLDER_ROWS) else b""
        return HttpPayload(200, url, content, "text/html")

    result = run_senate_monitor(_baseline(), tmp_path, fetch=fetch)

    assert result.changed is False
    assert result.direct_status == "available"
    assert result.discovery_mode == "official_direct"
    assert result.observed_document_count == 6
    assert len(result.response_artifacts) == 6


def test_monitor_does_not_rapid_retry_challenge_pages(monkeypatch) -> None:
    calls = 0

    def fetch(url: str, _headers: dict[str, str]) -> HttpPayload:
        nonlocal calls
        calls += 1
        content = b"<title>Just a moment</title> Cloudflare"
        return HttpPayload(200, url, content, "text/html")

    monkeypatch.setattr(senate_monitor.time, "sleep", lambda _seconds: None)
    with pytest.raises(SenateMonitorError, match="challenge") as error:
        senate_monitor._fetch_checked(fetch, "https://r.jina.ai/test", {})

    assert error.value.failure_kind == "bot_challenge"
    assert calls == 1


def test_monitor_uses_official_page_alias_when_primary_render_is_challenged(
    tmp_path,
) -> None:
    def fetch(url: str, headers: dict[str, str]) -> HttpPayload:
        if url.startswith("https://budget-transparency-portal.senate.gov.ph"):
            return HttpPayload(403, url, b"blocked", "text/html")
        if "/public/Documents" in url:
            return HttpPayload(
                200,
                url,
                b"<title>Just a moment</title> Cloudflare challenge",
                "text/html",
            )
        if "/public/documents" in url:
            return HttpPayload(200, url, ROOT_HTML, "text/html")
        if headers.get("X-Return-Format") != "html":
            return HttpPayload(200, url, FOLDER_MARKDOWN, "text/plain")
        raise AssertionError(f"unexpected monitor request: {url}")

    result = run_senate_monitor(_baseline(), tmp_path, fetch=fetch)

    assert result.changed is False
    assert result.discovery_mode == "secondary_renderer_alias"
    assert result.observed_document_count == 6
    assert [artifact.name for artifact in result.response_artifacts] == [
        "direct-root.html",
        "secondary-root-unavailable.html",
        "secondary-root-alias.html",
        "folder-123-listing.md",
    ]


def test_monitor_preserves_exhausted_secondary_response_and_failure_report(
    tmp_path, monkeypatch
) -> None:
    def fetch(url: str, _headers: dict[str, str]) -> HttpPayload:
        if url.startswith("https://budget-transparency-portal.senate.gov.ph"):
            return HttpPayload(403, url, b"blocked", "text/html")
        return HttpPayload(
            200,
            url,
            b"<title>Just a moment</title> Cloudflare challenge",
            "text/html",
        )

    monkeypatch.setattr(senate_monitor.time, "sleep", lambda _seconds: None)

    with pytest.raises(SenateMonitorError, match="challenge"):
        run_senate_monitor(
            _baseline(),
            tmp_path,
            fetch=fetch,
            checked_at=datetime(2026, 11, 16, 8, 0, tzinfo=UTC),
        )

    report = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert report["passed"] is False
    assert report["status"] == "acquisition_failure"
    assert report["direct_status"] == "blocked"
    assert report["discovery_mode"] == "secondary_renderer"
    assert report["expected_document_count"] == 6
    assert report["observed_document_count"] is None
    assert report["failure_kind"] == "bot_challenge"
    assert report["consecutive_failures"] == 1
    assert report["freshness_state"] == "degraded"
    assert report["last_success_at"] == "2026-11-16T07:25:51.439288+00:00"
    assert [item["name"] for item in report["response_artifacts"]] == [
        "direct-root.html",
        "secondary-root-unavailable.html",
        "secondary-root-alias-unavailable.html",
    ]
    assert (tmp_path / "responses" / "secondary-root-unavailable.html").read_bytes() == (
        b"<title>Just a moment</title> Cloudflare challenge"
    )
    assert (
        tmp_path / "responses" / "secondary-root-alias-unavailable.html"
    ).read_bytes() == b"<title>Just a moment</title> Cloudflare challenge"


def test_monitor_records_access_denied_on_secondary_folder(tmp_path) -> None:
    def fetch(url: str, headers: dict[str, str]) -> HttpPayload:
        if "/index/file_card" in url:
            return HttpPayload(401, url, b"Access denied", "text/plain")
        return _fetcher()(url, headers)

    with pytest.raises(SenateMonitorError, match="secondary folder discovery failed"):
        run_senate_monitor(_baseline(), tmp_path, fetch=fetch)

    report = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert report["failure_kind"] == "access_denied"
    assert report["response_artifacts"][-1]["status_code"] == 401


def test_monitor_rejects_a_check_time_without_timezone(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        run_senate_monitor(
            _baseline(),
            tmp_path,
            checked_at=datetime(2026, 11, 16, 8, 0),
        )


def test_monitor_records_forbidden_challenge_without_retry(monkeypatch) -> None:
    calls = 0

    def fetch(url: str, _headers: dict[str, str]) -> HttpPayload:
        nonlocal calls
        calls += 1
        return HttpPayload(
            403,
            url,
            b"<title>Just a moment</title> Cloudflare",
            "text/html",
        )

    monkeypatch.setattr(senate_monitor.time, "sleep", lambda _seconds: None)
    result = senate_monitor._fetch_checked(fetch, "https://example.test", {})

    assert result.status_code == 403
    assert calls == 1


def test_monitor_success_resets_persisted_source_health(tmp_path) -> None:
    previous = {
        "last_success_at": "2026-11-08T00:00:00+00:00",
        "consecutive_failures": 3,
    }

    result = run_senate_monitor(_baseline(), tmp_path, fetch=_fetcher(), previous_report=previous)

    assert result.failure_kind is None
    assert result.freshness_state == "fresh"
    assert result.consecutive_failures == 0
    assert result.last_success_at == result.checked_at


def test_monitor_rejects_empty_secondary_folder_listing(tmp_path) -> None:
    def fetch(url: str, headers: dict[str, str]) -> HttpPayload:
        payload = _fetcher()(url, headers)
        if "/index/file_card" in url:
            return HttpPayload(200, url, b"Markdown Content: no documents", "text/plain")
        return payload

    with pytest.raises(SenateMonitorError, match="contains no documents"):
        run_senate_monitor(_baseline(), tmp_path, fetch=fetch)


class _FakeResponse:
    def __init__(self, *, content: bytes = b"payload", url: str) -> None:
        self.status_code = 200
        self.url = url
        self.headers = {"Content-Type": "text/html; charset=utf-8"}
        self._content = content

    def __enter__(self):
        return self

    def __exit__(self, *_args) -> None:
        return None

    def iter_content(self, chunk_size: int):
        assert chunk_size > 0
        yield self._content


def test_bounded_http_fetcher_accepts_only_allowlisted_origins(monkeypatch) -> None:
    url = "https://r.jina.ai/https://example.test"
    monkeypatch.setattr(
        senate_monitor.requests,
        "get",
        lambda *_args, **_kwargs: _FakeResponse(url=url),
    )

    result = senate_monitor._request(url, {"X-Return-Format": "html"})

    assert result.status_code == 200
    assert result.content == b"payload"
    assert result.media_type == "text/html"
    with pytest.raises(SenateMonitorError, match="allowlist"):
        senate_monitor._request("https://example.test/private", {})


def test_bounded_http_fetcher_rejects_oversize_and_origin_escape(monkeypatch) -> None:
    url = "https://r.jina.ai/test"
    monkeypatch.setattr(
        senate_monitor.requests,
        "get",
        lambda *_args, **_kwargs: _FakeResponse(
            content=b"x" * (senate_monitor.MAX_RESPONSE_BYTES + 1),
            url=url,
        ),
    )
    with pytest.raises(SenateMonitorError, match="size limit"):
        senate_monitor._request(url, {})

    monkeypatch.setattr(
        senate_monitor.requests,
        "get",
        lambda *_args, **_kwargs: _FakeResponse(url="https://example.test/escaped"),
    )
    with pytest.raises(SenateMonitorError, match="escaped"):
        senate_monitor._request(url, {})


def test_cli_preserves_detailed_failure_report(tmp_path, monkeypatch) -> None:
    output = tmp_path / "monitor"
    detailed = {
        "passed": False,
        "status": "acquisition_failure",
        "error": "source blocked",
        "failure_kind": "access_denied",
        "freshness_state": "stale",
        "response_artifacts": [{"name": "blocked.html"}],
    }

    def fail(_baseline: Path, output_dir: Path, *, previous_report=None):
        assert previous_report is None
        output_dir.mkdir(parents=True)
        (output_dir / "report.json").write_text(json.dumps(detailed), encoding="utf-8")
        raise SenateMonitorError("source blocked", failure_kind="access_denied")

    monkeypatch.setattr(senate_monitor_cli, "run_senate_monitor", fail)
    monkeypatch.setattr(
        "sys.argv",
        ["budget_watchdog_senate_monitor.py", "--output", str(output), "--strict"],
    )

    assert senate_monitor_cli.main() == 3
    assert json.loads((output / "report.json").read_text(encoding="utf-8")) == {
        **detailed,
        "monitor_state": "access_blocked",
        "alert_reason": "stale_source",
    }


def test_cli_keeps_degraded_source_outage_nonfatal_and_persists_state(
    tmp_path, monkeypatch
) -> None:
    output = tmp_path / "monitor"
    detailed = {
        "passed": False,
        "status": "acquisition_failure",
        "error": "challenge",
        "failure_kind": "bot_challenge",
        "freshness_state": "degraded",
        "consecutive_failures": 1,
    }

    def fail(_baseline: Path, output_dir: Path, *, previous_report=None):
        assert previous_report is None
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "report.json").write_text(json.dumps(detailed), encoding="utf-8")
        raise SenateMonitorError("challenge", failure_kind="bot_challenge")

    monkeypatch.setattr(senate_monitor_cli, "run_senate_monitor", fail)
    monkeypatch.setattr(
        "sys.argv",
        ["budget_watchdog_senate_monitor.py", "--output", str(output)],
    )

    assert senate_monitor_cli.main() == 0
    assert json.loads((output / "state.json").read_text(encoding="utf-8")) == {
        **detailed,
        "monitor_state": "access_blocked",
        "alert_reason": None,
    }


def test_cli_fails_immediately_for_invalid_source_content(tmp_path, monkeypatch) -> None:
    output = tmp_path / "monitor"
    detailed = {
        "passed": False,
        "status": "acquisition_failure",
        "error": "invalid source content",
        "failure_kind": "validation_error",
        "freshness_state": "degraded",
    }

    def fail(_baseline: Path, output_dir: Path, *, previous_report=None):
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "report.json").write_text(json.dumps(detailed), encoding="utf-8")
        raise SenateMonitorError("invalid source content")

    monkeypatch.setattr(senate_monitor_cli, "run_senate_monitor", fail)
    monkeypatch.setattr(
        "sys.argv",
        ["budget_watchdog_senate_monitor.py", "--output", str(output)],
    )

    assert senate_monitor_cli.main() == 3


@pytest.mark.parametrize("freshness", ["degraded", "stale"])
def test_cli_waits_for_persisted_retry_time(tmp_path, monkeypatch, freshness) -> None:
    output = tmp_path / "monitor"
    output.mkdir()
    state = {
        "checked_at": "2026-11-09T18:00:00+00:00",
        "status": "acquisition_failure",
        "failure_kind": "bot_challenge",
        "freshness_state": freshness,
        "next_check_at": "2999-01-01T00:00:00+00:00",
    }
    (output / "state.json").write_text(json.dumps(state), encoding="utf-8")

    def unexpected(*_args, **_kwargs):
        raise AssertionError("source monitor should respect persisted backoff")

    monkeypatch.setattr(senate_monitor_cli, "run_senate_monitor", unexpected)
    monkeypatch.setattr(
        "sys.argv",
        [
            "budget_watchdog_senate_monitor.py",
            "--output",
            str(output),
            "--respect-backoff",
            "--strict",
        ],
    )

    assert senate_monitor_cli.main() == 0
    report = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assert report["monitor_state"] == "waiting_for_retry"
    assert report["next_check_at"] == state["next_check_at"]
    assert report["freshness_state"] == freshness
    assert report["alert_reason"] is None
    assert "Waiting to retry after access was blocked" in senate_monitor_cli.format_summary(report)
    assert json.loads((output / "state.json").read_text(encoding="utf-8")) == state


@pytest.mark.parametrize(
    ("last_success", "expected_exit", "expected_alert"),
    [
        ("2026-11-16T07:00:00+00:00", 0, None),
        ("2026-11-14T07:00:00+00:00", 3, "stale_source"),
    ],
)
def test_cli_reports_blocked_access_and_retry_with_strict_alerts(
    tmp_path, monkeypatch, last_success, expected_exit, expected_alert
) -> None:
    (tmp_path / "state.json").write_text(
        json.dumps({"last_success_at": last_success}), encoding="utf-8"
    )

    def blocked_fetch(url: str, _headers: dict[str, str]) -> HttpPayload:
        status = 401 if url.startswith(senate_monitor.READER_ORIGIN) else 403
        return HttpPayload(status, url, b"Access denied", "text/plain")

    def check(baseline: Path, output: Path, *, previous_report=None):
        return run_senate_monitor(
            baseline,
            output,
            fetch=blocked_fetch,
            previous_report=previous_report,
            checked_at=datetime(2026, 11, 16, 8, tzinfo=UTC),
        )

    monkeypatch.setattr(senate_monitor_cli, "run_senate_monitor", check)
    monkeypatch.setattr("sys.argv", ["senate-monitor", "--output", str(tmp_path), "--strict"])

    assert senate_monitor_cli.main() == expected_exit
    report = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert report["monitor_state"] == "access_blocked"
    assert report["passed"] is False
    assert report["observed_document_count"] is None
    assert report["alert_reason"] == expected_alert
    summary = senate_monitor_cli.format_summary(report)
    assert "Access blocked" in summary
    assert "Next retry eligible (UTC): `2026-11-16T08:30:00+00:00`" in summary


def test_scheduled_block_alerts_once_and_preserves_stale_status(tmp_path, monkeypatch) -> None:
    def fail(_baseline, output_dir, *, previous_report=None):
        failure = {
            "passed": False,
            "status": "acquisition_failure",
            "failure_kind": "access_denied",
            "freshness_state": "stale",
            "error": "source blocked",
        }
        (output_dir / "report.json").write_text(json.dumps(failure))
        raise SenateMonitorError("source blocked", failure_kind="access_denied")

    monkeypatch.setattr(senate_monitor_cli, "run_senate_monitor", fail)
    monkeypatch.setattr(
        "sys.argv", ["senate-monitor", "--output", str(tmp_path), "--strict", "--respect-backoff"]
    )
    assert senate_monitor_cli.main() == 3
    assert senate_monitor_cli.main() == 0
    report = json.loads((tmp_path / "report.json").read_text())
    assert report["passed"] is False
    assert report["monitor_state"] == "access_blocked"
    assert report["alert_reason"] == "stale_source"
    assert "already reported" in senate_monitor_cli.format_summary(report)
    monkeypatch.setattr("sys.argv", ["senate-monitor", "--output", str(tmp_path), "--strict"])
    assert senate_monitor_cli.main() == 3


def test_cli_alerts_on_catalogue_change_after_backoff(tmp_path, monkeypatch) -> None:
    (tmp_path / "state.json").write_text(
        json.dumps(
            {
                "status": "acquisition_failure",
                "failure_kind": "access_denied",
                "last_success_at": "2026-11-16T07:00:00+00:00",
                "next_check_at": "2026-11-16T07:30:00+00:00",
                "consecutive_failures": 1,
            }
        ),
        encoding="utf-8",
    )

    def check(baseline: Path, output: Path, *, previous_report=None):
        return run_senate_monitor(
            baseline,
            output,
            fetch=_fetcher(changed=True),
            previous_report=previous_report,
            checked_at=datetime(2026, 11, 16, 8, tzinfo=UTC),
        )

    monkeypatch.setattr(senate_monitor_cli, "run_senate_monitor", check)
    monkeypatch.setattr(
        "sys.argv", ["senate-monitor", "--output", str(tmp_path), "--strict", "--respect-backoff"]
    )
    assert senate_monitor_cli.main() == 2
    report = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert report["monitor_state"] == "drift_detected"
    assert report["alert_reason"] == "catalogue_changed"
    assert report["consecutive_failures"] == 0
    assert report["differences"][0].endswith("Senate Committee Report FY 2027")
