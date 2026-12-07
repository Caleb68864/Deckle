Depends: 02
Verify: tests/test_card_corner_guides.py tests/test_card_layout.py tests/test_card_layout_properties.py tests/test_card_digest.py
Requires: tests/test_card_corner_guides.py

# 03 - Corner-guide marks in the card sheet planner

## Goal

When `settings.corner_guide != "none"`, each card on the **front** side gets short ticks
pointing at its four corners, drawn in the existing cut-mark margin outside the bleed.
With the guide `"none"` the plan is identical to today.

## Allowed files

Edit `deckle/core/card_layout.py` only (add `corner_guide_marks`, extend the marks loop
inside `impose_cards`); create `tests/test_card_corner_guides.py`; report `reports/03.md`.
Do not touch `export.py`: it already strokes every mark kind as a solid 0.5 pt line.

## Read

`card_layout.py` (`_cut_marks`, `impose_cards`), `Mark` in `models.py` (spec 02 added the kinds
`corner_round` and `corner_punch`; the validator guarantees `cut_marks` is on when a guide is).

## Build

`corner_guide_marks(bleed_rect, kind)`; `bleed_rect = (bx, by, bw, bh)`; `kind` is
`"rounded"` or `"punch"` (other values: `ValueError`). For each corner point `C` of the
bleed rectangle with outward signs `(sx, sy)` in `{-1, +1}`:

- `rounded`: one `Mark("corner_round", Cx+sx*1, Cy+sy*1, Cx+sx*2.5, Cy+sy*2.5)`.
- `punch`: the same diagonal as `corner_punch`, plus a cross tick perpendicular to it at its
  outer end `P = (Cx+sx*2.5, Cy+sy*2.5)`: from `P - 0.75*(sx, -sy)` to `P + 0.75*(sx, -sy)`.
  So four corners give 4 marks for rounded and 8 for punch.
- Order: corners in the order (left,bottom), (right,bottom), (left,top), (right,top); within a
  corner, diagonal first.

All offsets are at most 2.5 pt past the bleed edge, inside the 3 pt margin `cut_marks` reserves.
In `impose_cards`, after the existing `_cut_marks` extension and only for front marks, extend
with `corner_guide_marks(...)` when the guide is not `"none"`. Backs get no marks (as with cut marks).
The radius is not used here: the marks only point at corners; the radius is shown on the
cut-order template (spec 04). Say that in the docstring.

Example: poker card trim (30, 399, 180, 252), bleed 3 so bleed rect (27, 396, 186, 258); lower-left
corner C = (27, 396), (sx, sy) = (-1, -1): rounded mark runs (26, 395) to (24.5, 393.5).

## Tests (`tests/test_card_corner_guides.py`)

Build decks like `tests/test_card_layout.py` does (copy its helper; do not import it).
1. `test_01_rounded_mark_count_and_kind`: one card, guide rounded, marks of kind `corner_round` = 4.
2. `test_02_punch_mark_count_and_kind`: punch gives 8 marks, all `corner_punch`.
3. `test_03_lower_left_coordinates`: for `corner_guide_marks((27,396,186,258),"rounded")` the first mark is (26,395,24.5,393.5) within 1e-9.
4. `test_04_punch_cross_tick`: for the same rect the second `punch` mark runs from (25.25, 392.75) to (23.75, 394.25) within 1e-9.
5. `test_05_marks_stay_in_the_margin`: for every guide mark every endpoint is within 3.0 pt outside the bleed rect and outside the trim rect.
6. `test_06_front_only`: back side `marks` is empty with guides on.
7. `test_07_none_is_identical`: the planned marks with guide `"none"` equal the marks produced by a settings copy that never mentioned guides (same call, compare tuples) and contain no `corner_*` kind.
8. `test_08_cut_marks_still_present`: with guides on, the `cut_line` marks equal those with guides off.
9. `test_09_one_set_per_card_on_a_full_sheet`: default Letter poker (border on, bleed 3) with `cut_marks=True` and rounded guides and 6 copies: the grid is 3 x 2, and the front side has 24 `corner_round` marks.
10. `test_10_unknown_kind_raises`: `corner_guide_marks(rect, "square")` raises `ValueError`.
11. `test_11_guides_do_not_change_grid`: `card_grid` with guide on equals `card_grid` with guide off.
12. `test_12_exported_pdf_contains_the_marks`: export a one-card plan with punch guides (see how `tests/test_card_export.py` exports; copy the call) and assert the first front page content stream contains more stroke operators than the same export with guides off.

## Acceptance

Twelve tests pass; the listed existing card tests pass unedited, including the digest tests
(a plan with guide `"none"` digests exactly as before).
