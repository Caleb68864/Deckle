from __future__ import annotations

from pathlib import Path

from deckle.cli.options import build_parser
from deckle.core.card_presets import CARD_PRESETS, UNVERIFIED_NOTICE


GUIDE = Path(__file__).resolve().parents[1] / "docs" / "GUIDE.md"


def _section() -> str:
    text = GUIDE.read_text(encoding="utf-8")
    return text.split("#### Card sizes and cut aids", 1)[1].split("\n### ", 1)[0]


def test_01_section_exists():
    assert "#### Card sizes and cut aids" in GUIDE.read_text(encoding="utf-8")


def test_02_every_preset_listed():
    section = _section()
    for preset in CARD_PRESETS:
        assert preset.label in section
        if preset.key == "mini_euro":
            assert "44 × 68 mm" in section
        else:
            assert f"{preset.width_pt / 72:g} × {preset.height_pt / 72:g}" in section


def test_03_sources_cited():
    section = _section()
    assert "https://en.wikipedia.org/wiki/Standard_52-card_deck" in section
    assert "not been confirmed" in section or "unconfirmed" in section


def test_04_unverified_sentence():
    rendered_text = " ".join(_section().replace(">", " ").split())
    assert UNVERIFIED_NOTICE in rendered_text


def test_05_worked_example_numbers():
    section = _section().lower()
    assert "10 cuts" in section or "ten cuts" in section
    for number in ("56.2", "74.9", "17", "13"):
        assert number in section


def test_06_cli_commands_documented_and_real():
    section = _section()
    assert all(command in section for command in ("card-presets", "card-apply", "card-cuts"))
    parser = build_parser()
    parser.parse_args(["card-presets"])
    parser.parse_args(["card-cuts", "x.deckle", "-o", "x.pdf"])
    parser.parse_args(["card-apply", "x.deckle", "-o", "y.deckle", "--preset", "poker"])


def test_07_flags_documented():
    section = _section()
    for flag in ("--corner-guide", "--corner-radius-mm", "--rotate-cards", "--cut-marks"):
        assert flag in section


def test_08_no_overclaim_words():
    section = _section().lower()
    for phrase in ("guaranteed", "exact fit", "perfectly", "calibrated"):
        assert phrase not in section
    assert "is verified" not in section
    assert "was verified" not in section


def test_09_old_caveat_kept():
    assert "Physical duplex alignment has not been tested for this feature yet" in GUIDE.read_text(encoding="utf-8")


def test_10_panel_names_match():
    section = _section()
    for label in ("Card size", "Save cut-order sheet", "Rotate cards 90 degrees"):
        assert label in section
