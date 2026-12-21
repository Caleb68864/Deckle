Depends: none
Locks: values
Verify: tests/test_range_bounds_ascii_digits.py
Requires: tests/test_range_bounds_ascii_digits.py

# 03 - Index ranges are bounded; only ASCII digits count as digits

## Allowed files
Edit `deckle/core/printing.py`, `deckle/cli/values.py`, `deckle/app/views/arrange_view.py` (only line ~276, the digit
check) only. Create `tests/test_range_bounds_ascii_digits.py`; report `reports/03.md`.

## Problems (reproduced)
A. `core/printing.py` (~line 244-262, the sheet/page selection parser): `0-99999999999` is expanded with
`selection.extend(range(...))` before any bound check and dies with MemoryError. Fix: compare the range against the
known upper limit (the parser is given the count, or add a cap of 1,000,000 entries) and raise the normal
`ValueError` ("range ... is too large" or the existing out-of-range wording) before expanding.
B. `str.isdigit()` accepts `²` and similar, so `--sheets ²` reaches `int()` and prints "invalid literal for int()".
Sites: `core/printing.py:244`, `cli/values.py:196, 216, 239` (`_parse_dpi`, `_parse_station_count`, a list parser)
and `app/views/arrange_view.py:276`. Fix: `part.isascii() and part.isdigit()` at each.

## Tests (`tests/test_range_bounds_ascii_digits.py`)
1. `test_01_huge_sheet_range_is_value_error` (call the printing selection parser directly; find its name with grep).
2. `test_02_huge_page_range_is_value_error` if pages use the same parser, else skip with note.
3. `test_03_superscript_digit_sheets_is_value_error` with message not containing "invalid literal".
4. `test_04_superscript_dpi`, `test_05_superscript_sewing_stations` via the `values.py` parsers.
5. `test_06_normal_ranges_unchanged`: `1-3,5` style still works.

## Acceptance
All pass; 01,03,04,05 fail on old code; full suite no new failures.
