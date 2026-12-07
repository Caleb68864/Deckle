from dataclasses import replace

import pytest

from deckle.core.card_layout import card_grid
from deckle.core.card_presets import CARD_PRESETS, UNVERIFIED_NOTICE, apply_preset, get_preset, matching_preset
from deckle.core.cards import validate_card_deck
from deckle.core.models import CardDeck, CardSettings


def test_01_keys_and_order():
    assert [preset.key for preset in CARD_PRESETS] == ["poker", "bridge", "tarot", "mini_us", "mini_euro"]


def test_02_point_values():
    assert [(p.width_pt, p.height_pt) for p in CARD_PRESETS[:4]] == [(180, 252), (162, 252), (198, 342), (126, 180)]


def test_03_mini_euro_from_millimetres():
    preset = get_preset("mini_euro")
    assert preset.width_pt == pytest.approx(124.7244, abs=1e-3)
    assert preset.height_pt == pytest.approx(192.7559, abs=1e-3)


def test_04_get_preset_unknown_lists_keys():
    with pytest.raises(ValueError) as error:
        get_preset("jumbo")
    assert "jumbo" in str(error.value) and "poker" in str(error.value)


def test_05_apply_changes_only_size():
    base = replace(CardSettings(), margin_x_pt=23, margin_y_pt=31, cut_marks=True)
    assert apply_preset(base, "bridge") == replace(base, width_pt=162.0, height_pt=252.0)


def test_06_apply_unknown_raises():
    base = CardSettings()
    with pytest.raises(ValueError):
        apply_preset(base, "jumbo")
    assert base == CardSettings()


def test_07_matching_preset():
    assert matching_preset(CardSettings()) == "poker"
    assert matching_preset(apply_preset(CardSettings(), "mini_euro")) == "mini_euro"
    assert matching_preset(replace(CardSettings(), width_pt=181)) is None


def test_08_matching_is_orientation_specific():
    assert matching_preset(replace(CardSettings(), width_pt=252, height_pt=180)) is None


def test_09_every_preset_is_a_valid_deck_setting():
    for preset in CARD_PRESETS:
        validate_card_deck(CardDeck((), (), apply_preset(CardSettings(), preset.key)))


def test_10_every_preset_fits_letter_and_a4():
    for preset in CARD_PRESETS:
        settings = apply_preset(CardSettings(), preset.key)
        for paper in ((612, 792), (595.275590551, 841.88976378)):
            assert card_grid(settings, paper).capacity >= 1


def test_11_notice_wording():
    assert UNVERIFIED_NOTICE.startswith("Not verified on paper")
    assert all(not p.source.startswith("verified") for p in CARD_PRESETS)


def test_12_source_is_recorded():
    assert all("Wikipedia" in get_preset(key).source for key in ("poker", "bridge"))
    assert all("unconfirmed" in get_preset(key).source for key in ("tarot", "mini_us", "mini_euro"))
