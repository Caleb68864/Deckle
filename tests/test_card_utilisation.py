from dataclasses import replace

import pytest

from deckle.core.card_layout import impose_cards
from deckle.core.card_utilisation import card_utilisation, rotated_deck, utilisation_text
from deckle.core.models import CardAsset, CardDeck, CardEntry, CardFace, CardSettings, SourcePage, SourceRef


def asset(name, tmp_path):
    ref = SourceRef(str(tmp_path / f"{name}.pdf"), 0, "a" * 64, 100, 120)
    return CardAsset(name, name + ".png", str(tmp_path / f"{name}.png"), "b" * 64, SourcePage(ref, 0, False))


def deck(tmp_path):
    assets = tuple(asset(name, tmp_path) for name in ("a", "b", "c"))
    cards = (CardEntry("one", CardFace("a"), CardFace("b", 0), 2),
             CardEntry("two", CardFace("c", 270)))
    return CardDeck(assets, cards, CardSettings(), "individual", CardFace("c", 270))


def test_01_worked_example_counts():
    u = card_utilisation(CardSettings(), (612, 792))
    assert (u.current_columns, u.current_rows, u.current_capacity) == (3, 2, 6)
    assert (u.rotated_columns, u.rotated_rows, u.rotated_capacity) == (2, 4, 8)
    assert u.suggest_rotate


def test_02_used_percent():
    u = card_utilisation(CardSettings(), (612, 792))
    assert abs(u.current_used_percent - 56.15) < 0.05
    assert abs(u.rotated_used_percent - 74.87) < 0.05


def test_03_text_with_suggestion():
    u = card_utilisation(CardSettings(), (612, 792), 100)
    assert utilisation_text(u) == ("3x2 = 6 per sheet; cards cover 56.2% of the sheet. "
        "Rotating the cards 90 degrees would fit 2x4 = 8 per sheet (+2), covering 74.9%. "
        "Sheets for 100 cards: 17 now, 13 rotated.")


def test_04_no_suggestion_when_equal_or_worse():
    u = card_utilisation(replace(CardSettings(), border_enabled=False), (612, 792))
    assert (u.current_capacity, u.rotated_capacity, u.suggest_rotate) == (9, 8, False)
    assert "Rotating" not in utilisation_text(u)


def test_05_equal_counts_do_not_suggest():
    s = replace(CardSettings(), cut_marks=True)
    u = card_utilisation(s, (612, 792))
    assert (u.current_capacity, u.rotated_capacity, u.suggest_rotate) == (6, 6, False)
    assert "Rotating" not in utilisation_text(u)


def test_06_sheet_counts():
    assert (card_utilisation(CardSettings(), (612, 792), 100).current_sheets,
            card_utilisation(CardSettings(), (612, 792), 100).rotated_sheets) == (17, 13)
    u = card_utilisation(CardSettings(), (612, 792))
    assert (u.current_sheets, u.rotated_sheets) == (0, 0)
    assert "Sheets for" not in utilisation_text(u)


def test_07_rotated_does_not_fit():
    s = CardSettings(600, 700, 0, 0, 0, 0, False, 0, 0)
    u = card_utilisation(s, (612, 792))
    assert (u.current_columns, u.current_rows, u.current_capacity) == (1, 1, 1)
    assert u.rotated_capacity == 0 and not u.suggest_rotate


def test_08_card_too_big_raises():
    with pytest.raises(ValueError):
        card_utilisation(CardSettings(900, 900, 0, 0, 0, 0, False, 0, 0), (612, 792))


def test_09_rotated_deck_swaps_size(tmp_path):
    original = deck(tmp_path)
    turned = rotated_deck(original)
    assert (turned.settings.width_pt, turned.settings.height_pt) == (252, 180)
    assert replace(turned.settings, width_pt=180, height_pt=252) == original.settings
    assert turned.assets == original.assets and turned.back_mode == original.back_mode
    assert [(c.id, c.copies, c.skipped) for c in turned.cards] == [(c.id, c.copies, c.skipped) for c in original.cards]


def test_10_rotated_deck_rotates_every_face(tmp_path):
    turned = rotated_deck(deck(tmp_path))
    assert [c.front.rotate_deg for c in turned.cards] == [90, 0]
    assert turned.cards[0].back.rotate_deg == 90
    assert turned.cards[1].back is None
    assert turned.shared_back.rotate_deg == 0


def test_11_rotated_deck_twice_and_four_times(tmp_path):
    original = deck(tmp_path)
    twice = rotated_deck(rotated_deck(original))
    assert twice.settings.width_pt == original.settings.width_pt
    assert twice.settings.height_pt == original.settings.height_pt
    assert all(c.front.rotate_deg == (c0.front.rotate_deg + 180) % 360
               for c, c0 in zip(twice.cards, original.cards))
    assert rotated_deck(rotated_deck(twice)) == original


def test_12_rotated_deck_plans(tmp_path):
    original = deck(tmp_path)
    one = replace(original, cards=(replace(original.cards[0], copies=1),))
    plan = impose_cards(rotated_deck(one), (612, 792))
    assert plan.sheets[0].front.pages[0].card.trim_rect_pt[2:] == (252, 180)
