"""Image-derived projects can travel without the machine-local import store."""
import json
import shutil
from dataclasses import replace
from pathlib import Path

import pytest
from PIL import Image

from deckle.core.loader import load_image_dir
from deckle.core.models import LayoutSettings, Project
from deckle.core.project_io import load_project, save_project


def image_project(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    images = tmp_path / "images"
    images.mkdir()
    Image.new("RGB", (60, 80), "red").save(images / "1.png", dpi=(72, 72))
    pages = load_image_dir(str(images))
    return Project(pages=list(pages), layout=LayoutSettings(paper=(612.0, 792.0), gutter_pt=0, binding_edge="left"), printer=None), images


def test_saved_images_reopen_after_store_and_originals_are_gone(tmp_path, monkeypatch):
    project, images = image_project(tmp_path, monkeypatch)
    original_ref = project.pages[0].ref
    original = tmp_path / "original"
    original.mkdir()
    path = original / "book.deckle"
    save_project(project, str(path))
    saved = json.loads(path.read_text())
    assert not Path(saved["pages"][0]["path"]).is_absolute()
    assert project.pages[0].ref == original_ref  # saving does not mutate the live document
    moved = tmp_path / "moved"
    shutil.copytree(original, moved)
    shutil.rmtree(original)
    shutil.rmtree(tmp_path / "data")
    shutil.rmtree(images)
    monkeypatch.chdir(tmp_path)
    loaded = load_project(str(moved / "book.deckle"))
    assert Path(loaded.pages[0].ref.path).is_file()
    assert loaded.pages[0].ref.sha256 == original_ref.sha256
    assert loaded.pages[0].ref.page_index == original_ref.page_index


def test_save_as_copies_assets_and_repeat_save_does_not_duplicate(tmp_path, monkeypatch):
    project, _ = image_project(tmp_path, monkeypatch)
    path = tmp_path / "first.deckle"
    save_project(project, str(path))
    reopened = load_project(str(path))
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    second = elsewhere / "second.deckle"
    save_project(reopened, str(second))
    save_project(reopened, str(second))
    assert len(list((elsewhere / "second.deckle.assets").glob("*.pdf"))) == 1
    shutil.rmtree(tmp_path / "first.deckle.assets")
    assert load_project(str(second)).pages[0].ref.sha256 == project.pages[0].ref.sha256


def test_damaged_asset_is_not_overwritten_and_project_stays_intact(tmp_path, monkeypatch):
    project, _ = image_project(tmp_path, monkeypatch)
    path = tmp_path / "book.deckle"
    save_project(project, str(path))
    before = path.read_bytes()
    asset = next((tmp_path / "book.deckle.assets").glob("*.pdf"))
    asset.write_bytes(b"edited")
    with pytest.raises(OSError, match="not overwriting"):
        save_project(project, str(path))
    assert path.read_bytes() == before
    assert asset.read_bytes() == b"edited"


def test_old_image_imports_gain_portable_references_but_autosaves_stay_local(tmp_path, monkeypatch):
    project, _ = image_project(tmp_path, monkeypatch)
    page = project.pages[0]
    legacy = replace(project, pages=[replace(page, ref=replace(page.ref, managed_import=False))])
    path = tmp_path / "legacy.deckle"
    save_project(legacy, str(path))
    assert json.loads(path.read_text())["pages"][0]["managed_import"] is True
    autosave = tmp_path / "job.deckle.autosave"
    save_project(project, str(autosave), copy_imports=False)
    assert not (tmp_path / "job.deckle.autosave.assets").exists()
    assert Path(json.loads(autosave.read_text())["pages"][0]["path"]).is_absolute()


def test_card_images_travel_with_their_normalized_pdfs(tmp_path, monkeypatch):
    from deckle.core.card_import import import_card_images
    from deckle.core.models import CardDeck, CardEntry, CardFace, CardSettings

    _, images = image_project(tmp_path, monkeypatch)
    assets = import_card_images([str(images / "1.png")]).assets
    deck = CardDeck(assets, (CardEntry("card", CardFace(assets[0].id), None, 1, False),), CardSettings(), "individual", None)
    project = Project([], LayoutSettings((612, 792), 0, "left"), None, "cards", deck)
    folder = tmp_path / "saved"
    folder.mkdir()
    save_project(project, str(folder / "cards.deckle"))
    moved = tmp_path / "moved"
    shutil.copytree(folder, moved)
    shutil.rmtree(folder)
    shutil.rmtree(tmp_path / "data")
    shutil.rmtree(images)
    loaded = load_project(str(moved / "cards.deckle"))
    assert loaded.kind == "cards"
    assert Path(loaded.card_deck.assets[0].page.ref.path).is_file()
    assert loaded.card_deck.cards == deck.cards
