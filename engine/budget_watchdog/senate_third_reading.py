"""Verify and normalize the FY2027 Senate comparison without changing source records."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

ASSETS = "https://budget-assets.bettergov.ph"
PROGRAM_ANNEX = {"dpwh": "a5", "fmr": "a1", "hfep": "a3", "nia": "a4"}
HOUSE_VOLUMES = {"dpwh": "hb10858-3r-vol-ic"} | dict.fromkeys(
    ("fmr", "hfep", "nia"), "hb10858-3r-vol-ib"
)
SENATE_PREFIX = f"{ASSETS}/senate/2027/pdf/"
HOUSE_PREFIX = f"{ASSETS}/hgab/2027/pdf/"
PROJECT_STATUS = frozenset(
    {
        "nep_only",
        "added",
        "restored",
        "raised",
        "unchanged",
        "renamed",
        "cut",
        "reduced",
    }
)
SAFE_MATCHES = frozenset({"", "exact", "new"})
CENTAVOS_PER_PESO = 100
MIN_CONTROL_COLUMNS = 2
TITLE_PREFIX_LENGTH = 40
PRINTED_NUMBER = re.compile(r"(?<![\w,])\d{1,3}(?:,\d{3})*(?![\w,])")

Cell = str | int | None


@dataclass(frozen=True, slots=True)
class HouseLine:
    title: str
    amount: int
    document: str | None
    page: int | None
    held: bool


def _searchable(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", text.casefold()))


@dataclass(frozen=True, slots=True)
class PdfPage:
    lines: tuple[str, ...]
    amounts: frozenset[str]

    @classmethod
    def from_text(cls, text: str) -> PdfPage:
        return cls(
            tuple(_searchable(line) for line in text.splitlines()),
            frozenset(PRINTED_NUMBER.findall(text)),
        )

    def supports(self, title: str, amount: str) -> bool:
        prefix = _searchable(title)[:TITLE_PREFIX_LENGTH]
        value = pesos(amount)
        return bool(
            prefix
            and (not value or f"{value:,}" in self.amounts)
            and any(prefix in line for line in self.lines)
        )


def pesos(value: str) -> int | None:
    if value == "":
        return None
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]*)", value):
        raise ValueError(f"expected an integer peso amount, found {value!r}")
    return int(value)


def centavos(amount: int | None) -> int | None:
    return None if amount is None else amount * CENTAVOS_PER_PESO


def printed_control(text: str, label: str, unit: int) -> tuple[int, int]:
    candidates = [
        re.split(r"\s{2,}", line.strip())[1:]
        for line in text.splitlines()
        if re.split(r"\s{2,}", line.strip())[0] == label
    ]
    if len(candidates) != 1 or len(candidates[0]) < MIN_CONTROL_COLUMNS:
        raise ValueError(f"missing or ambiguous PDF control for {label}")
    first, *_, last = candidates[0]
    return int(first.replace(",", "")) * unit, int(last.replace(",", "")) * unit


def page_link(prefix: str, document: str, page: str, url: str) -> str:
    if not page and url in ("", f"{prefix}{document}.pdf"):
        return ""
    if not re.fullmatch(r"[1-9][0-9]*", page) or url != f"{prefix}{document}.pdf#page={page}":
        raise ValueError(f"invalid source page for {document}: {url}")
    return url


def review_identity(
    row: dict[str, str],
    house: HouseLine | None,
    house_amount: int | None,
) -> str:
    if house_amount is not None and (
        house is None
        or house.amount != house_amount
        or house.title.strip().casefold() != row["house_title"].strip().casefold()
        or (house.document is not None and house.document != row["house_doc"])
        or (house.page is not None and str(house.page) != row["house_page"])
    ):
        return "house_reference_mismatch"
    if house_amount is None and row["house_id"]:
        return "house_reference_mismatch"
    if (house is not None and house.held) or row["matched_by"] not in SAFE_MATCHES:
        return "identity_needs_checking"
    if row["replaces_id"] or row["check_id"]:
        return "identity_needs_checking"
    return "compared"


def compare_project(row: dict[str, str], house: HouseLine | None) -> dict[str, Cell]:
    program = row["program"]
    if row["status"] not in PROJECT_STATUS:
        raise ValueError(f"unknown project status: {row['id']}")
    house_amount = pesos(row["house_php"])
    senate_amount = pesos(row["senate_php"])
    difference = pesos(row["vs_house_php"])
    if row["status"] == "nep_only":
        if house_amount is not None or senate_amount is not None or difference is not None:
            raise ValueError(f"NEP-only record has a House or Senate amount: {row['id']}")
        review = "executive_proposal_only"
    else:
        if senate_amount is None or min(senate_amount, house_amount or 0) < 0:
            raise ValueError(f"missing or negative project amount: {row['id']}")
        if difference != senate_amount - (house_amount or 0):
            raise ValueError(f"project arithmetic does not reconcile: {row['id']}")
        review = review_identity(row, house, house_amount)
    house_url = page_link(
        HOUSE_PREFIX, HOUSE_VOLUMES[program], row["house_page"], row["house_pdf_url"]
    )
    senate_doc = f"senate-r3-annex-{PROGRAM_ANNEX[program]}"
    senate_url = page_link(SENATE_PREFIX, senate_doc, row["senate_page"], row["senate_pdf_url"])
    if house_amount is not None and (not house_url or row["house_doc"] != HOUSE_VOLUMES[program]):
        raise ValueError(f"missing House source page for {row['id']}")
    if row["senate_doc"] != senate_doc or (difference and not senate_url):
        raise ValueError(f"missing Senate source page for {row['id']}")
    return {
        **{
            k: row[k]
            for k in ("program", "id", "house_id", "title", "house_title", "region", "office")
        },
        "house_centavos": centavos(house_amount),
        "senate_centavos": centavos(senate_amount),
        "change_centavos": centavos(difference),
        "house_pdf_url": house_url,
        "senate_pdf_url": senate_url,
        "review": review,
    }
