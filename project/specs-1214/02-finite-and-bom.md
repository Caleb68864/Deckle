Depends: none
Locks: storage
Verify: tests/test_nonfinite_and_bom.py
Requires: tests/test_nonfinite_and_bom.py

# 02 - Stored files: reject NaN/inf, accept a UTF-8 BOM

## Allowed files
Edit `deckle/core/schema.py`, `deckle/core/project_io.py`, `deckle/core/profiles.py` only. Create
`tests/test_nonfinite_and_bom.py`; report `reports/02.md`.

## Problems (reproduced)
A. NaN and infinity load from a `.deckle` and from a printer profile; `nan` is then written into the PDF content
stream (`nan nan nan nan nan nan cm`), exit 0. Sites: the `float` branch of `describes()` in `core/schema.py`
(accepts nan/inf), `project_io._check_page_entry` (`nan <= 0` is False so page width/height pass),
`project_io._check_layout_values` (only checks `paper`), and `PrinterProfile.load` in `core/profiles.py`
(back offsets). Python's `json` accepts the literals `NaN`, `Infinity`, `-Infinity`.
Fix: floats must be `math.isfinite` everywhere a stored file is validated (`describes` float arm is the main
place; also page width/height and the profile floats). Refusal uses each loader's existing error type
(`ValueError`, or `StoredValueError` for profiles), naming the field and file.
B. A `.deckle` or profile starting with a UTF-8 BOM (Windows Notepad) is refused as "not valid JSON". Read both
with `encoding="utf-8-sig"`. Writing stays plain UTF-8.

## Tests (`tests/test_nonfinite_and_bom.py`)
1. `test_01_nan_layout_float_refused`: parametrize NaN/Infinity/-Infinity on `layout.gutter_pt`, `layout.trim_pt`,
`layout.crop_odd_pt[0]`, `layout.paper_thickness_pt`; edit the saved JSON text (a saved project from
`save_project`; see how tests/test_project_io*.py build one) and assert `load_project` raises `ValueError`.
2. `test_02_nan_page_size_refused`: `pages[0].width_pt` NaN and inf.
3. `test_03_nan_profile_refused`: a saved printer profile with `back_offset_x_pt` NaN loads as a refusal.
4. `test_04_bom_project_loads`: BOM-prefixed saved project loads equal to the original.
5. `test_05_bom_profile_loads`.
6. `test_06_finite_values_still_load`: ordinary project and profile round-trip.

## Acceptance
All pass; 01-05 fail on old code; full suite no new failures. If an existing test expected NaN to load, report it
under Needs from others rather than editing it.
