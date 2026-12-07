import hashlib
import json

import pikepdf

from deckle.cli import main
from deckle.core.models import CardAsset, CardDeck, CardEntry, CardFace, CardSettings, LayoutSettings, Project, SourcePage, SourceRef
from deckle.core.project_io import load_project, save_project
from deckle.core.card_utilisation import card_utilisation, utilisation_text


def saved_deck(tmp_path):
    assets = []
    for name in ("front", "back"):
        path = tmp_path / f"{name}.pdf"
        pdf = pikepdf.Pdf.new()
        pdf.add_blank_page(page_size=(100, 140))
        pdf.save(path)
        pdf.close()
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assets.append(CardAsset(name, name + ".png", str(path), digest,
                                SourcePage(SourceRef(str(path), 0, digest, 100, 140), 0, False)))
    entry = CardEntry("one", CardFace("front"), CardFace("back"))
    project = Project([], LayoutSettings((612, 792), 18, "left"), None, "cards",
                      CardDeck(tuple(assets), (entry,), CardSettings()))
    path = tmp_path / "cards.deckle"
    save_project(project, str(path))
    return path, assets


def test_01_presets_text_lists_five(capsys):
    assert main(["card-presets"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert [line.split()[0] for line in lines[:5]] == ["poker", "bridge", "tarot", "mini_us", "mini_euro"]
    assert "180 x 252 pt" in lines[0] and "63.5 x 88.9 mm" in lines[0]


def test_02_presets_text_has_notice(capsys):
    main(["card-presets"])
    output = capsys.readouterr().out
    assert "Not verified on paper" in output and "not a formal standard" in output


def test_03_presets_json(capsys):
    main(["card-presets", "--json"])
    data = json.loads(capsys.readouterr().out)
    assert len(data["presets"]) == 5 and data["verified_on_paper"] is False
    assert abs(next(p for p in data["presets"] if p["key"] == "mini_euro")["width_mm"] - 44) < 1e-6


def test_04_apply_preset_writes_new_project(tmp_path, capsys):
    source, _ = saved_deck(tmp_path)
    before = source.read_bytes()
    out = tmp_path / "out.deckle"
    assert main(["card-apply", str(source), "-o", str(out), "--preset", "bridge"]) == 0
    assert (load_project(out).card_deck.settings.width_pt, load_project(out).card_deck.settings.height_pt) == (162, 252)
    assert source.read_bytes() == before


def test_05_apply_unknown_preset(tmp_path, capsys):
    source, _ = saved_deck(tmp_path)
    out = tmp_path / "out.deckle"
    assert main(["card-apply", str(source), "-o", str(out), "--preset", "nope"]) == 1
    assert "nope" in capsys.readouterr().err and not out.exists()


def test_06_apply_guides_need_cut_marks(tmp_path, capsys):
    source, _ = saved_deck(tmp_path)
    out = tmp_path / "out.deckle"
    assert main(["card-apply", str(source), "-o", str(out), "--corner-guide", "rounded"]) == 1
    assert "cut marks" in capsys.readouterr().err
    assert main(["card-apply", str(source), "-o", str(out), "--corner-guide", "rounded", "--cut-marks"]) == 0
    deck = load_project(out).card_deck
    assert deck.settings.corner_guide == "rounded" and deck.settings.cut_marks


def test_07_corner_radius_mm(tmp_path, capsys):
    source, _ = saved_deck(tmp_path)
    out = tmp_path / "out.deckle"
    assert main(["card-apply", str(source), "-o", str(out), "--cut-marks", "--corner-guide", "punch", "--corner-radius-mm", "3"]) == 0
    assert abs(load_project(out).card_deck.settings.corner_radius_pt - 8.5039) < 1e-3


def test_08_rotate_cards(tmp_path, capsys):
    source, _ = saved_deck(tmp_path)
    out = tmp_path / "out.deckle"
    assert main(["card-apply", str(source), "-o", str(out), "--rotate-cards"]) == 0
    output = capsys.readouterr().out
    deck = load_project(out).card_deck
    assert (deck.settings.width_pt, deck.settings.height_pt) == (252, 180)
    assert deck.cards[0].front.rotate_deg == 90 and "not verified on paper" in output


def test_09_refuses_to_overwrite_source_or_assets(tmp_path, capsys):
    source, assets = saved_deck(tmp_path)
    original, asset_original = source.read_bytes(), open(assets[0].page.ref.path, "rb").read()
    assert main(["card-apply", str(source), "-o", str(source)]) == 1
    assert main(["card-apply", str(source), "-o", assets[0].page.ref.path]) == 1
    assert source.read_bytes() == original and open(assets[0].page.ref.path, "rb").read() == asset_original


def test_10_book_project_rejected(tmp_path, capsys):
    source, _ = saved_deck(tmp_path)
    project = load_project(source)
    book = Project([], project.layout, None, "book")
    path = tmp_path / "book.deckle"
    save_project(book, str(path))
    assert main(["card-apply", str(path), "-o", str(tmp_path / "out.deckle")]) == 1
    assert "card-apply works on card projects" in capsys.readouterr().err


def test_11_success_output_lines(tmp_path, capsys):
    source, _ = saved_deck(tmp_path)
    assert main(["card-apply", str(source), "-o", str(tmp_path / "out.deckle")]) == 0
    out = capsys.readouterr().out
    positions = [out.index(text) for text in ("wrote ", "size:", "corner guides:", "rotated:", "Not verified on paper")]
    assert positions == sorted(positions)


def test_12_no_option_copy(tmp_path, capsys):
    source, _ = saved_deck(tmp_path)
    out = tmp_path / "out.deckle"
    assert main(["card-apply", str(source), "-o", str(out)]) == 0
    assert load_project(out).card_deck == load_project(source).card_deck
