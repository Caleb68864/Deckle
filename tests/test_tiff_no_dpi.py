import pikepdf
import shutil
from PIL import Image

from deckle.core.loader import load_image_dir


def _page_size(image_path, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    folder = tmp_path / f"input-{image_path.suffix[1:]}"
    folder.mkdir(exist_ok=True)
    shutil.copy2(image_path, folder / image_path.name)
    pages = load_image_dir(str(folder))
    with pikepdf.open(pages[0].ref.path) as pdf:
        box = pdf.pages[0].MediaBox
        return (float(box[2]) - float(box[0]), float(box[3]) - float(box[1]))


def test_01_tiff_without_dpi_fits_fallback_page(tmp_path, monkeypatch):
    tiff = tmp_path / "scan.tiff"
    png = tmp_path / "scan.png"
    Image.new("RGB", (300, 400), "white").save(tiff)
    Image.new("RGB", (300, 400), "white").save(png)

    assert _page_size(tiff, tmp_path, monkeypatch) == _page_size(png, tmp_path, monkeypatch)


def test_02_multiframe_tiff_without_dpi(tmp_path, monkeypatch):
    tiff = tmp_path / "scan.tiff"
    first = Image.new("RGB", (300, 400), "white")
    second = Image.new("RGB", (300, 400), "black")
    first.save(tiff, save_all=True, append_images=[second])
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))

    pages = load_image_dir(str(tmp_path))
    with pikepdf.open(pages[0].ref.path) as pdf:
        assert len(pdf.pages) == 2
        for page in pdf.pages:
            box = page.MediaBox
            assert (float(box[2]), float(box[3])) == (612.0, 792.0)


def test_03_tiff_with_real_dpi_unchanged(tmp_path, monkeypatch):
    tiff = tmp_path / "scan.tiff"
    Image.new("RGB", (300, 400), "white").save(tiff, dpi=(300, 300))

    assert _page_size(tiff, tmp_path, monkeypatch) == (72.0, 96.0)


def test_04_png_with_dpi_unchanged(tmp_path, monkeypatch):
    png = tmp_path / "scan.png"
    Image.new("RGB", (300, 400), "white").save(png, dpi=(300, 300))

    assert _page_size(png, tmp_path, monkeypatch) == (72.0, 96.0)
