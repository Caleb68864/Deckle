from __future__ import annotations

import shutil

import pytest

from deckle.cli import main
from deckle.core.models import LayoutSettings, Project, SourcePage, SourceRef
from deckle.core.project_io import save_project
from deckle.core.loader import load_pdf


@pytest.fixture
def book(tmp_path):
    src = tmp_path / "source.pdf"
    shutil.copyfile("tests/fixtures/sample.pdf", src)
    content = src.read_bytes()
    pages = load_pdf(str(src))
    project = tmp_path / "book.deckle"
    save_project(Project(pages, LayoutSettings(paper=(612, 792), gutter_pt=0, binding_edge="left"), printer="generic"), str(project))
    return project, src, content


def test_01_export_refuses_source_pdf(book, capsys):
    proj, src, before = book
    assert main(["export", str(proj), "-o", str(src)]) == 1
    assert src.read_bytes() == before


def test_02_impose_refuses_source_pdf(book, capsys):
    proj, src, before = book
    assert main(["impose", str(proj), "-o", str(src)]) == 1
    assert src.read_bytes() == before


def test_03_export_split_refuses_source_pdf(book):
    proj, src, _ = book
    assert main(["export", str(proj), "-o", str(src.with_name("source-sig-01.pdf")), "--split", "--fold-scheme", "folio"]) == 1


def test_04_all_skipped_refused(tmp_path):
    src = tmp_path / "source.pdf"
    import shutil
    shutil.copyfile("tests/fixtures/sample.pdf", src)
    content = src.read_bytes()
    pages = [SourcePage(p.ref, p.rotate_deg, True) for p in load_pdf(str(src))]
    proj = tmp_path / "skip.deckle"
    save_project(Project(pages, LayoutSettings(paper=(612, 792), gutter_pt=0, binding_edge="left"), printer="generic"), str(proj))
    out = tmp_path / "out.pdf"
    assert main(["export", str(proj), "-o", str(out)]) == 1
    assert not out.exists()
    empty = tmp_path / "empty.deckle"
    save_project(Project([], LayoutSettings(paper=(612, 792), gutter_pt=0, binding_edge="left"), printer="generic"), str(empty))
    assert main(["export", str(empty), "-o", str(out)]) == 1
    assert not out.exists()


def test_05_dummy_pages_bounded(tmp_path, capsys):
    out = tmp_path / "many.pdf"
    assert main(["dummy", "-o", str(out), "--pages", "100000000"]) == 1
    assert "at most 10000" in capsys.readouterr().err
    assert not out.exists()


def test_06_calibration_sheets_bounded(tmp_path, capsys):
    out = tmp_path / "many.pdf"
    assert main(["calibration-sheet", "-o", str(out), "--sheets", "100000000"]) == 1
    assert "at most 10000" in capsys.readouterr().err
    assert not out.exists()


def test_07_card_cuts_message_names_command(book, capsys, tmp_path):
    proj, _, _ = book
    assert main(["card-cuts", str(proj), "-o", str(tmp_path / "cuts.pdf")]) == 1
    assert "card-cuts" in capsys.readouterr().err


def test_08_normal_export_still_works(book, tmp_path):
    proj, _, _ = book
    out = tmp_path / "normal.pdf"
    assert main(["export", str(proj), "-o", str(out)]) == 0
    assert out.exists()


def test_09_export_refuses_skipped_source_pdf(tmp_path):
    src = tmp_path / "source.pdf"
    other = tmp_path / "other.pdf"
    shutil.copyfile("tests/fixtures/sample.pdf", src)
    shutil.copyfile("tests/fixtures/sample.pdf", other)
    before = other.read_bytes()
    pages = load_pdf(str(src)) + [
        SourcePage(p.ref, p.rotate_deg, True) for p in load_pdf(str(other))
    ]
    proj = tmp_path / "mixed.deckle"
    save_project(Project(pages, LayoutSettings(paper=(612, 792), gutter_pt=0, binding_edge="left"), printer="generic"), str(proj))
    assert main(["export", str(proj), "-o", str(other)]) == 1
    assert other.read_bytes() == before


def test_10_repeated_ranges_capped_in_total():
    from deckle.core.printing import parse_index_selection

    with pytest.raises(ValueError):
        parse_index_selection(",".join(["1-999999"] * 5), noun="sheets", example="1-2")


def test_11_huge_integer_page_size_refused(tmp_path):
    import json
    from deckle.core.project_io import load_project

    src = tmp_path / "source.pdf"
    shutil.copyfile("tests/fixtures/sample.pdf", src)
    proj = tmp_path / "p.deckle"
    save_project(Project(load_pdf(str(src)), LayoutSettings(paper=(612, 792), gutter_pt=0, binding_edge="left"), printer="generic"), str(proj))
    text = proj.read_text(encoding="utf-8")
    data = json.loads(text)
    data["pages"][0]["width_pt"] = "9" * 400
    proj.write_text(json.dumps(data).replace('"' + "9" * 400 + '"', "9" * 400), encoding="utf-8")
    with pytest.raises(ValueError):
        load_project(str(proj))


# -- `print -o` (the headless duplex command) got the same two guards in #16 --


def test_12_print_refuses_a_pass_file_that_is_a_source_pdf(tmp_path):
    src = tmp_path / "job.front.pdf"
    shutil.copyfile("tests/fixtures/sample.pdf", src)
    before = src.read_bytes()
    pages = load_pdf(str(src))
    proj = tmp_path / "book.deckle"
    save_project(Project(pages, LayoutSettings(paper=(612, 792), gutter_pt=0, binding_edge="left"), printer="generic"), str(proj))
    assert main(["print", str(proj), "--profile", "generic_face_up_in_order", "-o", str(tmp_path / "job.pdf")]) == 1
    assert src.read_bytes() == before


def test_13_print_with_nothing_to_print_writes_no_files(tmp_path):
    src = tmp_path / "source.pdf"
    shutil.copyfile("tests/fixtures/sample.pdf", src)
    pages = [SourcePage(p.ref, p.rotate_deg, True) for p in load_pdf(str(src))]
    proj = tmp_path / "skip.deckle"
    save_project(Project(pages, LayoutSettings(paper=(612, 792), gutter_pt=0, binding_edge="left"), printer="generic"), str(proj))
    assert main(["print", str(proj), "--profile", "generic_face_up_in_order", "-o", str(tmp_path / "job.pdf")]) == 1
    assert not list(tmp_path.glob("job.*"))


def test_14_print_without_output_stays_a_plan(book, capsys):
    proj, _, _ = book
    assert main(["print", str(proj), "--profile", "generic_face_up_in_order"]) == 0  # plan only: never reaches a printer
