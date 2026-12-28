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


def test_resave_works_when_the_original_source_is_gone_but_the_asset_exists(tmp_path, monkeypatch):
    project, _ = image_project(tmp_path, monkeypatch)
    first_dir = tmp_path / "a"
    first_dir.mkdir()
    save_project(project, str(first_dir / "book.deckle"))
    reopened = load_project(str(first_dir / "book.deckle"))
    second_dir = tmp_path / "b"
    second_dir.mkdir()
    second = second_dir / "copy.deckle"
    save_project(reopened, str(second))
    shutil.rmtree(first_dir)
    shutil.rmtree(tmp_path / "data")
    # Ctrl+S after the original (and the import store) vanished must still work.
    save_project(reopened, str(second))  # still points at the deleted /a assets
    assert load_project(str(second)).pages[0].ref.sha256 == project.pages[0].ref.sha256


def test_a_crafted_digest_cannot_escape_the_assets_folder(tmp_path, monkeypatch):
    project, _ = image_project(tmp_path, monkeypatch)
    ref = replace(project.pages[0].ref, sha256="../../escape", managed_import=True)
    bad = Project(pages=[replace(project.pages[0], ref=ref)], layout=project.layout, printer=None)
    with pytest.raises(OSError):
        save_project(bad, str(tmp_path / "evil.deckle"))
    assert not (tmp_path / "escape.pdf").exists()


def test_print_fingerprint_survives_save_and_reopen(tmp_path, monkeypatch):
    from deckle.core.plan_digest import plan_digest
    from deckle.core.planning import impose_project

    project, _ = image_project(tmp_path, monkeypatch)
    before = plan_digest(impose_project(project))
    save_project(project, str(tmp_path / "book.deckle"))
    after = plan_digest(impose_project(load_project(str(tmp_path / "book.deckle"))))
    assert after == before  # resuming a print run after reopening must still match


def test_card_images_still_travel_when_the_data_dir_changes_before_save(tmp_path, monkeypatch):
    from deckle.core.card_import import import_card_images
    from deckle.core.models import CardDeck, CardEntry, CardFace, CardSettings

    _, images = image_project(tmp_path, monkeypatch)
    assets = import_card_images([str(images / "1.png")]).assets
    deck = CardDeck(assets, (CardEntry("card", CardFace(assets[0].id), None, 1, False),), CardSettings(), "individual", None)
    project = Project([], LayoutSettings((612, 792), 0, "left"), None, "cards", deck)
    # The store the PDFs were imported into is no longer the one data_dir() names.
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "other-data"))
    folder = tmp_path / "saved"
    folder.mkdir()
    save_project(project, str(folder / "cards.deckle"))
    saved = json.loads((folder / "cards.deckle").read_text())
    stored = saved["card_deck"]["assets"][0]["page"]
    assert not Path(stored["path"]).is_absolute()
    assert list((folder / "cards.deckle.assets").glob("*.pdf"))


def test_repeat_saves_do_not_rehash_unchanged_files(tmp_path, monkeypatch):
    from deckle.core import project_io

    project, _ = image_project(tmp_path, monkeypatch)
    path = tmp_path / "book.deckle"
    save_project(project, str(path))
    save_project(project, str(path))  # warm the cache
    reads = []
    real = project_io._sha256_file
    monkeypatch.setattr(project_io, "_sha256_file", lambda p: reads.append(p) or real(p))
    for _ in range(3):
        save_project(project, str(path))
    assert reads == []  # both source and asset digests were remembered


def test_changed_asset_bytes_are_still_noticed_despite_the_hash_cache(tmp_path, monkeypatch):
    project, _ = image_project(tmp_path, monkeypatch)
    path = tmp_path / "book.deckle"
    save_project(project, str(path))
    asset = next((tmp_path / "book.deckle.assets").glob("*.pdf"))
    save_project(project, str(path))
    asset.write_bytes(asset.read_bytes() + b"\n%tampered")
    with pytest.raises(OSError):
        save_project(project, str(path))


def test_autosave_through_appstate_does_not_copy_assets(tmp_path, monkeypatch):
    from deckle.app.state import AppState, toggle_skip

    class Immediate:
        def __init__(self, interval, function, args=None, kwargs=None):
            self.function, self.args, self.kwargs = function, args or [], kwargs or {}
            self.daemon = False
        def start(self):
            self.function(*self.args, **self.kwargs)
        def cancel(self):
            pass

    project, _ = image_project(tmp_path, monkeypatch)
    state = AppState(project, timer_factory=Immediate)
    state.mutate(lambda p: toggle_skip(p, 0))
    autosave = Path(state.autosave_path)
    assert autosave.exists()
    assert not list(autosave.parent.glob("*.assets"))
    assert Path(json.loads(autosave.read_text())["pages"][0]["path"]).is_absolute()


def _saved_book(tmp_path, monkeypatch):
    project, _ = image_project(tmp_path, monkeypatch)
    path = tmp_path / "book.deckle"
    save_project(project, str(path))
    return path, json.loads(path.read_text())


@pytest.mark.parametrize("bad", ["../other.pdf", "somewhere/x.pdf", "book.deckle.assets/../x.pdf", "x.assets/notthedigest.pdf", "..\\..\\x.assets/{sha}.pdf", "D:x.assets/{sha}.pdf"])
def test_a_managed_flag_on_a_path_outside_the_assets_folder_is_refused(tmp_path, monkeypatch, bad):
    path, data = _saved_book(tmp_path, monkeypatch)
    data["pages"][0]["path"] = bad.replace("{sha}", data["pages"][0]["sha256"])
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        load_project(str(path), check_sources=False)


def test_a_managed_flag_on_an_arbitrary_file_is_not_copied_on_save(tmp_path, monkeypatch):
    path, data = _saved_book(tmp_path, monkeypatch)
    secret = tmp_path / "private.pdf"
    asset = next((tmp_path / "book.deckle.assets").glob("*.pdf"))
    secret.write_bytes(asset.read_bytes())
    data["pages"][0]["path"] = str(secret)
    path.write_text(json.dumps(data))
    loaded = load_project(str(path))
    assert loaded.pages[0].ref.managed_import is False
    out = tmp_path / "out.deckle"
    save_project(loaded, str(out))
    assert not (tmp_path / "out.deckle.assets").exists()
    assert json.loads(out.read_text())["pages"][0]["path"] == str(secret)


def test_a_renamed_project_file_still_finds_its_assets_folder(tmp_path, monkeypatch):
    path, _ = _saved_book(tmp_path, monkeypatch)
    path.rename(tmp_path / "renamed.deckle")
    loaded = load_project(str(tmp_path / "renamed.deckle"))
    assert Path(loaded.pages[0].ref.path).is_file()


def test_same_size_same_mtime_rewrite_of_an_asset_is_still_noticed(tmp_path, monkeypatch):
    import os
    project, _ = image_project(tmp_path, monkeypatch)
    path = tmp_path / "book.deckle"
    save_project(project, str(path))
    asset = next((tmp_path / "book.deckle.assets").glob("*.pdf"))
    save_project(project, str(path))  # caches the asset's digest
    stat = asset.stat()
    data = bytearray(asset.read_bytes())
    data[-1] ^= 0xFF
    asset.write_bytes(bytes(data))
    os.utime(asset, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    with pytest.raises(OSError):
        save_project(project, str(path))
