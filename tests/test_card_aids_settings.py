import json

import pytest

from deckle.core.cards import validate_card_deck
from deckle.core.models import CardDeck, CardSettings, LayoutSettings, Mark, Project
from deckle.core.project_io import load_project, save_project


ORIGINAL_SETTINGS = {
    "width_pt", "height_pt", "margin_x_pt", "margin_y_pt", "gap_x_pt",
    "gap_y_pt", "border_enabled", "border_width_pt", "bleed_pt", "fit",
    "cut_marks",
}


def saved_deck(tmp_path, settings=None):
    deck = CardDeck((), (), settings or CardSettings())
    project = Project([], LayoutSettings((612, 792), 18, "left"), None, "cards", deck)
    path = tmp_path / "cards.deckle"
    save_project(project, str(path))
    return project, path


def test_01_defaults():
    settings = CardSettings()
    assert settings.corner_guide == "none"
    assert settings.corner_radius_pt == 9.0


def test_02_default_deck_validates():
    validate_card_deck(CardDeck((), (), CardSettings()))


def test_03_guide_needs_cut_marks():
    deck = CardDeck((), (), CardSettings(corner_guide="rounded"))
    with pytest.raises(ValueError, match="cut marks"):
        validate_card_deck(deck)


@pytest.mark.parametrize("guide", ["rounded", "punch"])
def test_04_valid_guides_pass(guide):
    validate_card_deck(CardDeck((), (), CardSettings(corner_guide=guide, cut_marks=True)))


def test_05_bad_guide_name():
    with pytest.raises(ValueError, match="none, rounded or punch"):
        validate_card_deck(CardDeck((), (), CardSettings(corner_guide="square")))


@pytest.mark.parametrize("radius", [0, -1, float("nan"), float("inf"), True])
def test_06_bad_radius_values(radius):
    with pytest.raises(ValueError):
        validate_card_deck(CardDeck((), (), CardSettings(corner_radius_pt=radius)))


def test_07_radius_too_big_only_when_guides_on():
    settings = CardSettings(width_pt=100, height_pt=40, corner_radius_pt=25,
                            corner_guide="rounded", cut_marks=True)
    with pytest.raises(ValueError, match="corner radius"):
        validate_card_deck(CardDeck((), (), settings))
    validate_card_deck(CardDeck((), (), CardSettings(width_pt=100, height_pt=40,
                                                     corner_radius_pt=25)))


def test_08_default_file_is_unchanged(tmp_path):
    _, path = saved_deck(tmp_path)
    payload = json.loads(path.read_text())
    settings = payload["card_deck"]["settings"]
    assert "corner_guide" not in settings
    assert "corner_radius_pt" not in settings
    assert set(settings) == ORIGINAL_SETTINGS


def test_09_round_trip_with_guides(tmp_path):
    project, path = saved_deck(tmp_path, CardSettings(corner_guide="punch",
                                                       corner_radius_pt=6.0,
                                                       cut_marks=True))
    settings = json.loads(path.read_text())["card_deck"]["settings"]
    assert settings["corner_guide"] == "punch"
    assert settings["corner_radius_pt"] == 6.0
    assert load_project(str(path), check_sources=False).card_deck.settings == project.card_deck.settings


def test_10_old_file_loads(tmp_path):
    _, path = saved_deck(tmp_path)
    loaded = load_project(str(path), check_sources=False)
    assert loaded.card_deck.settings.corner_guide == "none"
    assert loaded.card_deck.settings.corner_radius_pt == 9.0


def test_11_radius_alone_is_saved(tmp_path):
    project, path = saved_deck(tmp_path, CardSettings(corner_radius_pt=5.0))
    settings = json.loads(path.read_text())["card_deck"]["settings"]
    assert settings["corner_guide"] == "none"
    assert settings["corner_radius_pt"] == 5.0
    assert load_project(str(path), check_sources=False).card_deck.settings == project.card_deck.settings


def test_12_mark_accepts_new_kinds():
    assert Mark("corner_round", 0, 0, 1, 1).kind == "corner_round"
    assert Mark("corner_punch", 0, 0, 1, 1).kind == "corner_punch"
