"""Full-sheet guillotine cut order and printable cut-order template."""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import pikepdf
from pikepdf import Name

from deckle.core.card_layout import card_grid
from deckle.core.card_presets import UNVERIFIED_NOTICE
from deckle.core.models import CardSettings
from deckle.core.paths import atomic_output


@dataclass(frozen=True)
class Cut:
    number: int
    orientation: Literal["horizontal", "vertical"]
    position_pt: float
    start_pt: float
    end_pt: float


def _layout(settings: CardSettings, paper_pt: tuple[float, float]):
    grid = card_grid(settings, paper_pt)
    width, height = paper_pt
    pad = (settings.bleed_pt if settings.border_enabled else 0.0) + (3.0 if settings.cut_marks else 0.0)
    cw, ch = grid.cell_pt
    xs, ys = [], []
    for row in range(grid.rows):
        for column in range(grid.columns):
            x = grid.origin_pt[0] + column * (cw + settings.gap_x_pt) + pad
            y = height - grid.origin_pt[1] - row * (ch + settings.gap_y_pt) - pad - settings.height_pt
            xs.extend((x, x + settings.width_pt))
            ys.extend((y, y + settings.height_pt))
    return grid, (width, height), xs, ys


def _unique(values: list[float]) -> list[float]:
    result = []
    for value in sorted(values):
        if not result or abs(value - result[-1]) > 1e-6:
            result.append(value)
    return result


def cut_plan(settings: CardSettings, paper_pt: tuple[float, float]) -> tuple[Cut, ...]:
    """Plan full-width cuts top to bottom, then full-height cuts left to right.

    This order makes every full-width cut first, stacks the strips, then makes
    every vertical cut through the stack. It is one workable order, not the
    only one, and has not been checked on a real guillotine. A full grid is
    planned; a partial final sheet uses the same cuts and some may touch no card.
    """
    _, (width, height), xs, ys = _layout(settings, paper_pt)
    cuts = []
    for number, y in enumerate(sorted(_unique(ys), reverse=True), 1):
        cuts.append(Cut(number, "horizontal", y, 0.0, width))
    offset = len(cuts)
    for index, x in enumerate(_unique(xs), 1):
        cuts.append(Cut(offset + index, "vertical", x, 0.0, height))
    return tuple(cuts)


def cut_order_summary(cuts) -> dict[str, int]:
    horizontal = sum(cut.orientation == "horizontal" for cut in cuts)
    vertical = sum(cut.orientation == "vertical" for cut in cuts)
    return {"horizontal": horizontal, "vertical": vertical, "total": horizontal + vertical}


def _text(value: str) -> bytes:
    escaped = value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    return escaped.encode("latin-1", "replace")


def _pdf_content(settings, paper_pt, cuts) -> bytes:
    width, height = paper_pt
    _, _, xs, ys = _layout(settings, paper_pt)
    # Reconstruct unique trim rectangles from the row/column grid.
    grid, _, _, _ = _layout(settings, paper_pt)
    pad = (settings.bleed_pt if settings.border_enabled else 0.0) + (3.0 if settings.cut_marks else 0.0)
    cw, ch = grid.cell_pt
    ops = [b"q\n0.6 G\n0.25 w\n"]
    radius = settings.corner_radius_pt
    k = 0.5523
    for row in range(grid.rows):
        for column in range(grid.columns):
            x = grid.origin_pt[0] + column * (cw + settings.gap_x_pt) + pad
            y = height - grid.origin_pt[1] - row * (ch + settings.gap_y_pt) - pad - settings.height_pt
            w, h = settings.width_pt, settings.height_pt
            if settings.corner_guide != "none":
                r = min(radius, w / 2, h / 2)
                ops.append((f"{x+r:g} {y:g} m {x+w-r:g} {y:g} l "
                            f"{x+w-r+k*r:g} {y:g} {x+w:g} {y+r-k*r:g} {x+w:g} {y+r:g} c\n"
                            f"{x+w:g} {y+h-r:g} l {x+w:g} {y+h-r+k*r:g} {x+w-r+k*r:g} {y+h:g} {x+w-r:g} {y+h:g} c\n"
                            f"{x+r:g} {y+h:g} l {x+r-k*r:g} {y+h:g} {x:g} {y+h-r+k*r:g} {x:g} {y+h-r:g} c\n"
                            f"{x:g} {y+r:g} l {x:g} {y+r-k*r:g} {x+r-k*r:g} {y:g} {x+r:g} {y:g} c\nh S\n").encode())
            else:
                ops.append(f"{x:g} {y:g} {w:g} {h:g} re S\n".encode())
    ops.append(b"Q\nq\n0 G\n0.5 w\n")
    for cut in cuts:
        if cut.orientation == "horizontal":
            ops.append(f"{cut.start_pt:g} {cut.position_pt:g} m {cut.end_pt:g} {cut.position_pt:g} l S\n".encode())
            label_x, label_y = 4.0, cut.position_pt + 2
        else:
            ops.append(f"{cut.position_pt:g} {cut.start_pt:g} m {cut.position_pt:g} {cut.end_pt:g} l S\n".encode())
            label_x, label_y = cut.position_pt, height - 12
        ops.append(b"BT /F1 9 Tf " + f"{label_x:g} {label_y:g} Td (".encode() + str(cut.number).encode() + b") Tj ET\n")
    summary = cut_order_summary(cuts)
    guide = settings.corner_guide
    footer = [f"Cut order: {summary['total']} cuts ({summary['horizontal']} horizontal, then {summary['vertical']} vertical).",
              "Make every horizontal cut across the full sheet, stack the strips, then make the vertical cuts.",
              f"Corner guide: {guide}. {UNVERIFIED_NOTICE}"]
    # Keep footer within the page with manual word wrapping.
    max_chars = max(20, int((width - 16) / 4.2))
    lines = []
    for paragraph in footer:
        line = ""
        for word in paragraph.split():
            if line and len(line) + len(word) + 1 > max_chars:
                lines.append(line); line = ""
            line = f"{line} {word}".strip()
        if line: lines.append(line)
    y = 8 + (len(lines) - 1) * 9
    for line in lines:
        ops.append(b"BT /F1 8 Tf 8 " + f"{y:g} Td (".encode() + _text(line) + b") Tj ET\n")
        y -= 9
    ops.append(b"Q\n")
    return b"".join(ops)


def write_cut_order_pdf(settings: CardSettings, paper_pt: tuple[float, float], path: str | Path) -> int:
    cuts = cut_plan(settings, paper_pt)
    pdf = pikepdf.Pdf.new()
    try:
        page = pdf.add_blank_page(page_size=paper_pt)
        font = pikepdf.Dictionary(Type=Name.Font, Subtype=Name.Type1, BaseFont=Name.Helvetica)
        font_name = page.add_resource(font, Name.Font, prefix="F")
        # Content uses the same Helvetica resource name returned by pikepdf.
        content = _pdf_content(settings, paper_pt, cuts).replace(b"/F1", b"/" + str(font_name).lstrip("/").encode())
        page.contents_add(content)
        with atomic_output(path) as scratch:
            pdf.save(scratch)
    finally:
        pdf.close()
    return len(cuts)
