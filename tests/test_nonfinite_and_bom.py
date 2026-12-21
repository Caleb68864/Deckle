"""Stored project and printer profile numeric and encoding regressions."""

import json

import pytest

from deckle.core.models import LayoutSettings, Project
from deckle.core.profiles import PrinterProfile
from deckle.core.project_io import load_project, save_project


def _project():
    return Project(pages=[], layout=LayoutSettings(
        paper=(612.0, 792.0), gutter_pt=36.0, binding_edge="left"), printer="printer")


def _profile():
    return PrinterProfile(
        version=1, flip_axis="long", output_face="down", feed_edge="top",
        reverse_stack=True, imageable_area_pt=(18.0, 18.0, 18.0, 18.0),
        calibrated_at="2026-12-14T00:00:00", calibration_version=1,
    )


def _saved_project(tmp_path):
    path = tmp_path / "project.deckle"
    save_project(_project(), str(path))
    return path


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-Infinity"])
@pytest.mark.parametrize("field", ["gutter_pt", "trim_pt", "crop_odd_pt[0]", "paper_thickness_pt"])
def test_01_nan_layout_float_refused(tmp_path, field, value):
    path = _saved_project(tmp_path)
    payload = json.loads(path.read_text())
    if field == "crop_odd_pt[0]":
        payload["layout"]["crop_odd_pt"] = [0.0, 0.0, 0.0, 0.0]
        payload["layout"]["crop_odd_pt"][0] = json.loads(value)
    else:
        payload["layout"][field] = json.loads(value)
    path.write_text(json.dumps(payload))
    with pytest.raises(ValueError):
        load_project(str(path), check_sources=False)


@pytest.mark.parametrize("value", ["NaN", "Infinity"])
def test_02_nan_page_size_refused(tmp_path, value):
    path = _saved_project(tmp_path)
    payload = json.loads(path.read_text())
    payload["pages"] = [{"path": "", "page_index": 0, "sha256": "", "width_pt": 612.0,
                        "height_pt": 792.0, "rotate_deg": 0, "skipped": False}]
    payload["pages"][0]["width_pt"] = json.loads(value)
    path.write_text(json.dumps(payload))
    with pytest.raises(ValueError, match="width_pt"):
        load_project(str(path), check_sources=False)


def test_03_nan_profile_refused(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    profile = _profile()
    profile.save("Printer")
    from deckle.core.profiles import _profile_path
    path = _profile_path("Printer")
    payload = json.loads(path.read_text())
    payload["back_offset_x_pt"] = float("nan")
    path.write_text(json.dumps(payload))
    with pytest.raises(ValueError, match="back_offset_x_pt"):
        PrinterProfile.load("Printer")


def test_04_bom_project_loads(tmp_path):
    path = _saved_project(tmp_path)
    expected = load_project(str(path), check_sources=False)
    path.write_text("\ufeff" + path.read_text())
    assert load_project(str(path), check_sources=False) == expected


def test_05_bom_profile_loads(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    _profile().save("Printer")
    from deckle.core.profiles import _profile_path
    path = _profile_path("Printer")
    expected = PrinterProfile.load("Printer")
    path.write_text("\ufeff" + path.read_text())
    assert PrinterProfile.load("Printer") == expected


def test_06_finite_values_still_load(tmp_path, monkeypatch):
    path = _saved_project(tmp_path)
    assert load_project(str(path), check_sources=False) == _project()
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    _profile().save("Printer")
    assert PrinterProfile.load("Printer") == _profile()
