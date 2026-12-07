Depends: 03
Verify: tests/test_card_utilisation.py
Requires: deckle/core/card_utilisation.py, tests/test_card_utilisation.py

# 05 - Sheet utilisation readout and rotation helper

## Goal

Say how many cards fit per sheet upright and rotated 90 degrees, how much of the sheet is
card, and suggest rotating when that fits more. Also provide the helper that turns a deck
into its rotated form. Pure core.

## Allowed files

`deckle/core/card_utilisation.py` (new), `tests/test_card_utilisation.py` (new), `reports/05.md`.

## Read

README.md "Binding names" and "Worked example"; `card_layout.card_grid`; `CardDeck`, `CardFace`,
`CardEntry` in `models.py`.

## Build

`card_utilisation(settings, paper_pt, copies=0)`:
- Current fit from `card_grid(settings, paper_pt)` (its `ValueError` propagates).
- Rotated fit from `card_grid(replace(settings, width_pt=settings.height_pt, height_pt=settings.width_pt), paper_pt)`
  (margins, gaps, border, bleed unchanged); if that raises `ValueError` (does not fit, or too many),
  rotated columns, rows and capacity are all 0.
- `*_sheets` = `ceil(copies / capacity)` when `copies > 0` and capacity > 0, else 0.
- `*_used_percent` = `capacity * width_pt * height_pt / (W * H) * 100` (finished card area,
  not counting bleed), a float, not rounded.
- `suggest_rotate` = `rotated_capacity > current_capacity`.

`utilisation_text(u)` returns exactly one line, no trailing newline:
- no suggestion: `"{c}x{r} = {n} per sheet; cards cover {p:.1f}% of the sheet."`
- suggestion: `"{c}x{r} = {n} per sheet; cards cover {p:.1f}% of the sheet. Rotating the cards 90 degrees would fit {c2}x{r2} = {n2} per sheet (+{d}), covering {p2:.1f}%."`
  and, when `copies > 0`, append `" Sheets for {copies} cards: {s1} now, {s2} rotated."` to either form.
  (`x` is the ASCII letter. No claim about print quality.)

Example (worked example): `utilisation_text(card_utilisation(CardSettings(), (612,792), 100))` is
`"3x2 = 6 per sheet; cards cover 56.2% of the sheet. Rotating the cards 90 degrees would fit 2x4 = 8 per sheet (+2), covering 74.9%. Sheets for 100 cards: 17 now, 13 rotated."`

`rotated_deck(deck)`: new `CardDeck` with width/height swapped and every face's `rotate_deg`
increased by 90 modulo 360: each entry's `front`, each entry's `back` (when not `None`), and
`shared_back` (when not `None`). Everything else (assets, copies, skipped, margins...) is
unchanged. Applying it twice gives back width/height and faces rotated 180, and four times the original.
Docstring: after rotating, how the back lands after the sheet is flipped has not been
checked on paper; the planner mirrors backs as before.

## Tests (`tests/test_card_utilisation.py`)

1. `test_01_worked_example_counts`: default on Letter: current 3 x 2 = 6, rotated 2 x 4 = 8, suggest true.
2. `test_02_used_percent`: current within 0.05 of 56.15; rotated within 0.05 of 74.87.
3. `test_03_text_with_suggestion`: exactly the example string above (copies 100).
4. `test_04_no_suggestion_when_equal_or_worse`: border off: 9 upright, 8 rotated, `suggest_rotate` false, text has no "Rotating".
5. `test_05_equal_counts_do_not_suggest`: border on, cut marks on: 6 vs 6, no suggestion.
6. `test_06_sheet_counts`: copies 100 gives 17 and 13; copies 0 gives 0 and 0 and the text has no "Sheets for".
7. `test_07_rotated_does_not_fit`: a 600 x 700 pt card on Letter with margins 0 and border off: current 1 x 1, rotated 0 capacity and no suggestion, no exception.
8. `test_08_card_too_big_raises`: a card that fits neither way raises `ValueError` from the current fit.
9. `test_09_rotated_deck_swaps_size`: width/height swapped, other settings equal.
10. `test_10_rotated_deck_rotates_every_face`: two entries (one with a back, one without) plus a shared back: fronts and backs and `shared_back` go 0 -> 90, 270 -> 0; `None` backs stay `None`.
11. `test_11_rotated_deck_twice_and_four_times`: four applications equal the original deck; two give 180 degrees.
12. `test_12_rotated_deck_plans`: `impose_cards` of `rotated_deck(deck)` for a valid one-card deck succeeds and its trim rect is 252 wide and 180 high (read it from `sheet.front.pages[0].card.trim_rect_pt`). Build the deck with the helper pattern in `tests/test_card_layout.py` (copy it).

## Acceptance

Twelve tests pass; no Qt import; module docstring states that nothing here was checked on paper.
