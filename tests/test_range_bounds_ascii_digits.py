"""Bounds and ASCII digit handling for index selections."""

import argparse

import pytest

from deckle.core.printing import parse_index_selection


def test_01_huge_sheet_range_is_value_error():
    with pytest.raises(ValueError, match="range.*too large"):
        parse_index_selection("0-99999999999", noun="sheets", example="0-2")


def test_02_huge_page_range_is_value_error():
    with pytest.raises(ValueError, match="range.*too large"):
        parse_index_selection("1-99999999999", noun="pages", example="1-3", offset=1)


def test_03_superscript_digit_sheets_is_value_error():
    with pytest.raises(ValueError) as exc:
        parse_index_selection("²", noun="sheets", example="0-2")
    assert "invalid literal" not in str(exc.value)


def test_04_superscript_dpi():
    from deckle.cli.values import _parse_dpi

    with pytest.raises(argparse.ArgumentTypeError, match="invalid dpi"):
        _parse_dpi("²")


def test_05_superscript_sewing_stations():
    from deckle.cli.values import _parse_station_count

    with pytest.raises(argparse.ArgumentTypeError, match="invalid sewing stations"):
        _parse_station_count("²")


def test_06_normal_ranges_unchanged():
    assert parse_index_selection("1-3,5", noun="sheets", example="1-3") == [1, 2, 3, 5]


def test_07_huge_sewing_station_count_is_refused_not_hung():
    import argparse

    from deckle.cli import values
    from deckle.core.marks import sewing_stations

    with pytest.raises(argparse.ArgumentTypeError):
        values._parse_station_count("100000000")
    with pytest.raises(ValueError):  # a stored project value bypasses the CLI parser
        sewing_stations(612.0, 306.0, 100_000_000)
    assert len(sewing_stations(612.0, 306.0, 20)) == 20
