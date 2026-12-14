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
