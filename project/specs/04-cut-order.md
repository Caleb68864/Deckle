Depends: 01, 03
Verify: tests/test_card_cuts.py
Requires: deckle/core/card_cuts.py, tests/test_card_cuts.py

# 04 - Cut order: numbered guillotine cuts and the cut-order sheet

## Goal

Compute the guillotine cuts for a full sheet of cards, number them, and write a one-page
PDF that shows them (and, when corner guides are on, a to-scale rounded corner outline).
Pure core: no Qt, no CLI.

## Allowed files

`deckle/core/card_cuts.py` (new), `tests/test_card_cuts.py` (new), report `reports/04.md`.

## Read

`card_layout.py` (`card_grid`, and how `impose_cards` computes `pad` and each card's trim
rect), `deckle/core/dummy.py` (draws Helvetica text with pikepdf: copy the font-resource
approach), `deckle/core/outputs.py` and `export.py` (how PDFs are written safely; use
the same temp-file-then-replace approach you find, and record it).

## Build

Geometry (sheet points, origin bottom-left, `W, H = paper_pt`, `grid = card_grid(...)`,
`pad` = bleed (only if border on) + 3.0 if `cut_marks`, exactly as `impose_cards`):
for row `r`, column `c`, the trim rect is `x = ox + c*(cw+gap_x) + pad`,
`y = H - oy - r*(ch+gap_y) - pad - height`, size `width x height`.

`cut_plan(settings, paper_pt)`:
1. Horizontal edges = every distinct `y` and `y + height` over all rows; vertical edges =
   every distinct `x` and `x + width` over all columns. Values within 1e-6 are one edge.
2. Horizontal cuts are numbered first, **top to bottom** (descending y), spanning the full
   sheet width (`start_pt=0`, `end_pt=W`). Then vertical cuts, **left to right**, spanning
   the full height (`0` to `H`). Numbers start at 1.
3. Rationale (put in the docstring): make every full-width cut first, stack the strips,
   then make every vertical cut through the stack. It is one workable order, not the only one
   and not checked on a real guillotine.
Always plans a full sheet (every grid slot occupied); the last real sheet may be partial,
in which case the same cuts apply and some touch no card. Say so in the PDF footer text.

`cut_order_summary(cuts)` returns `{"horizontal": n, "vertical": m, "total": n+m}`.

`write_cut_order_pdf(settings, paper_pt, path)` writes one page of size `paper_pt`:
- every card's trim rectangle as a 0.25 pt grey (0.6) outline; when `corner_guide != "none"`,
  each outline is drawn with quarter-circle corners of radius `corner_radius_pt` (use four
  Bezier arcs, kappa 0.5523) and the guide name is in the footer;
- each cut as a 0.5 pt black line across its span, with its number in Helvetica 9 pt just
  outside the sheet-edge end (horizontal cuts: at x = 4; vertical cuts: at y = H - 12,
  centred on the line);
- footer, Helvetica 8 pt, bottom-left at y = 8, up to three lines: `Cut order: N cuts (H horizontal, then V vertical).`;
  `Make every horizontal cut across the full sheet, stack the strips, then make the vertical cuts.`;
  and `UNVERIFIED_NOTICE` (import from `deckle.core.card_presets`), wrapped by hand to the page width.
Returns the cut count. Never writes a partial file on failure.
Unsupported `paper_pt` or settings raise the `ValueError` that `card_grid` raises.

Example (README worked example, border on, no marks): cuts 1-4 horizontal at y 651, 399, 393, 141;
5-10 vertical at x 30, 210, 216, 396, 402, 582; `cut_order_summary` is `{"horizontal":4,"vertical":6,"total":10}`.
With the border off the edges are shared: 4 + 4 = 8 cuts.

## Tests (`tests/test_card_cuts.py`)

1. `test_01_worked_example_numbers`: default settings on Letter: the ten cuts in the example above (orientation, number, position within 1e-6).
2. `test_02_border_off_shares_edges`: `border_enabled=False`: 4 horizontal + 4 vertical = 8; numbers 1..8 consecutive.
3. `test_03_gap_makes_extra_cuts`: border off, gap 4 pt both ways: get `rows` and `columns` from `card_grid` and assert the total is `2*rows + 2*columns` (gaps keep the two sides of a gap as separate cuts).
4. `test_04_spans`: every horizontal cut has start 0 and end 612; every vertical 0 and 792.
5. `test_05_order_is_top_down_then_left_right`: horizontals' positions strictly decrease, verticals' strictly increase; all horizontal numbers are below all vertical numbers.
6. `test_06_a4_landscape_poker`: A4 landscape (841.88976378, 595.275590551) with border off: totals equal `2*rows + 2*columns` from `card_grid`.
7. `test_07_summary`: `cut_order_summary` of test 1 is `{"horizontal":4,"vertical":6,"total":10}`.
8. `test_08_pdf_is_one_page_at_paper_size`: PDF has one page, mediabox 612 x 792, return value 10.
9. `test_09_pdf_has_numbers_and_notice`: page content contains the text of every cut number (`(1)` ... `(10)` as drawn strings) and the words `Not verified on paper`.
10. `test_10_corner_guides_change_the_drawing`: with `corner_guide="rounded"` (and `cut_marks=True`) the content stream contains Bezier operators (` c\n`) and with `"none"` it contains none.
11. `test_11_no_partial_file_on_error`: a card too big for the sheet raises `ValueError` and leaves no file at `path`.
12. `test_12_does_not_overwrite_silently_is_callers_job`: calling twice to the same path succeeds and the second call replaces the file (the CLI spec decides refusal).

## Acceptance

Twelve tests pass; the module imports no Qt (`tests/test_core_purity.py` still passes); the
PDF carries the notice on its page.
