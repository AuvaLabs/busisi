"""Build or verify the versioned FY2027 House-to-Senate publication from saved bytes."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import shutil
import subprocess  # noqa: S404
from collections import Counter
from pathlib import Path
from typing import Any
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from engine.budget_watchdog.senate_third_reading import (
    HOUSE_PREFIX,
    HOUSE_VOLUMES,
    SENATE_PREFIX,
    Cell,
    HouseLine,
    PdfPage,
    centavos,
    compare_project,
    page_link,
    pesos,
    printed_control,
)

FISCAL_YEAR = 2027
ANNEX_A_ROUNDING_PESOS = -1000
DATA = Path("data/budget_watchdog")
PUBLIC = Path("cloudflare/busisi/public/data/budget/fy2027-senate-third-reading/v1")
SOURCE_URL = "https://budget.bettergov.ph/senate/2027/data"
SOURCE_ZIP = (
    "https://budget-assets.bettergov.ph/senate/2027/r3/downloads/senate-2027-r3-dataset.zip"
)
ZIP_SHA256 = "882378e11e46ebfcebcbe532c129688a32d2bf428ce57164a914727c04f9d622"
HOUSE_MANIFEST_SHA256 = "0a744d6334a777a2d05440d646563142855e3db4c2f0adac1bc2c03695afbc49"
TABLE_COUNTS = {
    "projects": 21972,
    "annex-a": 4811,
    "general-summary": 451,
    "provisions": 274,
}
PROGRAM_LABELS = {
    "dpwh": "DPWH infrastructure",
    "fmr": "Farm-to-market roads",
    "hfep": "DOH health facilities",
    "nia": "NIA irrigation",
}
COMPARISON_README = """Busisi · FY2027 House to Senate budget comparison · HB 10858

Sources: the Senate's third-reading budget PDFs and the House's third-reading
bill, accessed through BetterGov Budget. The values are proposed appropriations.
One peso equals 100 centavos. A blank amount means that side of the comparison
has no value recorded for that row. A zero is an actual reported zero.

projects.csv: Busisi's checks matched the House baseline and checked the start of each printed
title and the positive amount against the cited PDF page. These are page-level
checks, and a page can contain more than one amount. Open the cited page and read the full entry before quoting
it. If the Senate annex is silent, the comparison carries the House amount
forward and leaves the Senate link blank. Possible identity matches and rows
with unresolved source references are held out.

annex-a.csv and general-summary.csv: the printed series contain totals and
subtotals as well as detail rows. Do not add the rows together. Two entries
in Annex A page 178 differ by ₱1,000 when their displayed increase and decrease
are added. The published columns are preserved, with those entries marked.
provisions.csv: changes to written budget rules. Three House citations link to
the volume and give the printed page separately.

Read the source notes and scope at https://busisi.org/budget-trail/#senate-third-reading.
"""


def checked_bytes(path: Path, digest: str, size: int | None = None) -> bytes:
    payload = path.read_bytes()
    assert_digest(payload, digest, path.name, size)
    return payload


def assert_digest(payload: bytes, digest: str, label: str, size: int | None = None) -> None:
    if (size is not None and len(payload) != size) or hashlib.sha256(payload).hexdigest() != digest:
        raise ValueError(f"source checksum or byte count changed: {label}")


def load_archive(root: Path) -> tuple[dict[str, list[dict[str, str]]], list[dict[str, Any]]]:
    payload = checked_bytes(root / "dataset.zip", ZIP_SHA256)
    with ZipFile(io.BytesIO(payload)) as source:
        folder = "senate-2027-r3-dataset/"
        manifest = json.loads(source.read(folder + "manifest.json"))
        if manifest["version"] != "r3" or "10858" not in manifest["title"]:
            raise ValueError("wrong Senate source edition")
        files = {entry["file"]: entry for entry in manifest["files"]}
        tables = {}
        for key, count in TABLE_COUNTS.items():
            file = f"senate-2027-r3-{key}.csv"
            raw = source.read(folder + file)
            assert_digest(raw, files[file]["sha256"], file, files[file]["bytes"])
            rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline="")))
            if len(rows) != count or any(None in row or None in row.values() for row in rows):
                raise ValueError(f"row count or schema mismatch in {file}")
            tables[key] = rows
    return tables, manifest["sources"]


def pdf_text(path: Path) -> list[str]:
    executable = shutil.which("pdftotext")
    if not executable:
        raise RuntimeError("Poppler pdftotext is required to check the printed source files")
    result = subprocess.run(  # noqa: S603
        [executable, "-layout", str(path.resolve()), "-"],
        capture_output=True,
        check=True,
        timeout=120,
    )
    pages = result.stdout.decode().split("\f")
    if not pages[:-1] or pages[-1]:
        raise ValueError(f"could not read PDF pages for {path.name}")
    return pages[:-1]


def load_senate_pdfs(root: Path, sources: list[dict[str, Any]]) -> dict[str, list[str]]:
    pages = {}
    for entry in sources:
        key = entry["key"]
        if not re.fullmatch(r"senate-r3-(?:general-summary|annex-[ab][1-7]?[abc]?)", key):
            raise ValueError(f"unexpected Senate source key: {key}")
        if key in pages or entry["url"] != f"{SENATE_PREFIX}{key}.pdf":
            raise ValueError(f"unexpected Senate source URL or duplicate: {key}")
        path = root / f"{key}.pdf"
        if not checked_bytes(path, entry["sha256"], entry["bytes"]).startswith(b"%PDF-"):
            raise ValueError(f"expected a PDF for {key}")
        pages[key] = pdf_text(path)
    return pages


def load_house(root: Path) -> tuple[dict[tuple[str, str], HouseLine], dict[str, list[str]]]:
    manifest = json.loads(checked_bytes(root / "snapshot-manifest.json", HOUSE_MANIFEST_SHA256))
    baseline = {}
    for entry in manifest["pages"]:
        page = json.loads(checked_bytes(root / entry["path"], entry["sha256"]))
        program = entry["dataset"]
        if page["meta"]["fiscal_year"] != FISCAL_YEAR or page["meta"]["dataset_key"] != program:
            raise ValueError("unexpected House baseline fiscal year or stage")
        # Ancillary API views default to the second reading. Use the third-reading
        # column exclusively and check its citations against volume I-B.
        for row in page["data"]["rows"]:
            amount = row["hgab3_php"]
            if amount is None:
                continue
            key = (program, row["id"])
            if key in baseline or type(amount) is not int or amount < 0:
                raise ValueError(f"duplicate or invalid House line: {key}")
            baseline[key] = HouseLine(
                row["title"],
                amount,
                row["hgab3_doc"],
                row["hgab3_page"],
                row["held"],
            )
    volumes = {}
    for entry in manifest["documents"]:
        if entry["key"] in HOUSE_VOLUMES.values():
            path = root / "documents" / f"{entry['key']}.pdf"
            checked_bytes(path, entry["sha256"], entry["byte_size"])
            volumes[entry["key"]] = pdf_text(path)
    return baseline, volumes


def on_page(
    pdfs: dict[str, list[PdfPage]],
    document: str,
    page: str,
    title: str,
    amount: str,
) -> bool:
    if not page:
        return True
    pages = pdfs[document]
    number = int(page)
    if not 1 <= number <= len(pages):
        raise ValueError(f"out-of-range PDF page {document} {page}")
    return pages[number - 1].supports(title, amount)


def project_rows(
    rows: list[dict[str, str]],
    house: dict[tuple[str, str], HouseLine],
    pages: dict[str, list[str]],
) -> list[dict[str, Cell]]:
    pdfs = {key: [PdfPage.from_text(page) for page in pdf] for key, pdf in pages.items()}
    used_house = set()
    ids = set()
    compared = []
    for row in rows:
        key = (row["program"], row["house_id"])
        row_id = (row["program"], row["id"])
        if row_id in ids or (row["house_id"] and key in used_house):
            raise ValueError(f"duplicate project or House reference: {row_id}")
        ids.add(row_id)
        if row["house_id"]:
            used_house.add(key)
        result = compare_project(row, house.get(key))
        if result["review"] == "house_reference_mismatch":
            raise ValueError(f"House amount or identity conflicts with archived baseline: {row_id}")
        house_page = on_page(
            pdfs, row["house_doc"], row["house_page"], row["house_title"], row["house_php"]
        )
        senate_title = row["house_title"] if row["status"] == "cut" else row["title"]
        senate_page = on_page(
            pdfs, row["senate_doc"], row["senate_page"], senate_title, row["senate_php"]
        )
        if not (house_page and senate_page) and result["review"] == "compared":
            result = dict(result, review="source_page_needs_check")
        compared.append(result)
    if used_house != set(house):
        raise ValueError("House reference set does not cover the archived third-reading baseline")
    return compared


def program_controls(pages: dict[str, list[str]]) -> dict[str, tuple[int, int]]:
    hfep = pages["senate-r3-annex-a"][148].split("Health Facilities Enhancement Program", 1)[1]
    return {
        "dpwh": printed_control(pages["senate-r3-annex-a5"][5], "OPERATIONS", 1),
        "fmr": fmr_control(pages),
        "hfep": printed_control(hfep.split("TOTAL", 1)[0], "CO", 1000),
        "nia": printed_control(pages["senate-r3-annex-a4"][0], "GRAND TOTAL — PROJECT ANNEX", 1),
    }


def fmr_control(pages: dict[str, list[str]]) -> tuple[int, int]:
    # The first two columns repeat the program name before the amounts.
    text = pages["senate-r3-annex-a1"][0]
    label = "MARKET ROADS IN DESIGNATED KEY PRODUCTION AREAS"
    text = re.sub(rf"({label})\s{{2,}}\1", r"\1", text)
    return printed_control(text, label, 1)


def summarize_programs(
    rows: list[dict[str, Cell]],
    controls: dict[str, tuple[int, int]],
) -> list[dict[str, Any]]:
    results = []
    for program, label in PROGRAM_LABELS.items():
        subset = [row for row in rows if row["program"] == program]
        control = tuple(amount * 100 for amount in controls[program])
        actual = tuple(
            sum(int(row[field] or 0) for row in subset)
            for field in ("house_centavos", "senate_centavos")
        )
        if actual != control:
            raise ValueError(f"project rows do not match the printed budget totals for {program}")
        results.append(
            {
                "program": program,
                "label": label,
                "house_centavos": control[0],
                "senate_centavos": control[1],
                "change_centavos": control[1] - control[0],
                "counts": dict(Counter(row["review"] for row in subset)),
            }
        )
    return results


def convert_money(row: dict[str, str]) -> dict[str, Cell]:
    return {
        key.removesuffix("_php") + "_centavos" if key.endswith("_php") else key: centavos(
            pesos(value)
        )
        if key.endswith("_php")
        else value
        for key, value in row.items()
    }


def verify_annex(
    rows: list[dict[str, str]],
    pages: dict[str, list[str]],
    annex: str,
) -> list[dict[str, Cell]]:
    result = []
    for row in rows:
        key = f"senate-r3-annex-{annex}"
        page_link(SENATE_PREFIX, key, row["senate_page"], row["senate_pdf_url"])
        if not 1 <= int(row["senate_page"]) <= len(pages[key]):
            raise ValueError(f"invalid Annex {annex} citation")
        house_doc = row["house_doc"]
        if house_doc and house_doc not in {"hb10858-3r-vol-ia", "hb10858-3r-vol-ib"}:
            raise ValueError("invalid Annex house volume")
        if annex == "a":
            result.append(verify_amendment(row))
        else:
            result.append(convert_money(row))
        check_annex_house_link(row)
    return result


def check_annex_house_link(row: dict[str, str]) -> None:
    page = row["house_pdf_page"]
    url = row["house_pdf_url"]
    document = row["house_doc"]
    if (
        not page
        and row.get("house_printed_page")
        and "part" in row
        and url == f"{HOUSE_PREFIX}{document}.pdf"
    ):
        return
    page_link(HOUSE_PREFIX, document, page, url)


def verify_amendment(row: dict[str, str]) -> dict[str, Cell]:
    house, change, senate = (pesos(row[key]) for key in ("house_php", "net_php", "senate_php"))
    if house is not None and change is not None and senate is not None and house + change != senate:
        raise ValueError("Annex A House-to-Senate arithmetic mismatch")
    rounding = (pesos(row["increase_php"]) or 0) + (pesos(row["decrease_php"]) or 0) - (change or 0)
    if rounding and (
        rounding != ANNEX_A_ROUNDING_PESOS
        or row["senate_page"] != "178"
        or row["department_no"] != "XXII"
        or row["label"] not in {"CO", "TOTAL"}
    ):
        raise ValueError(f"unexplained Annex A difference: {row['department_no']} {rounding}")
    return {**convert_money(row), "printed_rounding_difference": "yes" if rounding else ""}


def verify_summary(rows: list[dict[str, str]], first_page: str) -> list[dict[str, Cell]]:
    summary = {row["department"]: row for row in rows if row["level"] == "total"}
    for label in (
        "PROGRAMMED APPROPRIATIONS",
        "UNPROGRAMMED APPROPRIATIONS",
        "TOTAL NEW APPROPRIATIONS",
    ):
        control = printed_control(first_page, label, 1000)
        row = summary[label]
        if (pesos(row["house_php"]), pesos(row["senate_php"])) != control:
            raise ValueError(f"General Summary PDF control mismatch: {label}")
    for row in rows:
        house, change, senate = (pesos(row[key]) for key in ("house_php", "net_php", "senate_php"))
        if (
            house is not None
            and change is not None
            and senate is not None
            and house + change != senate
        ):
            raise ValueError(
                f"invalid General Summary arithmetic: {row['department']} {row['agency']}"
            )
    for department in (row for row in rows if row["level"] == "department"):
        agencies = [
            row
            for row in rows
            if row["level"] == "agency" and row["department_no"] == department["department_no"]
        ]
        if agencies and any(
            sum(pesos(row[key]) or 0 for row in agencies) != (pesos(department[key]) or 0)
            for key in ("house_php", "net_php", "senate_php")
        ):
            raise ValueError(
                f"General Summary department totals do not reconcile: {department['department']}"
            )
    return [convert_money(row) for row in rows]


def csv_bytes(rows: list[dict[str, Cell]]) -> bytes:
    handle = io.StringIO(newline="")
    writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
    writer.writeheader()
    for row in rows:
        writer.writerow(
            {
                key: "'" + value
                if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@"))
                else value
                for key, value in row.items()
            }
        )
    return handle.getvalue().encode("utf-8-sig")


def create_bundle(tables: dict[str, list[dict[str, Cell]]]) -> bytes:
    payload = io.BytesIO()
    with ZipFile(payload, "w") as release:
        release.writestr(ZipInfo("README.txt"), COMPARISON_README, compress_type=ZIP_DEFLATED)
        for table, records in tables.items():
            release.writestr(
                ZipInfo(f"{table}.csv"), csv_bytes(records), compress_type=ZIP_DEFLATED
            )
    return payload.getvalue()


def build_release(senate_root: Path, house_root: Path) -> tuple[dict[str, Any], bytes, bytes]:
    raw, sources = load_archive(senate_root)
    senate_pages = load_senate_pdfs(senate_root, sources)
    baseline, house_pages = load_house(house_root)
    projects = project_rows(raw["projects"], baseline, house_pages | senate_pages)
    programs = summarize_programs(projects, program_controls(senate_pages))
    compared = [row for row in projects if row["review"] == "compared"]
    held = [row for row in projects if row["review"] not in ("compared", "executive_proposal_only")]
    tables = {
        "projects": compared,
        "annex-a": verify_annex(raw["annex-a"], senate_pages, "a"),
        "general-summary": verify_summary(
            raw["general-summary"], senate_pages["senate-r3-general-summary"][0]
        ),
        "provisions": verify_annex(raw["provisions"], senate_pages, "b"),
    }
    archive = create_bundle(tables)
    return (
        {
            "fiscal_year": FISCAL_YEAR,
            "bill": "HB 10858",
            "senate_approved": "2026-12-10",
            "source_url": SOURCE_URL,
            "source_zip_url": SOURCE_ZIP,
            "source_zip_sha256": ZIP_SHA256,
            "house_snapshot_sha256": HOUSE_MANIFEST_SHA256,
            "house_rows": len(baseline),
            "source_documents": sources,
            "programs": programs,
            "counts": dict(Counter(row["review"] for row in projects)),
            "published_rows": {table: len(records) for table, records in tables.items()},
            "annex_a_printed_rounding_rows": sum(
                row["printed_rounding_difference"] == "yes" for row in tables["annex-a"]
            ),
            "download_sha256": hashlib.sha256(archive).hexdigest(),
        },
        archive,
        csv_bytes(held),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--senate-root", type=Path, default=DATA / "senate-2027-third-reading-source"
    )
    parser.add_argument("--house-root", type=Path, default=DATA / "hgab-2027-snapshot")
    parser.add_argument("--output", type=Path, default=PUBLIC)
    parser.add_argument(
        "--verify", action="store_true", help="compare output with the checked-in release"
    )
    args = parser.parse_args()
    summary, archive, held = build_release(args.senate_root, args.house_root)
    index = (json.dumps(summary, ensure_ascii=False, indent=2) + "\n").encode()
    outputs = {"summary.json": index, "line-items.zip": archive}
    if args.verify:
        if any((args.output / name).read_bytes() != payload for name, payload in outputs.items()):
            raise ValueError("saved Senate release differs from the verified rebuild")
    else:
        args.output.mkdir(parents=True, exist_ok=True)
        for name, payload in outputs.items():
            (args.output / name).write_bytes(payload)
        (args.senate_root / "needs-review.csv").write_bytes(held)
    print(json.dumps({"project_checks": summary["counts"], "downloads": summary["published_rows"]}))


if __name__ == "__main__":
    main()
