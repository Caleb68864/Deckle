Depends: none
Verify: tests/test_card_aids_settings.py tests/test_card_models.py tests/test_card_project_io.py
Requires: tests/test_card_aids_settings.py

# 02 - Settings fields for corner guides (model, validation, save format)

## Goal

`CardSettings` learns `corner_guide` and `corner_radius_pt`; `Mark` learns two kinds;
validation and the `.deckle` format handle them; **a project that never touches them saves
byte-identical to today**.

## Allowed files

Edit `deckle/core/models.py` (only `CardSettings` and the `Mark.kind` Literal and docstring),
`deckle/core/cards.py` (only `validate_card_deck`), `deckle/core/project_io.py` (only the
card-settings save line, near `asdict(deck.settings)`); create `tests/test_card_aids_settings.py`;
`project/specs/reports/02.md`. Another spec edits `card_layout.py`: do not.

## Read

README.md "Binding names"; `validate_card_deck`; `project_io.py` lines about `settings_names`
and `"settings": asdict(deck.settings)`; `tests/test_card_project_io.py`.

## Build

1. `CardSettings` gets, at the end, `corner_guide: Literal["none","rounded","punch"] = "none"`
   and `corner_radius_pt: float = 9.0` (one eighth of an inch; a convention, unverified).
2. `Mark.kind` Literal gains `"corner_round"` and `"corner_punch"`; document them in the
   docstring (short tick that points at a card corner; for the corner template, see spec 04).
3. `validate_card_deck`, after the existing settings checks:
   - `corner_guide` must be one of the three strings, else `ValueError("corner guide must be none, rounded or punch")`.
   - `corner_radius_pt` must be a finite number > 0 (not bool) always.
   - When `corner_guide != "none"`: `corner_radius_pt` must be less than half the smaller card
     dimension, else `ValueError("corner radius must be less than half the smaller card dimension")`;
     and `cut_marks` must be true, else `ValueError("corner guides need cut marks turned on")`.
   (Range checks apply only when guides are on, so a tiny test card with the default radius stays valid.)
4. Save: build the settings dict with `asdict`, then drop `corner_guide` and `corner_radius_pt`
   when both equal their defaults. Load already tolerates absent fields (it passes only the
   names present); do not change load. Do not bump the schema version.

Example: `save_project` of a default deck writes a settings object with no `corner_guide` key
(identical bytes to before); with `corner_guide="punch"` and `cut_marks=True` it writes both
new keys and `load_project` returns equal settings.

## Tests (`tests/test_card_aids_settings.py`)

1. `test_01_defaults`: `CardSettings()` has guide `"none"` and radius 9.0.
2. `test_02_default_deck_validates`: unchanged default deck passes `validate_card_deck`.
3. `test_03_guide_needs_cut_marks`: guide `"rounded"`, `cut_marks=False` raises `ValueError` containing "cut marks".
4. `test_04_valid_guides_pass`: `"rounded"` and `"punch"` with `cut_marks=True` pass.
5. `test_05_bad_guide_name`: guide `"square"` raises, message contains "none, rounded or punch".
6. `test_06_bad_radius_values`: radius 0, -1, NaN, inf, `True` each raise.
7. `test_07_radius_too_big_only_when_guides_on`: width 100, height 40, radius 25 with guides on raises; the same with guide `"none"` passes.
8. `test_08_default_file_is_unchanged`: save a default deck, read the JSON text, assert neither new key appears. Also assert the settings object's keys equal exactly the 11 original field names.
9. `test_09_round_trip_with_guides`: save/load a deck with `"punch"`, radius 6.0, `cut_marks=True`; settings equal.
10. `test_10_old_file_loads`: a file written by test 8 loads with guide `"none"` and radius 9.0.
11. `test_11_radius_alone_is_saved`: guide `"none"`, radius 5.0 saves both keys and round-trips.
12. `test_12_mark_accepts_new_kinds`: `Mark("corner_round", 0, 0, 1, 1)` and `Mark("corner_punch", 0, 0, 1, 1)` construct.

## Acceptance

Twelve tests pass; `tests/test_card_models.py` and `tests/test_card_project_io.py` still pass
unedited; full suite no new failures.
