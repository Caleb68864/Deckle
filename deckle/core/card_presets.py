"""Card size trade conventions, not a standard. Printed output is unverified.

Poker and bridge sizes are trade conventions, not a formal standard. Other
listed sizes have owner-supplied, unconfirmed sources. Nothing is checked on
paper; use the notice wherever these presets are presented.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from deckle.core.models import CardSettings

UNVERIFIED_NOTICE: str = (
    "Not verified on paper: card sizes, corner guides and cut order have not been "
    "checked against a real printer, guillotine or corner punch. Print one sheet "
    "and test-cut before a full run."
)


@dataclass(frozen=True)
class CardPreset:
    key: str
    label: str
    width_pt: float
    height_pt: float
    source: str


_WIKIPEDIA_SOURCE = "Wikipedia, Standard 52-card deck (trade convention, no formal standard)"
_UNCONFIRMED_SOURCE = "owner-supplied; source unconfirmed"

CARD_PRESETS: tuple[CardPreset, ...] = (
    CardPreset("poker", "Poker", 180.0, 252.0, _WIKIPEDIA_SOURCE),
    CardPreset("bridge", "Bridge", 162.0, 252.0, _WIKIPEDIA_SOURCE),
    CardPreset("tarot", "Tarot", 198.0, 342.0, _UNCONFIRMED_SOURCE),
    CardPreset("mini_us", "Mini (US)", 126.0, 180.0, _UNCONFIRMED_SOURCE),
    CardPreset("mini_euro", "Mini Euro", 44 * 72 / 25.4, 68 * 72 / 25.4, _UNCONFIRMED_SOURCE),
)


def get_preset(key: str) -> CardPreset:
    """Return a preset by key."""
    for preset in CARD_PRESETS:
        if preset.key == key:
            return preset
    valid = ", ".join(preset.key for preset in CARD_PRESETS)
    raise ValueError(f"unknown card preset {key!r}; valid keys: {valid}")


def apply_preset(settings: CardSettings, key: str) -> CardSettings:
    """Replace only the card dimensions with a preset."""
    preset = get_preset(key)
    return replace(settings, width_pt=preset.width_pt, height_pt=preset.height_pt)


def matching_preset(settings: CardSettings) -> str | None:
    """Return the matching preset key for the same orientation, if any."""
    for preset in CARD_PRESETS:
        if (abs(settings.width_pt - preset.width_pt) <= 0.01
                and abs(settings.height_pt - preset.height_pt) <= 0.01):
            return preset.key
    return None
