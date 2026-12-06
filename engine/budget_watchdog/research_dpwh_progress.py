"""Build a reproducible comparison of DPWH status and progress fields."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Iterable
from decimal import Decimal, InvalidOperation
from html import unescape
from typing import Any

from engine.budget_watchdog.research_editor import build_consumption_index

SLUG = "dpwh-progress-and-completion"
ARTICLE_URL = f"https://busisi.org/research/{SLUG}/"
HEADLINE = "When a DPWH contract shows 100%, what can we verify?"
DATA_CUTOFF = "2026-01-22"
PUBLISHED_AT = "2026-12-03"
DELIVERY_SHA = "5b411cf3f112fabd1913c70681791e5e2b78b43a8393f489f48bd882f154e123"
BID_SHA = "62e98e12302063562eb3b1fdd6172ce4ab1b11d242f4fed686d0c733e133cfbc"
REVISION = "648ea96af4f7625d606fda0b78803917913a26b7"
BID_URL = (
    "https://notices.philgeps.gov.ph/GEPSNONPILOT/Tender/"
    "PrintableBidNoticeAbstractUI.aspx?refid=11473763"
)
DELIVERY = "dpwh-saved-delivery"
NOTICE = "lamo-philgeps-invitation"
YEARS = ("2024", "2025", "2026")
CASE_IDS = ("25OB0135", "25OB0136", "25OB0137", "24HA0162", "25BJ0015")
ONGOING = "ongoing_at_100"
REVERSE = "completed_below_100"
PHASE = re.compile(r"\bphase\b", re.IGNORECASE)
PACKAGE = re.compile(r"\bpackage\b", re.IGNORECASE)
COUNTS = ("records", ONGOING, REVERSE, "invalid_progress")
FULL_PROGRESS = Decimal("100")


def _progress(value: object) -> Decimal | None:
    try:
        result = Decimal(str(value))
    except InvalidOperation:
        return None
    return result if result.is_finite() and 0 <= result <= FULL_PROGRESS else None


def _mismatch(status: str, progress: Decimal) -> str | None:
    status = " ".join(status.casefold().replace("-", " ").split())
    if status in {"ongoing", "on going"} and progress == FULL_PROGRESS:
        return ONGOING
    if status == "completed" and progress < FULL_PROGRESS:
        return REVERSE
    return None


def _case(row: dict[str, Any], progress: Decimal | None, mismatch: str | None) -> dict[str, Any]:
    date_reported = row["completionDate"]
    contract_id = row["contractId"]
    return {
        "contract_id": contract_id,
        "title": row["description"],
        "fiscal_year": row["infraYear"],
        "status": row["status"],
        "progress": format(progress, "f") if progress is not None else None,
        "reported_completion_date": date_reported.isoformat() if date_reported else None,
        "mismatch": mismatch,
        "reader_url": f"/contracts/{contract_id}/",
    }


def _counts(counts: Counter[str]) -> dict[str, int]:
    return {key: counts[key] for key in COUNTS}


def progress_research_data(
    rows: Iterable[dict[str, Any]], *, case_ids: tuple[str, ...] = CASE_IDS
) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    totals: Counter[str] = Counter()
    regions: defaultdict[str, Counter[str]] = defaultdict(Counter)
    years: defaultdict[str, Counter[str]] = defaultdict(Counter)
    labels = {kind: {"phase": 0, "package": 0, "both": 0} for kind in (ONGOING, REVERSE)}
    seen = set()
    cases = {}
    for row in rows:
        contract_id, year = row["contractId"], row["infraYear"]
        if not isinstance(contract_id, str) or not re.fullmatch(r"[A-Z0-9-]{4,40}", contract_id):
            raise ValueError("invalid DPWH contract identifier")
        if contract_id in seen:
            raise ValueError("duplicate DPWH contract identifier")
        if year not in YEARS:
            raise ValueError("DPWH contract is outside the source years")
        seen.add(contract_id)
        region = (row["location"] or {}).get("region") or "Not stated"
        progress = _progress(row["progress"])
        mismatch = _mismatch(row["status"], progress) if progress is not None else None
        for count in (totals, years[year], regions[region]):
            count["records"] += 1
            if progress is None:
                count["invalid_progress"] += 1
            elif mismatch is not None:
                count[mismatch] += 1
        if mismatch:
            phase = bool(PHASE.search(row["description"] or ""))
            package = bool(PACKAGE.search(row["description"] or ""))
            labels[mismatch]["phase"] += int(phase)
            labels[mismatch]["package"] += int(package)
            labels[mismatch]["both"] += int(phase and package)
        if contract_id in case_ids:
            cases[contract_id] = _case(row, progress, mismatch)
    if set(cases) != set(case_ids):
        raise ValueError("missing DPWH case record")
    return {
        "totals": _counts(totals),
        "title_labels": labels,
        "regions": [{"region": k, **_counts(v)} for k, v in sorted(regions.items())],
        "years": [{"fiscal_year": k, **_counts(v)} for k, v in sorted(years.items())],
    }, cases


def check_lamo_bid(payload: bytes) -> None:
    text = " ".join(unescape(re.sub(r"<[^>]*>", " ", payload.decode("utf-8-sig"))).split())
    tokens = ("25BJ0015", "B01256LZ", "270.30", "18.32", "Carbon Fiber", "Invitation to Bid")
    if any(token.casefold() not in text.casefold() for token in tokens):
        raise ValueError("Lamo Bridge bid notice is missing the exact contract or scope")


def _sources() -> list[dict[str, str]]:
    return [
        {
            "id": DELIVERY,
            "publisher": "Department of Public Works and Highways",
            "access_provider": "BetterGov PH via Hugging Face",
            "source_kind": "curated_official_extract",
            "source_url": (
                "https://huggingface.co/datasets/bettergovph/dpwh-transparency-data"
                f"/resolve/{REVISION}/dpwh_transparency_data.parquet"
            ),
            "scope": "Saved delivery fields for FY2024 through FY2026 contracts",
            "retrieved_at": "2026-11-02",
            "sha256": DELIVERY_SHA,
        },
        {
            "id": NOTICE,
            "publisher": "DPWH Nueva Vizcaya 2nd District Engineering Office",
            "access_provider": "PhilGEPS",
            "source_kind": "official_record",
            "source_url": BID_URL,
            "scope": "Invitation to bid, Lamo Bridge contract 25BJ0015",
            "retrieved_at": PUBLISHED_AT,
            "sha256": BID_SHA,
        },
    ]


def _claim(
    identifier: str,
    text: str,
    value: int | None,
    sources: tuple[str, ...] = (DELIVERY,),
) -> dict[str, Any]:
    return {
        "id": identifier,
        "statement": text,
        "value": value,
        "unit": "contract records" if value is not None else None,
        "scope": "FY2024–2026 in the saved DPWH file"
        if value is not None
        else "Named contracts only",
        "evidence_state": "verified" if value is not None else "source_reported",
        "calculation_id": "dpwh-progress-v1",
        "source_ids": list(sources),
    }


def _section(
    identifier: str,
    role: str,
    heading: str,
    copy: list[str],
    claims: list[dict[str, Any]],
    visual: str,
    limit: str,
) -> dict[str, Any]:
    return {
        "id": identifier,
        "editorial_role": role,
        "section_type": "finding",
        "heading": heading,
        "copy": copy,
        "claim_ids": [item["id"] for item in claims],
        "source_ids": sorted({src for item in claims for src in item["source_ids"]}),
        "visual_refs": [visual] if visual else [],
        "limitation_ids": [limit],
        "narration_eligible": True,
    }


def build_progress_release(
    data: dict[str, Any], cases: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    sources = _sources()
    metadata = {
        "schema_version": "1.1",
        "story_id": f"{SLUG}-2026",
        "slug": SLUG,
        "version": 1,
        "status": "published",
        "editorial_ready": True,
        "headline": HEADLINE,
        "canonical_url": ARTICLE_URL,
        "published_at": PUBLISHED_AT,
        "data_cutoff": DATA_CUTOFF,
        "source_checked_at": PUBLISHED_AT,
        "max_source_age_days": 7,
        "methodology_version": "dpwh-progress-v1",
        "source_artifact_sha256": DELIVERY_SHA,
        "supersedes": None,
    }
    totals = data["totals"]
    labels = data["title_labels"][ONGOING]
    overall = _claim(
        "records-checked",
        f"The saved file contains {totals['records']:,} contract records in scope.",
        totals["records"],
    )
    ongoing = _claim(
        "ongoing-at-100",
        f"{totals[ONGOING]:,} contracts show 100% progress and are marked ongoing.",
        totals[ONGOING],
    )
    reverse = _claim(
        "completed-below-100",
        f"{totals[REVERSE]:,} contracts are marked completed with progress below 100%.",
        totals[REVERSE],
    )
    phase = _claim(
        "ongoing-phase",
        f"{labels['phase']:,} ongoing-at-100% records use the word phase in the title.",
        labels["phase"],
    )
    package = _claim(
        "ongoing-package",
        f"{labels['package']:,} ongoing-at-100% records use the word package in the title.",
        labels["package"],
    )
    both = _claim(
        "ongoing-phase-and-package", f"{labels['both']:,} use both words.", labels["both"]
    )
    taguig = _claim(
        "labasan-packages",
        "The saved DPWH file lists three east-bank contracts for Labasan River Phase 1 separately. Package 4 shows 99.71%. Packages 5 and 6 show 100%. All three say ongoing.",
        None,
    )
    bohol = _claim(
        "bungahan-phase-ii",
        "Phase II of a multipurpose building in Bungahan, Bohol is marked completed with 0% progress. The record gives June 10, 2025 as its completion date.",
        None,
    )
    lamo = _claim(
        "lamo-bid-scope",
        "The Lamo Bridge contract is marked completed with 0% progress in the saved record. The official invitation to bid identifies the work as strengthening the bridge girders with carbon fiber.",
        None,
        (DELIVERY, NOTICE),
    )
    limits = [
        {
            "id": "saved-records",
            "text": "The figures describe a dated copy of the records. A project’s current status may differ.",
        },
        {
            "id": "title-labels",
            "text": "We counted whole words in titles. A title alone cannot establish the work covered by each contract.",
        },
        {
            "id": "bid-scope",
            "text": "The invitation describes the work sought. Busisi’s evidence for these examples stops before independent confirmation of acceptance or payment.",
        },
    ]
    sections = [
        _section(
            "short-answer",
            "short_answer",
            "The short answer",
            [
                f"In Busisi’s saved Department of Public Works and Highways (DPWH) records, {ongoing['statement']} {reverse['statement']}",
                "The two fields disagree. A later record or a signed inspection and acceptance document could explain whether the status is out of date or whether work still needs to be checked.",
            ],
            [overall, ongoing, reverse],
            "chart_data.totals",
            "saved-records",
        ),
        _section(
            "one-phase-three-packages",
            "finding",
            "One riverbank, one phase, three contracts",
            [
                taguig["statement"],
                f"Of the contracts marked ongoing at 100%, {labels['phase']:,} titles say phase and {labels['package']:,} say package. {labels['both']:,} titles appear in both counts. If you are checking a site, start with the contract ID so you know which part the percentage describes.",
                "A phase is a part of a larger job. An agency can divide that phase into separately contracted pieces called packages. In Taguig, the percentage belongs to the named package, so the three percentages cannot tell you whether the whole riverbank project was finished.",
            ],
            [phase, package, both, taguig],
            "project_examples.labasan",
            "title-labels",
        ),
        _section(
            "bridge-and-building",
            "finding",
            "The bridge and building both say completed at 0%",
            [
                lamo["statement"],
                bohol["statement"],
                "The bridge notice makes the scope easier to verify. It gives a reader a specific question to ask about the work on the girders. The Bohol contract title tells us which phase to ask about.",
            ],
            [lamo, bohol],
            "project_examples.completed_examples",
            "bid-scope",
        ),
        _section(
            "limits",
            "limits",
            "What would settle these discrepancies?",
            [
                "Ask the responsible DPWH district office for the latest dated progress report and the inspection and acceptance record for the same contract ID. If the question is how much was paid, request the payment record for that contract separately.",
                "These saved records establish a reporting mismatch. For the examples shown, physical completion, government acceptance, and payment remain unconfirmed in this article.",
            ],
            [taguig, lamo, bohol],
            "",
            "bid-scope",
        ),
    ]
    story = {
        "schema_version": "1.1",
        "story_id": metadata["story_id"],
        "version": 1,
        "editorial_status": "ready",
        "editorial_format": "question-led-v1",
        "headline": HEADLINE,
        "deck": "See why two fields can tell different stories, how one phase can have several contracts, and which documents would settle the question.",
        "audience": "Filipino public",
        "language": "en-PH",
        "canonical_url": ARTICLE_URL,
        "data_cutoff": DATA_CUTOFF,
        "source_ids": [DELIVERY, NOTICE],
        "method_summary": {
            "question_definition": "Compare the status and numeric progress fields in the same saved row. Count distinct contract IDs. Values outside 0–100% are left out of both mismatch counts.",
            "reference_years": list(YEARS),
            "units": ["contract records", "percent progress reported in the source"],
            "denominators": [
                f"{totals['records']:,} distinct saved contracts across FY2024–2026. Regional tables count contracts by their recorded region."
            ],
        },
        "next_checks": [
            {
                "office": "DPWH Metro Manila 1st District Engineering Office",
                "record": "Package 6 plans and latest dated progress report for 25OB0137",
                "question": "Which reach of the Labasan River east bank did Package 6 cover, and when was its status updated?",
            },
            {
                "office": "DPWH Nueva Vizcaya 2nd District Engineering Office",
                "record": "Signed inspection and acceptance record for 25BJ0015",
                "question": "Was the specified work on the Lamo Bridge girders accepted?",
            },
            {
                "office": "DPWH Bohol 1st District Engineering Office",
                "record": "Phase II scope and signed inspection and acceptance record for 24HA0162",
                "question": "Which parts of the Bungahan building did the office accept under Phase II?",
            },
        ],
        "sections": sections,
    }
    return {
        "metadata": metadata,
        "claims": [overall, ongoing, reverse, phase, package, both, taguig, bohol, lamo],
        "findings": [
            {
                "id": item["id"],
                "title": item["heading"],
                "result": item["copy"][0],
                "claim_ids": item["claim_ids"],
                "evidence_state": "verified" if index == 0 else "source_reported",
            }
            for index, item in enumerate(sections[:-1])
        ],
        "investigations": [
            {
                "question": HEADLINE,
                "result": ongoing["statement"],
                "state": "partial",
                "calculation_id": "dpwh-progress-v1",
            },
            {
                "question": "Did the government accept or pay for the work?",
                "result": "No acceptance or payment document was verified for these examples.",
                "state": "evidence_gap",
                "calculation_id": "dpwh-progress-v1",
            },
        ],
        "chart_data": data,
        "project_examples": {
            "labasan": [cases[k] for k in CASE_IDS[:3]],
            "completed_examples": [cases[k] for k in CASE_IDS[3:]],
        },
        "sources": sources,
        "limitations": limits,
        "story": story,
        "editorial_package": build_consumption_index(metadata, sources),
    }
