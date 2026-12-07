from __future__ import annotations

from dataclasses import replace

import pikepdf

from deckle.core.card_cuts import cut_order_summary, cut_plan, write_cut_order_pdf
from deckle.core.card_layout import card_grid
from deckle.core.models import CardSettings


LETTER = (612.0, 792.0)


def test_01_worked_example_numbers():
    cuts = cut_plan(CardSettings(), LETTER)
    assert [(c.orientation, c.number, c.position_pt) for c in cuts] == [
        ("horizontal", 1, 651), ("horizontal", 2, 399), ("horizontal", 3, 393), ("horizontal", 4, 141),
        ("vertical", 5, 30), ("vertical", 6, 210), ("vertical", 7, 216),
        ("vertical", 8, 396), ("vertical", 9, 402), ("vertical", 10, 582)]


def test_02_border_off_shares_edges():
    cuts = cut_plan(replace(CardSettings(), border_enabled=False), LETTER)
    assert cut_order_summary(cuts) == {"horizontal": 4, "vertical": 4, "total": 8}
    assert [c.number for c in cuts] == list(range(1, 9))


def test_03_gap_makes_extra_cuts():
    settings = replace(CardSettings(), border_enabled=False, gap_x_pt=4, gap_y_pt=4)
    cuts = cut_plan(settings, LETTER)
    grid = card_grid(settings, LETTER)
    assert len(cuts) == 2 * grid.rows + 2 * grid.columns


def test_04_spans():
    for cut in cut_plan(CardSettings(), LETTER):
        assert (cut.start_pt, cut.end_pt) == ((0, 612) if cut.orientation == "horizontal" else (0, 792))


def test_05_order_is_top_down_then_left_right():
    cuts = cut_plan(CardSettings(), LETTER)
    h = [c for c in cuts if c.orientation == "horizontal"]
    v = [c for c in cuts if c.orientation == "vertical"]
    assert all(a.position_pt > b.position_pt for a, b in zip(h, h[1:]))
    assert all(a.position_pt < b.position_pt for a, b in zip(v, v[1:]))
    assert max(c.number for c in h) < min(c.number for c in v)


def test_06_a4_landscape_poker():
    paper = (841.88976378, 595.275590551)
    settings = replace(CardSettings(), border_enabled=False)
    grid = card_grid(settings, paper)
    # With zero gaps neighbouring card edges coincide and count as one cut.
    assert len(cut_plan(settings, paper)) == grid.rows + 1 + grid.columns + 1


def test_07_summary():
    assert cut_order_summary(cut_plan(CardSettings(), LETTER)) == {"horizontal": 4, "vertical": 6, "total": 10}


def test_08_pdf_is_one_page_at_paper_size(tmp_path):
    path = tmp_path / "cuts.pdf"
    assert write_cut_order_pdf(CardSettings(), LETTER, path) == 10
    with pikepdf.open(path) as pdf:
        assert len(pdf.pages) == 1
        assert [float(v) for v in pdf.pages[0].mediabox] == [0, 0, 612, 792]


def test_09_pdf_has_numbers_and_notice(tmp_path):
    path = tmp_path / "cuts.pdf"
    write_cut_order_pdf(CardSettings(), LETTER, path)
    with pikepdf.open(path) as pdf:
        page = pikepdf.Page(pdf.pages[0]); page.contents_coalesce(); data = page.Contents.read_bytes()
    for number in range(1, 11):
        assert f"({number})".encode() in data
    assert b"Not verified on paper" in data


def test_10_corner_guides_change_the_drawing(tmp_path):
    rounded = replace(CardSettings(), cut_marks=True, corner_guide="rounded")
    none = replace(CardSettings(), cut_marks=True, corner_guide="none")
    paths = [tmp_path / "rounded.pdf", tmp_path / "none.pdf"]
    write_cut_order_pdf(rounded, LETTER, paths[0]); write_cut_order_pdf(none, LETTER, paths[1])
    with pikepdf.open(paths[0]) as pdf:
        page = pikepdf.Page(pdf.pages[0]); page.contents_coalesce(); curved = page.Contents.read_bytes()
    with pikepdf.open(paths[1]) as pdf:
        page = pikepdf.Page(pdf.pages[0]); page.contents_coalesce(); square = page.Contents.read_bytes()
    assert b" c\n" in curved
    assert b" c\n" not in square


def test_11_no_partial_file_on_error(tmp_path):
    settings = replace(CardSettings(), width_pt=1000)
    path = tmp_path / "cuts.pdf"
    try:
        write_cut_order_pdf(settings, LETTER, path)
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError")
    assert not path.exists()


def test_12_does_not_overwrite_silently_is_callers_job(tmp_path):
    path = tmp_path / "cuts.pdf"
    assert write_cut_order_pdf(CardSettings(), LETTER, path) == 10
    first = path.read_bytes()
    assert write_cut_order_pdf(replace(CardSettings(), border_enabled=False), LETTER, path) == 8
    assert path.read_bytes() != first
