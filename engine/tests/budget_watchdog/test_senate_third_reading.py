from dataclasses import replace

import pytest

from engine.budget_watchdog.senate_third_reading import (
    HouseLine,
    PdfPage,
    compare_project,
    pesos,
    printed_control,
)


@pytest.fixture
def house_project():
    return {
        "program": "dpwh",
        "id": "bridge",
        "house_id": "h1",
        "title": "Bridge repair",
        "house_title": "Bridge repair",
        "status": "raised",
        "house_php": "100",
        "senate_php": "150",
        "vs_house_php": "50",
        "region": "Region III",
        "office": "",
        "matched_by": "exact",
        "replaces_id": "",
        "check_id": "",
        "house_doc": "hb10858-3r-vol-ic",
        "house_page": "13",
        "house_pdf_url": "https://budget-assets.bettergov.ph/hgab/2027/pdf/hb10858-3r-vol-ic.pdf#page=13",
        "senate_doc": "senate-r3-annex-a5",
        "senate_page": "3",
        "senate_pdf_url": "https://budget-assets.bettergov.ph/senate/2027/pdf/senate-r3-annex-a5.pdf#page=3",
    }


def test_project_compares_to_the_saved_house_row_in_centavos(house_project):
    row = house_project
    house = HouseLine("Bridge repair", 100, "hb10858-3r-vol-ic", 13, False)
    result = compare_project(row, house)
    assert (result["house_centavos"], result["senate_centavos"], result["change_centavos"]) == (
        10000,
        15000,
        5000,
    )
    assert result["review"] == "compared"
    assert (
        compare_project(dict(row, matched_by="fuzzy"), house)["review"] == "identity_needs_checking"
    )
    assert compare_project(row, replace(house, amount=99))["review"] == "house_reference_mismatch"
    assert compare_project(row, replace(house, held=True))["review"] == "identity_needs_checking"
    with pytest.raises(ValueError, match="arithmetic"):
        compare_project(dict(row, vs_house_php="49"), house)
    with pytest.raises(ValueError, match="source page"):
        compare_project(dict(row, senate_pdf_url="https://example.com/file.pdf#page=3"), house)


def test_printed_control_scales_thousands_and_requires_unique_matching_line():
    line = "TOTAL NEW APPROPRIATIONS     4,606,066,495   453,505,797   (453,718,593)   (212,796)   4,605,853,699"
    assert printed_control(line, "TOTAL NEW APPROPRIATIONS", 1000) == (4606066495000, 4605853699000)
    with pytest.raises(ValueError, match="control"):
        printed_control(line + "\n" + line, "TOTAL NEW APPROPRIATIONS", 1000)


def test_cited_page_requires_a_title_anchor_and_the_amount():
    page = PdfPage.from_text("  Lower Peñafrancia bridge repair, Phase 2       12,500,000")
    assert page.supports("Lower Penafrancia bridge repair, Phase 2", "12500000")
    assert not page.supports("Other bridge repair", "12500000")
    assert not page.supports("Lower Penafrancia bridge repair", "2500000")
    assert page.supports("Lower Penafrancia bridge repair", "0")
    assert not page.supports("...", "0")


@pytest.mark.parametrize("invalid", ["1,000", "1.50", "01", " 10 ", "nan"])
def test_rejects_noninteger_peso_formats(invalid):
    with pytest.raises(ValueError, match="integer peso"):
        pesos(invalid)


def test_distinguishes_blank_house_amount_from_printed_zero(house_project):
    row = dict(
        house_project,
        house_id="",
        house_php="",
        house_page="",
        house_pdf_url="",
        status="added",
        matched_by="new",
        vs_house_php="150",
    )
    result = compare_project(row, None)
    assert result["house_centavos"] is None
    assert result["change_centavos"] == 15000
    assert result["review"] == "compared"
    assert (
        compare_project(dict(row, house_id="unexplained"), None)["review"]
        == "house_reference_mismatch"
    )
    assert (
        compare_project(dict(row, replaces_id="unresolved"), None)["review"]
        == "identity_needs_checking"
    )

    proposal_only = dict(
        row,
        status="nep_only",
        senate_php="",
        vs_house_php="",
        senate_page="",
        senate_pdf_url="https://budget-assets.bettergov.ph/senate/2027/pdf/senate-r3-annex-a5.pdf",
    )
    assert compare_project(proposal_only, None)["review"] == "executive_proposal_only"
    with pytest.raises(ValueError, match="NEP-only"):
        compare_project(dict(proposal_only, senate_php="0"), None)


@pytest.mark.parametrize(
    ("changes", "error"),
    [
        ({"status": "unlisted-status"}, "unknown project status"),
        ({"senate_php": ""}, "missing or negative"),
        ({"senate_doc": "senate-r2-annex-a5"}, "missing Senate"),
        ({"senate_page": "", "senate_pdf_url": ""}, "missing Senate"),
        ({"house_page": "", "house_pdf_url": ""}, "missing House"),
        ({"house_doc": "hb10858-2r-vol-ic"}, "missing House"),
    ],
)
def test_rejects_invalid_stage_and_page_combinations(house_project, changes, error):
    with pytest.raises(ValueError, match=error):
        compare_project(dict(house_project, **changes), None)


def test_unlisted_unchanged_house_line_is_carried_forward(house_project):
    house = HouseLine("Bridge repair", 100, None, None, False)
    row = dict(
        house_project,
        status="unchanged",
        senate_php="100",
        vs_house_php="0",
        senate_page="",
        senate_pdf_url="",
    )
    assert compare_project(row, house)["senate_pdf_url"] == ""
    for mismatched in [
        replace(house, title="Other bridge"),
        replace(house, page=2),
        replace(house, document="hb10858-2r-vol-ic"),
    ]:
        assert compare_project(row, mismatched)["review"] == "house_reference_mismatch"
