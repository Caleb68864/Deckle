Depends: none
Verify: tests/test_card_presets.py
Requires: deckle/core/card_presets.py, tests/test_card_presets.py

# 01 - Card size presets (pure core)

## Goal

One module with the five presets, lookup, apply, and reverse-match, plus the shared
`UNVERIFIED_NOTICE`. No CLI, no UI, no model change.

## Allowed files

`deckle/core/card_presets.py` (new), `tests/test_card_presets.py` (new), `project/specs/reports/01.md`.
Do not edit `deckle/core/models.py` or any existing file.

## Read

README.md "Binding names" and "Unverified wording"; `CardSettings` in `deckle/core/models.py`.

## Build

Implement exactly the names in README.md for `card_presets.py`, with the table values.
Mini Euro is computed as `44 * 72 / 25.4` and `68 * 72 / 25.4`; the others are inches x 72.
Each preset's `source` is one short string: poker and bridge `"Wikipedia, Standard 52-card
deck (trade convention, no formal standard)"`; tarot, mini_us, mini_euro `"owner-supplied;
source unconfirmed"`. Module docstring states the "trade conventions, not a standard"
caveat and the unverified rule. `UNVERIFIED_NOTICE` is the exact sentence from the README.
`apply_preset` uses `dataclasses.replace` and leaves every other field untouched
(including fields added later by spec 02: do not name any field except width/height).

Example: `apply_preset(CardSettings(), "bridge")` has width 162.0, height 252.0, margin_x 18.0.

## Tests (`tests/test_card_presets.py`)

1. `test_01_keys_and_order`: keys are `["poker","bridge","tarot","mini_us","mini_euro"]`.
2. `test_02_point_values`: poker (180, 252), bridge (162, 252), tarot (198, 342), mini_us (126, 180), exact.
3. `test_03_mini_euro_from_millimetres`: width 124.7244 and height 192.7559 within 1e-3.
4. `test_04_get_preset_unknown_lists_keys`: `get_preset("jumbo")` raises `ValueError`; the message contains `jumbo` and `poker`.
5. `test_05_apply_changes_only_size`: result equals `dataclasses.replace(base, width_pt=162.0, height_pt=252.0)` for a base with non-default margins and `cut_marks=True`.
6. `test_06_apply_unknown_raises`: `ValueError`, base unchanged.
7. `test_07_matching_preset`: `matching_preset(CardSettings())` is `"poker"`; after applying `mini_euro` it is `"mini_euro"`; a width of 181 gives `None`.
8. `test_08_matching_is_orientation_specific`: width 252 / height 180 gives `None`.
9. `test_09_every_preset_is_a_valid_deck_setting`: `validate_card_deck(CardDeck((), (), apply_preset(CardSettings(), key)))` does not raise for each key.
10. `test_10_every_preset_fits_letter_and_a4`: `card_grid(apply_preset(...), paper)` returns capacity >= 1 for each key on (612, 792) and (595.275590551, 841.88976378).
11. `test_11_notice_wording`: `UNVERIFIED_NOTICE` starts with `"Not verified on paper"`, and no preset `source` contains the word "verified" without "unconfirmed" or "no formal standard" beside it (simple check: no source starts with "verified").
12. `test_12_source_is_recorded`: poker and bridge sources contain "Wikipedia"; the other three contain "unconfirmed".

## Acceptance

All twelve tests pass; full suite has no new failures; report records the baseline.
