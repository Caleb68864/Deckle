Depends: 04, 05, 06
Locks: cli
Verify: tests/test_card_cuts_cli.py tests/test_card_aids_cli.py tests/test_card_cli.py tests/test_cli_json.py
Requires: tests/test_card_cuts_cli.py

# 07 - CLI: `card-cuts`, and utilisation plus guides in card `info`

## Goal

`card-cuts` writes the numbered cut-order sheet. Card `info` reports utilisation, rotation
advice, guides and cut count, always labelled unverified.

## Allowed files

Edit `deckle/cli/options.py`, `deckle/cli/commands.py` (only: a new `_cmd_card_cuts`, and
`_card_info_data` / `_cmd_card_info`), `deckle/cli/__init__.py` (re-export `_cmd_card_cuts`, docstring).
Create `tests/test_card_cuts_cli.py`; report `reports/07.md`. Spec 06's code is already there: do not change it.

## Read

Spec 06's additions (how a card-only command loads and checks a project), `_card_info_data`,
`_cmd_card_info`, `deckle/core/card_cuts.py`, `deckle/core/card_utilisation.py`,
`report._report_output_problem` and `_report_write_failure`.

## Build

`deckle card-cuts SOURCE -o OUT.pdf [--json]`
- SOURCE must be a card project (same error text and exit 1 as `card-apply`).
- OUT: refuse SOURCE itself and any source image path (same checks as `card-apply`); an existing OUT is
  replaced only the way `export` replaces one (read what `_report_output_problem` does and follow it).
- Calls `write_cut_order_pdf(project.card_deck.settings, project.layout.paper, OUT)`. `ValueError` -> `error: ...`, exit 1, no file.
- Text: `wrote OUT`, `cuts: N (H horizontal, then V vertical)`, then `UNVERIFIED_NOTICE`.
- `--json`: `{"output": OUT, "cuts": [{"number","orientation","position_pt","start_pt","end_pt"}...], "summary": {...}, "verified_on_paper": false, "notice": ...}`.
  The file is still written.

Card `info`: `_card_info_data` adds keys (when a grid exists; otherwise `null`):
`utilisation` (dict of every `CardUtilisation` field, `copies` = active copies), `corner_guide`,
`corner_radius_pt`, `cut_count` (`cut_order_summary(...)["total"]`), `verified_on_paper: false`.
Existing keys are unchanged. Text `info` adds lines after `sheet count:`:
`utilisation: <utilisation_text>`, `rotation suggested: yes|no`, `corner guides: <name>`, `cut count: N`,
and `note: <UNVERIFIED_NOTICE>`. Existing lines keep their order and wording.

Example: `info deck.deckle --json` on the default Letter deck with 100 copies has
`utilisation.current_capacity` 6, `rotated_capacity` 8, `suggest_rotate` true, `cut_count` 10.

## Tests (`tests/test_card_cuts_cli.py`)

1. `test_01_cuts_writes_pdf`: exit 0; OUT has one page 612 x 792; stdout has `cuts: 10 (4 horizontal, then 6 vertical)`.
2. `test_02_cuts_prints_notice`: stdout contains "Not verified on paper".
3. `test_03_cuts_json`: parsed JSON: 10 cuts, first is number 1 horizontal at 651.0, `verified_on_paper` false, summary total 10.
4. `test_04_cuts_refuses_source_and_assets`: `-o` = SOURCE and `-o` = an asset PDF path both exit 1, files unchanged.
5. `test_05_cuts_book_project_rejected`: exit 1 with the card-project message.
6. `test_06_cuts_card_too_big`: a deck whose card is larger than the sheet exits 1 with the grid's message and writes no file.
7. `test_07_info_json_has_utilisation`: default deck with copies 100: capacity 6 / 8, `suggest_rotate` true, `current_sheets` 17, `rotated_sheets` 13, `cut_count` 10, `verified_on_paper` false.
8. `test_08_info_text_lines`: text output has `utilisation:`, `rotation suggested: yes`, `corner guides: none`, `cut count: 10` and "Not verified on paper"; the old lines (`kind: cards`, `sheet count:`) are still present in their old order.
9. `test_09_info_existing_keys_unchanged`: the old key set is a subset of the new one and their values equal the values computed by a direct call to the old logic (`entry_count`, `active_copy_count`, `sheets`, `columns`, `rows`).
10. `test_10_info_guides_reported`: after `card-apply --cut-marks --corner-guide punch` (call `main` twice), info JSON has `corner_guide` "punch".
11. `test_11_info_incomplete_deck_still_succeeds`: unpaired deck: exit 0, `status` "incomplete", utilisation still present when the grid exists.
12. `test_12_apply_then_info_rotation_flips`: after `card-apply --rotate-cards` on the default deck, info says `rotation suggested: no` (rotated 8 upright, 6 when rotated back).

## Acceptance

Twelve tests pass; `tests/test_card_cli.py`, `tests/test_cli_json.py` pass unedited; no Qt import in `deckle/cli`.
