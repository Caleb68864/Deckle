Depends: none
Locks: loader
Verify: tests/test_tiff_no_dpi.py
Requires: tests/test_tiff_no_dpi.py

# 04 - A TIFF with no resolution unit is not placed at an invented 96 dpi

## Allowed files
Edit `deckle/core/loader.py` (only `_image_dpi` and its direct helper) only. Create `tests/test_tiff_no_dpi.py`;
report `reports/04.md`.

## Problem (reproduced)
`_image_dpi` (~line 640) trusts Pillow's `info["dpi"]`. For a TIFF whose ResolutionUnit is "none" (`info["resolution_unit"] == 1`)
Pillow reports `(1.0, 1.0)`; img2pdf then falls back to 96 dpi. A 300x400 RGB TIFF without dpi loads as 225x300pt,
while the same PNG without dpi is fitted to 612x792pt (the intent of `_FALLBACK_PAGE_PT`; read that comment).
Fix: return the "no dpi" result when `img.info.get("resolution_unit") == 1` or either dpi value is <= 1.
NOTE: the main checkout has uncommitted owner edits to `loader.py`; edit only this worktree's copy, minimally.

## Tests
1. `test_01_tiff_without_dpi_fits_fallback_page`: single-frame 300x400 RGB TIFF saved with no dpi -> same page size as the
same-size PNG without dpi.
2. `test_02_multiframe_tiff_without_dpi`.
3. `test_03_tiff_with_real_dpi_unchanged`: 300 dpi TIFF still gives its real size (300x400 px at 300 dpi = 72x96pt).
4. `test_04_png_with_dpi_unchanged`.

## Acceptance
All pass; 01,02 fail on old code; full suite no new failures.
