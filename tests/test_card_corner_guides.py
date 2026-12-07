import hashlib
from dataclasses import replace

import pikepdf
import pytest

from deckle.core.card_layout import card_grid, corner_guide_marks, impose_cards
from deckle.core.export import export
from deckle.core.models import (CardAsset, CardDeck, CardEntry, CardFace,
                                CardSettings, SourcePage, SourceRef)


def asset(path):
    pdf = pikepdf.Pdf.new()
    pdf.add_blank_page(page_size=(180, 252))
    pdf.save(path)
    pdf.close()
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    ref = SourceRef(str(path), 0, digest, 180, 252)
    return CardAsset("front", "front.pdf", str(path), digest,
                     SourcePage(ref, 0, False))


def deck(path, guide="none", copies=1):
    card_asset = asset(path)
    settings = CardSettings(cut_marks=True, corner_guide=guide)
    entry = CardEntry("one", CardFace("front"), CardFace("front"), copies)
    return CardDeck((card_asset,), (entry,), settings)


def test_01_rounded_mark_count_and_kind(tmp_path):
    marks = impose_cards(deck(tmp_path / "source.pdf", "rounded"), (612, 792)).sheets[0].front.marks
    guides = [m for m in marks if m.kind.startswith("corner_")]
    assert len(guides) == 4
    assert {m.kind for m in guides} == {"corner_round"}


def test_02_punch_mark_count_and_kind(tmp_path):
    marks = impose_cards(deck(tmp_path / "source.pdf", "punch"), (612, 792)).sheets[0].front.marks
    guides = [m for m in marks if m.kind.startswith("corner_")]
    assert len(guides) == 8
    assert {m.kind for m in guides} == {"corner_punch"}


def test_03_lower_left_coordinates():
    mark = corner_guide_marks((27, 396, 186, 258), "rounded")[0]
    assert (mark.x0, mark.y0, mark.x1, mark.y1) == pytest.approx((26, 395, 24.5, 393.5), abs=1e-9)


def test_04_punch_cross_tick():
    mark = corner_guide_marks((27, 396, 186, 258), "punch")[1]
    assert (mark.x0, mark.y0, mark.x1, mark.y1) == pytest.approx((25.25, 392.75, 23.75, 394.25), abs=1e-9)


def test_05_marks_stay_in_the_margin():
    bleed = (27, 396, 186, 258)
    trim = (30, 399, 180, 252)
    for mark in corner_guide_marks(bleed, "punch"):
        for x, y in ((mark.x0, mark.y0), (mark.x1, mark.y1)):
            assert x < trim[0] or x > trim[0] + trim[2] or y < trim[1] or y > trim[1] + trim[3]
            assert x < bleed[0] or x > bleed[0] + bleed[2] or y < bleed[1] or y > bleed[1] + bleed[3]
            assert max(bleed[0] - x, x - bleed[0] - bleed[2],
                       bleed[1] - y, y - bleed[1] - bleed[3], 0) <= 3.25


def test_06_front_only(tmp_path):
    plan = impose_cards(deck(tmp_path / "source.pdf", "rounded"), (612, 792))
    assert plan.sheets[0].back.marks == ()


def test_07_none_is_identical(tmp_path):
    planned = impose_cards(deck(tmp_path / "source.pdf"), (612, 792)).sheets[0].front.marks
    never_mentioned = impose_cards(deck(tmp_path / "source2.pdf"), (612, 792)).sheets[0].front.marks
    assert planned == never_mentioned
    assert not any(m.kind.startswith("corner_") for m in planned)


def test_08_cut_marks_still_present(tmp_path):
    with_guides = impose_cards(deck(tmp_path / "a.pdf", "rounded"), (612, 792)).sheets[0].front.marks
    without_guides = impose_cards(deck(tmp_path / "b.pdf"), (612, 792)).sheets[0].front.marks
    assert tuple(m for m in with_guides if m.kind == "cut_line") == without_guides


def test_09_one_set_per_card_on_a_full_sheet(tmp_path):
    plan = impose_cards(deck(tmp_path / "source.pdf", "rounded", 6), (612, 792))
    settings = deck(tmp_path / "other.pdf", "rounded", 6).settings
    grid = card_grid(settings, (612, 792))
    assert (grid.columns, grid.rows) == (3, 2)
    assert sum(m.kind == "corner_round" for m in plan.sheets[0].front.marks) == 24


def test_10_unknown_kind_raises():
    with pytest.raises(ValueError):
        corner_guide_marks((27, 396, 186, 258), "square")


def test_11_guides_do_not_change_grid():
    plain = CardSettings(cut_marks=True)
    guided = replace(plain, corner_guide="rounded")
    assert card_grid(plain, (612, 792)) == card_grid(guided, (612, 792))


def test_12_exported_pdf_contains_the_marks(tmp_path):
    counts = []
    for guide in ("none", "punch"):
        plan = impose_cards(deck(tmp_path / f"{guide}.pdf", guide), (612, 792))
        output = tmp_path / f"{guide}-out.pdf"
        export(plan, str(output))
        with pikepdf.open(output) as pdf:
            page = pikepdf.Page(pdf.pages[0])
            page.contents_coalesce()
            counts.append(sum(str(operator).lower() == "s"
                              for _, operator in pikepdf.parse_content_stream(page)))
    assert counts[1] > counts[0]
