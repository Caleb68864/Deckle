# Deckle spec queue: card presets and cut aids (2026-12-07)

Owner-approved feature. CLI first, then the app. Run with
`python3 /home/caleb/Projects/codex-luna/run_specs.py --repo /home/caleb/Projects/Deckle-luna`.
Standing rules are in `_PREAMBLE.md`. Each spec is at most 12 numbered tests.

## Order

| Spec | What | Depends | Locks |
|---|---|---|---|
| 01 | Card size presets (pure core) | none | |
| 02 | Settings fields for corner guides: model, validation, save format | none | |
| 03 | Corner-guide marks in the card sheet planner | 02 | |
| 04 | Cut order: numbered guillotine cuts, cut-order PDF | 01, 03 | |
| 05 | Sheet utilisation readout and rotation helper | 03 | |
| 06 | CLI: `card-presets`, `card-apply` | 01, 02, 05 | cli |
| 07 | CLI: `card-cuts`, utilisation and guides in card `info` | 04, 05, 06 | cli |
| 08 | App: card layout panel (preset, guides, readout, cut-order save) | 01, 02, 04, 05 | |
| 09 | Docs: GUIDE section, size sources | 07, 08 | |
| 10 | Fold reports into ROADMAP, decisions, CHANGELOG (`After: all`) | | |

## File ownership (disjoint; "edit" = existing file, only your additions)

| Spec | Creates or edits |
|---|---|
| 01 | `deckle/core/card_presets.py`, `tests/test_card_presets.py` |
| 02 | edit `deckle/core/models.py`, `deckle/core/cards.py`, `deckle/core/project_io.py`; `tests/test_card_aids_settings.py` |
| 03 | edit `deckle/core/card_layout.py`; `tests/test_card_corner_guides.py` |
| 04 | `deckle/core/card_cuts.py`, `tests/test_card_cuts.py` |
| 05 | `deckle/core/card_utilisation.py`, `tests/test_card_utilisation.py` |
| 06 | edit `deckle/cli/options.py`, `deckle/cli/commands.py`, `deckle/cli/__init__.py` (re-export only); `tests/test_card_aids_cli.py` |
| 07 | the same three CLI files (after 06, via the lock); `tests/test_card_cuts_cli.py` |
| 08 | edit `deckle/app/views/card_layout_panel.py`; `tests/test_card_aids_panel.py` |
| 09 | edit `docs/GUIDE.md`; `tests/test_card_aids_docs.py` |
| 10 | edit `docs/ROADMAP.md`, `docs/decisions.md`, `CHANGELOG.md` |

Nobody else edits an existing test. If an existing test breaks because of your change, fix
your change (for example 02 extending the `Mark` kinds must not break a test that
enumerates them: add to the list in your code, not by editing the test; if the test itself
must change, report it under "Needs from others").

## Binding names (the one place they are defined)

**`deckle/core/card_presets.py` (01)**

- `UNVERIFIED_NOTICE: str`, the one sentence used everywhere (see "Unverified wording").
- `@dataclass(frozen=True) CardPreset(key: str, label: str, width_pt: float, height_pt: float, source: str)`.
- `CARD_PRESETS: tuple[CardPreset, ...]` in this order and with these values:

  | key | label | inches | points (width x height) |
  |---|---|---|---|
  | `poker` | Poker | 2.5 x 3.5 | 180 x 252 |
  | `bridge` | Bridge | 2.25 x 3.5 | 162 x 252 |
  | `tarot` | Tarot | 2.75 x 4.75 | 198 x 342 |
  | `mini_us` | Mini (US) | 1.75 x 2.5 | 126 x 180 |
  | `mini_euro` | Mini Euro | 44 x 68 mm | 44 x 72/25.4 = 124.724409..., 68 x 72/25.4 = 192.755905... |

- `get_preset(key) -> CardPreset` (`ValueError` naming the key and listing valid keys).
- `apply_preset(settings: CardSettings, key: str) -> CardSettings` (replaces width and height only).
- `matching_preset(settings: CardSettings) -> str | None` (key whose width and height both match within 0.01 pt, same orientation; else `None`).

**`CardSettings` (02)**, new fields at the end: `corner_guide: Literal["none","rounded","punch"] = "none"`, `corner_radius_pt: float = 9.0`.
New `Mark.kind` values: `"corner_round"`, `"corner_punch"`.

**`deckle/core/card_layout.py` (03):** `corner_guide_marks(bleed_rect, kind) -> tuple[Mark, ...]` (geometry in spec 03). `impose_cards` appends them to the front side's marks.

**`deckle/core/card_cuts.py` (04):**
`@dataclass(frozen=True) Cut(number: int, orientation: Literal["horizontal","vertical"], position_pt: float, start_pt: float, end_pt: float)`;
`cut_plan(settings: CardSettings, paper_pt) -> tuple[Cut, ...]`;
`write_cut_order_pdf(settings, paper_pt, path) -> int` (returns the cut count; writes one page);
`cut_order_summary(cuts) -> dict` with keys `horizontal`, `vertical`, `total`.

**`deckle/core/card_utilisation.py` (05):**
`@dataclass(frozen=True) CardUtilisation(current_columns, current_rows, current_capacity, rotated_columns, rotated_rows, rotated_capacity, copies, current_sheets, rotated_sheets, current_used_percent, rotated_used_percent, suggest_rotate)`;
`card_utilisation(settings, paper_pt, copies=0) -> CardUtilisation`;
`utilisation_text(u: CardUtilisation) -> str`;
`rotated_deck(deck: CardDeck) -> CardDeck`.

**CLI (06, 07):** commands `card-presets [--json]`, `card-apply SOURCE -o OUT [--preset KEY] [--cut-marks] [--corner-guide none|rounded|punch] [--corner-radius-mm MM] [--rotate-cards]`, `card-cuts SOURCE -o OUT.pdf [--json]`. Card `info` gains JSON keys `utilisation` (the `CardUtilisation` fields as a dict), `corner_guide`, `corner_radius_pt`, `cut_count`, `verified_on_paper` (always `false`).

## Worked example (shared by 01, 03-09; numbers were run on this machine)

Letter sheet (612 x 792 pt), `CardSettings()` defaults (poker 180 x 252, margins 18, gap 0,
border on, bleed 3, no cut marks), so each cell is 186 x 258 pt:

- Upright: `card_grid` gives 3 columns x 2 rows = **6 per sheet**.
- Rotated 90 degrees (card 252 x 180, cell 258 x 186): 2 columns x 4 rows = **8 per sheet**.
  `suggest_rotate` is true; 100 cards need 17 sheets upright and 13 rotated.
- Used-area readout: 6 x 180 x 252 / (612 x 792) = 56.2 %; rotated 8 x 180 x 252 / (612 x 792) = 74.9 %.
- Same settings with the border off (cell 180 x 252): 3 x 3 = 9 upright, 2 x 4 = 8 rotated.
  No suggestion (rotated is not larger).
- Border on and cut marks on (pad 6 pt, cell 192 x 264): upright 3 x 2 = 6, rotated 2 x 3 = 6. No suggestion.
- Cut order, border on, no marks, full sheet: trim edges are x = 30, 210, 216, 396, 402, 582 and
  y = 651, 399, 393, 141. Horizontal cuts are numbered first, top to bottom: 1 (y 651), 2 (399),
  3 (393), 4 (141); then vertical, left to right: 5 (x 30), 6 (210), 7 (216), 8 (396), 9 (402),
  10 (582). Total 10. With the border off the edges are shared, so 4 horizontal + 4 vertical = 8.

## Unverified wording

Nothing printed or cut by this feature has been checked on paper. Binding sentence
(`UNVERIFIED_NOTICE`): **"Not verified on paper: card sizes, corner guides and cut order have not been checked against a real printer, guillotine or corner punch. Print one sheet and test-cut before a full run."**
It appears on: every cut-order PDF page, the CLI output of `card-presets`, `card-apply`,
`card-cuts` and card `info` (and `verified_on_paper: false` in JSON), the app panel, and the GUIDE.
The sizes are trade conventions, not a formal standard (Wikipedia, "Standard 52-card deck":
"there is no formal requirement for precise adherence"). Only poker and bridge appear there;
tarot, mini (US) and mini Euro were owner-supplied and their source is **unconfirmed**; say so.
The rotated layout's back-side orientation is also unverified (the back is mirrored by the
existing planner; whether it lands upright after flipping depends on the printer and how
the sheet is turned).

## As built

Spec 01 adds the five trading-card size presets, key lookup, application and reverse matching in `deckle/core/card_presets.py`; the implementation and twelve tests pass, while its report records that the full suite found missing API documentation during that run.

Spec 02 adds optional corner-guide and radius settings, validation, and backward-compatible save/load behavior; default-valued fields remain omitted from saved projects. Its focused settings tests pass; the recorded full-suite docs failures concerned `card_presets` documentation.

Spec 03 adds rounded and punch corner-guide marks to the front-side card planner. Its focused geometry and layout tests pass; the report records unrelated missing `card_presets` documentation failures.

Spec 04 adds distinct trim-edge cut planning, summaries, and a one-page cut-order PDF with numbered cuts, optional rounded outlines, and the shared notice. Its twelve focused tests pass; the recorded suite had documentation coverage failures for the new core modules.

Spec 05 adds upright/rotated sheet utilisation reporting and a deck-rotation helper. Its twelve focused tests pass; the full-suite documentation checks reported missing module documentation at that run.

Spec 06 adds `card-presets` and `card-apply`, including JSON output and options for presets, cut marks, guides, radius, and rotation. The focused CLI tests pass; its report records concurrent docs and app-exposure failures.

Spec 07 adds `card-cuts` and extends card `info` with utilisation, guide settings, cut count, notice, and `verified_on_paper: false`. Its focused CLI tests pass; the report records concurrent docs and app-exposure failures.

Spec 08 adds the card layout panel controls for presets, guides, utilisation, and cut-order saving. Its twelve new panel tests and existing workspace/output tests pass; the report records full-suite failures during concurrent CLI, docs, and exposure edits.

Spec 09 documents card presets and cut aids, including their unconfirmed size sources and paper-verification status, in the GUIDE. Its docs tests and docs build pass; its recorded full-suite run still found Changelog command coverage and settings-exposure gaps.
