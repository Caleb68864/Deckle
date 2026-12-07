import hashlib
import json

import pikepdf

from deckle.cli import main
from deckle.cli.commands import _card_info_data
from deckle.core.models import (
    CardAsset, CardDeck, CardEntry, CardFace, CardSettings, LayoutSettings,
    Project, SourcePage, SourceRef,
)
from deckle.core.project_io import load_project, save_project


def saved_deck(tmp_path, *, copies=1, paired=True, width=180, height=252):
    assets = []
    for name in ("front", "back"):
        path = tmp_path / f"{name}.pdf"
        pdf = pikepdf.Pdf.new()
        pdf.add_blank_page(page_size=(100, 140))
        pdf.save(path)
        pdf.close()
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        assets.append(CardAsset(name, name + ".png", str(tmp_path / (name + ".png")), "b" * 64,
                                SourcePage(SourceRef(str(path), 0, sha, 100, 140), 0, False)))
    entry = CardEntry("one", CardFace("front"), CardFace("back") if paired else None, copies)
    project = Project([], LayoutSettings((612, 792), 18, "left"), None, "cards",
                      CardDeck(tuple(assets), (entry,), CardSettings(width_pt=width, height_pt=height)))
    path = tmp_path / "cards.deckle"
    save_project(project, str(path))
    return path, assets


def test_01_cuts_writes_pdf(tmp_path, capsys):
    source, _ = saved_deck(tmp_path)
    output = tmp_path / "cuts.pdf"
    assert main(["card-cuts", str(source), "-o", str(output)]) == 0
    with pikepdf.open(output) as pdf:
        page = pdf.pages[0]
        assert [float(v) for v in page.mediabox] == [0, 0, 612, 792]
    assert "cuts: 10 (4 horizontal, then 6 vertical)" in capsys.readouterr().out


def test_02_cuts_prints_notice(tmp_path, capsys):
    source, _ = saved_deck(tmp_path)
    assert main(["card-cuts", str(source), "-o", str(tmp_path / "cuts.pdf")]) == 0
    assert "Not verified on paper" in capsys.readouterr().out


def test_03_cuts_json(tmp_path, capsys):
    source, _ = saved_deck(tmp_path)
    output = tmp_path / "cuts.pdf"
    assert main(["card-cuts", str(source), "-o", str(output), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert len(data["cuts"]) == 10
    assert data["cuts"][0]["number"] == 1 and data["cuts"][0]["orientation"] == "horizontal"
    assert data["cuts"][0]["position_pt"] == 651.0
    assert data["verified_on_paper"] is False and data["summary"]["total"] == 10
    assert output.exists()


def test_04_cuts_refuses_source_and_assets(tmp_path, capsys):
    source, assets = saved_deck(tmp_path)
    source_before = source.read_bytes()
    asset_path = assets[0].page.ref.path
    asset_before = open(asset_path, "rb").read()
    assert main(["card-cuts", str(source), "-o", str(source)]) == 1
    assert main(["card-cuts", str(source), "-o", asset_path]) == 1
    capsys.readouterr()
    assert source.read_bytes() == source_before
    assert open(asset_path, "rb").read() == asset_before


def test_05_cuts_book_project_rejected(tmp_path, capsys):
    source = tmp_path / "book.deckle"
    save_project(Project([], LayoutSettings((612, 792), 18, "left"), None, "book"), str(source))
    assert main(["card-cuts", str(source), "-o", str(tmp_path / "cuts.pdf")]) == 1
    assert "card-apply works on card projects" in capsys.readouterr().err


def test_06_cuts_card_too_big(tmp_path, capsys):
    source, _ = saved_deck(tmp_path, width=700, height=900)
    output = tmp_path / "cuts.pdf"
    assert main(["card-cuts", str(source), "-o", str(output)]) == 1
    assert "no card fits on this sheet" in capsys.readouterr().err
    assert not output.exists()


def test_07_info_json_has_utilisation(tmp_path, capsys):
    source, _ = saved_deck(tmp_path, copies=100)
    assert main(["info", str(source), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    u = data["utilisation"]
    assert u["current_capacity"] == 6 and u["rotated_capacity"] == 8
    assert u["suggest_rotate"] is True and u["current_sheets"] == 17 and u["rotated_sheets"] == 13
    assert data["cut_count"] == 10 and data["verified_on_paper"] is False


def test_08_info_text_lines(tmp_path, capsys):
    source, _ = saved_deck(tmp_path, copies=100)
    assert main(["info", str(source)]) == 0
    out = capsys.readouterr().out
    assert "kind: cards" in out and "sheet count:" in out
    assert "utilisation:" in out and "rotation suggested: yes" in out
    assert "corner guides: none" in out and "cut count: 10" in out and "Not verified on paper" in out
    assert out.index("kind: cards") < out.index("sheet count:") < out.index("utilisation:")


def test_09_info_existing_keys_unchanged(tmp_path):
    source, _ = saved_deck(tmp_path, copies=3)
    project = load_project(str(source))
    data = _card_info_data(project)
    old_keys = {"entry_count", "active_copy_count", "sheets", "columns", "rows"}
    assert old_keys <= data.keys()
    assert data["entry_count"] == len(project.card_deck.cards)
    assert data["active_copy_count"] == 3
    assert data["sheets"] == 1 and data["columns"] == 3 and data["rows"] == 2


def test_10_info_guides_reported(tmp_path, capsys):
    source, _ = saved_deck(tmp_path)
    updated = tmp_path / "updated.deckle"
    assert main(["card-apply", str(source), "-o", str(updated), "--cut-marks", "--corner-guide", "punch"]) == 0
    capsys.readouterr()
    assert main(["info", str(updated), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["corner_guide"] == "punch"


def test_11_info_incomplete_deck_still_succeeds(tmp_path, capsys):
    source, _ = saved_deck(tmp_path, paired=False)
    assert main(["info", str(source), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["status"] == "incomplete" and data["utilisation"] is not None


def test_12_apply_then_info_rotation_flips(tmp_path, capsys):
    source, _ = saved_deck(tmp_path)
    updated = tmp_path / "rotated.deckle"
    assert main(["card-apply", str(source), "-o", str(updated), "--rotate-cards"]) == 0
    capsys.readouterr()
    assert main(["info", str(updated)]) == 0
    assert "rotation suggested: no" in capsys.readouterr().out
