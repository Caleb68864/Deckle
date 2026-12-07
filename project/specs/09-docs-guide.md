Depends: 07, 08
Verify: tests/test_card_aids_docs.py tests/test_docs_build.py
Requires: tests/test_card_aids_docs.py

# 09 - Docs: the GUIDE section and the size sources

## Goal

`docs/GUIDE.md` explains the presets, the guides, the cut-order sheet and the readout, cites where the
sizes come from, and says plainly what is unverified.

## Allowed files

Edit `docs/GUIDE.md` only (add a subsection "Card sizes and cut aids" right after the "Trading card sheets"
subsection's last paragraph, before the next heading or code fence that follows it; read the file to find the
exact place; do not rewrite existing text except the one sentence "Physical duplex alignment has not been tested
for this feature yet", which stays). Create `tests/test_card_aids_docs.py`; report `reports/09.md`.

## Read

`docs/GUIDE.md` lines around "Trading card sheets"; the README of this queue (sizes, sources, unverified
wording); the actual CLI help of `card-presets`, `card-apply`, `card-cuts` (run
`PYTHONPATH=... python -m deckle.cli card-apply --help`); the panel labels in
`card_layout_panel.py`; `tests/test_docs_build.py` (the docs build must still pass if Sphinx is installed; if it
is not, that test skips: record which).

## Build

The subsection contains, in this order:
1. A table of the five presets: key, name, inches, millimetres, points. Values from README (mini Euro 44 x 68 mm = 124.7 x 192.8 pt).
2. **Where the sizes come from.** Poker (2.5 x 3.5 in) and bridge (2.25 x 3.5 in) follow the usual trade sizes
   (Wikipedia, "Standard 52-card deck", https://en.wikipedia.org/wiki/Standard_52-card_deck, which notes sizes
   became standardised at 3.5 x 2.5 in and that there is "no formal requirement for precise adherence";
   bridge appears there as 3.5 x 2.25 in for one maker and 3.4-3.5 x 2.2-2.3 in for others). Tarot (2.75 x 4.75 in),
   mini (US) (1.75 x 2.5 in) and mini Euro (44 x 68 mm) were supplied by the project owner; **their published source has
   not been confirmed**. Real decks vary by maker; measure yours and use Custom.
3. How to use presets in the app (Card size box) and in the CLI (`card-presets`, `card-apply --preset`).
4. Corner guides: what the ticks are, that they need cut marks, that the radius (default 9 pt, one eighth inch, a
   convention) is drawn on the cut-order sheet, and the CLI flags.
5. The cut-order sheet: how cuts are numbered (all horizontal, top to bottom, then vertical, left to right), the worked
   example (10 cuts, 4 horizontal and 6 vertical for the default Letter deck), the partial-last-sheet note, the CLI command and the
   app button.
6. The utilisation readout with the worked example (6 per sheet upright, 8 rotated, 56.2% vs 74.9%, 17 vs 13 sheets for 100 cards), and
   what Rotate does.
7. A boxed paragraph headed **What has not been verified**: the exact sentence `UNVERIFIED_NOTICE`; that card sizes,
   guides, cut order and the rotated back orientation have not been checked on paper, with a guillotine or punch, or on a real
   printer; proof one sheet.
No marketing words, no claim of accuracy.

## Tests (`tests/test_card_aids_docs.py`)

Read `docs/GUIDE.md` as text.
1. `test_01_section_exists`: contains the heading "Card sizes and cut aids".
2. `test_02_every_preset_listed`: every preset's label and its inch or mm size string appears.
3. `test_03_sources_cited`: the Wikipedia URL appears, and the text "not been confirmed" (or "unconfirmed") appears in the same section.
4. `test_04_unverified_sentence`: `UNVERIFIED_NOTICE` appears verbatim (import it from `deckle.core.card_presets`).
5. `test_05_worked_example_numbers`: "10 cuts" (or "ten cuts"), "56.2", "74.9", "17" and "13" appear within the section.
6. `test_06_cli_commands_documented_and_real`: `card-presets`, `card-apply`, `card-cuts` appear in the section AND `build_parser().parse_args([...])` accepts `["card-presets"]`, `["card-cuts","x.deckle","-o","x.pdf"]`, `["card-apply","x.deckle","-o","y.deckle","--preset","poker"]`.
7. `test_07_flags_documented`: `--corner-guide`, `--corner-radius-mm`, `--rotate-cards`, `--cut-marks` appear in the section.
8. `test_08_no_overclaim_words`: within the section none of "guaranteed", "exact fit", "perfectly", "calibrated" appears, and the word "verified" is never preceded by "is " or "was " (a crude check against "is verified"); "not verified" is fine.
9. `test_09_old_caveat_kept`: the sentence "Physical duplex alignment has not been tested for this feature yet" still appears.
10. `test_10_panel_names_match`: the section mentions the app labels "Card size", "Save cut-order sheet" and "Rotate cards 90 degrees".

## Acceptance

Ten tests pass; `tests/test_docs_build.py` result recorded; no other doc edited.
