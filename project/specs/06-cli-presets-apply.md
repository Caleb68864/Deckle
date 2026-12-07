Depends: 01, 02, 05
Locks: cli
Verify: tests/test_card_aids_cli.py tests/test_card_cli.py tests/test_cli.py tests/test_cli_print.py
Requires: tests/test_card_aids_cli.py

# 06 - CLI: `card-presets` and `card-apply`

## Goal

Two new subcommands. `card-presets` lists the five sizes. `card-apply` takes a card project and writes a new one
with a preset size, cut marks, corner guides and/or the rotated layout applied.

## Allowed files

Edit `deckle/cli/options.py` (new subparsers), `deckle/cli/commands.py` (new `_cmd_card_presets`,
`_cmd_card_apply`, and the dispatch hook), `deckle/cli/__init__.py` (re-export the two functions
and mention the commands in the docstring list). Create `tests/test_card_aids_cli.py`; report `reports/06.md`.
Spec 07 edits the same three files after you (lock `cli`): add your code as separate
functions and separate parser blocks so its changes do not collide. Do not touch `_cmd_info`.

## Read

`options.py` (`info_parser`, `impose_parser`, the `--json` option), `commands.py`
(`_cmd_impose`'s card branch for output checks: `report._report_output_problem`,
`output_path_problem`, `project_source_pages`, `_report_write_failure`; `_load_project_or_report`;
`main` dispatch in `__init__.py`), `tests/test_card_cli.py` (`saved_deck`).

## Build

`deckle card-presets [--json]`
- text: one line per preset: `poker      2.5 x 3.5 in   180 x 252 pt   (63.5 x 88.9 mm)` (key padded to 10, inches
  from points/72 with `:g`, mm from points*25.4/72 with one decimal), then a blank line, then
  `Sizes are trade conventions, not a formal standard. Sources: see docs/GUIDE.md.`, then `UNVERIFIED_NOTICE`.
- `--json`: `{"presets":[{"key","label","width_pt","height_pt","width_in","height_in","width_mm","height_mm","source"}...],"verified_on_paper":false,"notice":UNVERIFIED_NOTICE}` via `report._emit_json`.
- exit 0.

`deckle card-apply SOURCE -o OUT [--preset KEY] [--cut-marks] [--corner-guide none|rounded|punch] [--corner-radius-mm MM] [--rotate-cards]`
1. SOURCE must be a `.deckle` card project (`kind == "cards"`); a book project or a PDF gives
   `error: card-apply works on card projects` and exit 1.
2. Output safety: reuse the checks `_cmd_impose` uses (never overwrite SOURCE or any source image; refuse `-o`
   equal to SOURCE). Write with `save_project`.
3. Apply in this order: preset (`apply_preset`; unknown key is exit 1 with the `ValueError` text);
   `--cut-marks` sets `cut_marks=True`; `--corner-radius-mm` sets `corner_radius_pt = mm*72/25.4`;
   `--corner-guide` sets the guide; then `validate_card_deck` (a guide without cut marks is exit 1 with the validator's
   message, "corner guides need cut marks turned on"); last, `--rotate-cards` replaces the deck with
   `rotated_deck(deck)`. Nothing is written when anything fails.
4. Success prints `wrote OUT`, then `size: W x H pt` (`:g`), `corner guides: <name>`, then
   `rotated: yes|no`, then the `utilisation_text(card_utilisation(..., copies=active copies))` line for the project's
   paper, then `UNVERIFIED_NOTICE`. With none of the options it still writes a copy and says so.
5. Rotation prints one extra line: `note: the back side's orientation after rotating is not verified on paper.`

Example: `deckle card-apply deck.deckle -o small.deckle --preset mini_us` writes a deck whose size is
126 x 180 pt and prints `size: 126 x 180 pt`; the utilisation line is whatever `card_utilisation` returns for it
(tests compare against a direct call, not a typed number).

## Tests (`tests/test_card_aids_cli.py`)

1. `test_01_presets_text_lists_five`: exit 0; five lines start with the five keys in order; poker line contains `180 x 252 pt` and `63.5 x 88.9 mm`.
2. `test_02_presets_text_has_notice`: output contains "Not verified on paper" and "not a formal standard".
3. `test_03_presets_json`: parsed JSON has 5 presets, `verified_on_paper` false, mini_euro `width_mm` 44.0 within 1e-6.
4. `test_04_apply_preset_writes_new_project`: `--preset bridge` writes OUT; loading it gives 162 x 252; SOURCE bytes unchanged.
5. `test_05_apply_unknown_preset`: exit 1, stderr names the key, OUT not created.
6. `test_06_apply_guides_need_cut_marks`: `--corner-guide rounded` alone exits 1 with "cut marks" on stderr; with `--cut-marks` exits 0 and the loaded deck has guide `rounded`, `cut_marks` True.
7. `test_07_corner_radius_mm`: `--cut-marks --corner-guide punch --corner-radius-mm 3` stores `corner_radius_pt` 8.5039 within 1e-3.
8. `test_08_rotate_cards`: default deck rotated: 252 x 180, faces rotated 90; output text contains "not verified on paper" for the back note.
9. `test_09_refuses_to_overwrite_source_or_assets`: `-o` equal to SOURCE exits 1; `-o` equal to a source image path exits 1; both leave the files byte-identical.
10. `test_10_book_project_rejected`: a book `.deckle` (build one with `Project([...], ..., kind="book")` or reuse a helper from `tests/test_project_cli.py`, copied) exits 1 with the message.
11. `test_11_success_output_lines`: stdout has the `wrote`, `size:`, `corner guides:`, `rotated:` lines and the notice, in that order.
12. `test_12_no_option_copy`: no options writes an equal deck (settings equal) and exits 0.

## Acceptance

Twelve tests pass; existing CLI tests unedited and passing; `deckle.cli` still imports no Qt (`tests/test_cli.py`).
