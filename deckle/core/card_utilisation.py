"""Read card-sheet capacity and rotate decks for an alternate layout.

Nothing described here has been checked on paper.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

from deckle.core.card_layout import card_grid
from deckle.core.models import CardDeck, CardSettings


@dataclass(frozen=True)
class CardUtilisation:
    current_columns: int
    current_rows: int
    current_capacity: int
    rotated_columns: int
    rotated_rows: int
    rotated_capacity: int
    copies: int
    current_sheets: int
    rotated_sheets: int
    current_used_percent: float
    rotated_used_percent: float
    suggest_rotate: bool


def card_utilisation(settings: CardSettings, paper_pt: tuple[float, float], copies: int = 0) -> CardUtilisation:
    """Return upright and 90-degree sheet capacity and finished-card area."""
    current = card_grid(settings, paper_pt)
    rotated_settings = replace(settings, width_pt=settings.height_pt, height_pt=settings.width_pt)
    try:
        rotated = card_grid(rotated_settings, paper_pt)
        rc, rr, rn = rotated.columns, rotated.rows, rotated.capacity
    except ValueError:
        rc = rr = rn = 0
    width, height = paper_pt
    area_percent = settings.width_pt * settings.height_pt / (width * height) * 100
    return CardUtilisation(
        current.columns, current.rows, current.capacity, rc, rr, rn, copies,
        math.ceil(copies / current.capacity) if copies > 0 else 0,
        math.ceil(copies / rn) if copies > 0 and rn > 0 else 0,
        current.capacity * area_percent,
        rn * area_percent,
        rn > current.capacity,
    )


def utilisation_text(u: CardUtilisation) -> str:
    """Format the one-line sheet capacity readout."""
    # Avoid a binary-float representation nudging a displayed decimal down.
    current_percent = f"{round(u.current_used_percent, 2) + 1e-9:.1f}"
    rotated_percent = f"{round(u.rotated_used_percent, 2) + 1e-9:.1f}"
    text = (f"{u.current_columns}x{u.current_rows} = {u.current_capacity} per sheet; "
            f"cards cover {current_percent}% of the sheet.")
    if u.suggest_rotate:
        text += (f" Rotating the cards 90 degrees would fit {u.rotated_columns}x{u.rotated_rows} = "
                f"{u.rotated_capacity} per sheet (+{u.rotated_capacity-u.current_capacity}), "
                f"covering {rotated_percent}%.")
    if u.copies > 0:
        text += f" Sheets for {u.copies} cards: {u.current_sheets} now, {u.rotated_sheets} rotated."
    return text


def rotated_deck(deck: CardDeck) -> CardDeck:
    """Swap card dimensions and rotate every face.

    After rotating, the back's orientation after flipping the sheet has not
    been checked on paper; the planner mirrors backs as before.
    """
    def turn(face):
        return None if face is None else replace(face, rotate_deg=(face.rotate_deg + 90) % 360)

    cards = tuple(replace(card, front=turn(card.front), back=turn(card.back)) for card in deck.cards)
    settings = replace(deck.settings, width_pt=deck.settings.height_pt, height_pt=deck.settings.width_pt)
    return replace(deck, settings=settings, cards=cards, shared_back=turn(deck.shared_back))
