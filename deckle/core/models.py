"""Pure data models for Deckle's four-level page vocabulary.

Source page -> output page -> sheet -> pass. All types here are frozen
dataclasses with full type annotations and no behavior beyond simple
derived properties. This module must not import PySide6, PyQt, or any
PDF/image I/O library -- see ``tests/test_core_purity.py``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Placement:
    """An affine placement of a page's content on a sheet, in PDF points.

    Origin is bottom-left, matching PDF page-coordinate conventions.

    :ivar scale_x: horizontal scale factor applied to the source content.
    :ivar scale_y: vertical scale factor. Equal to ``scale_x`` for every
        placement Deckle emits -- aspect ratio is never distorted.
    :ivar tx: translation of the content's lower-left corner, in sheet
        points.
    :ivar ty: translation of the content's lower-left corner, in sheet
        points.
    :ivar rotate_deg: rotation applied about the placement's own footprint
        centre, in degrees **clockwise** -- the same direction PDF
        ``/Rotate`` and pdfium's ``rotation`` both mean, so the preview,
        the thumbnail grid and the exported sheet cannot disagree about
        which way a page turned. ``0``, ``90``, ``180`` or ``270``;
        ``tx``/``ty`` already describe the *post*-rotation footprint.

        This is the **total** rotation: the user's own
        ``SourcePage.rotate_deg`` composed with whatever
        ``landscape_policy`` added, as ``(user + policy) % 360``. It used
        to carry the policy's decision alone, so a page the user turned in
        Arrange exported unturned.
    """

    scale_x: float
    scale_y: float
    tx: float
    ty: float
    rotate_deg: int


@dataclass(frozen=True)
class SourceRef:
    """A reference to a single page within a source file on disk.

    :ivar path: the file the page lives in, **absolute** for anything the
        loader produced. It is written into ``.deckle`` files and resolved
        by whoever opens one next, from whatever directory they happen to
        be in, so a relative path is a project that only opens from the
        folder it was made in. ``deckle.core.loader`` is the one place that
        absolutises it. Managed image imports are serialized relative to the
        saved project, then resolved back to absolute paths when opened.
        Empty for a blank inserted in the arrange view --
        see ``deckle.app.state.BLANK_SOURCE_PATH`` -- which must stay
        empty, because ``os.path.abspath("")`` is the current working
        directory and :func:`is_blank_page` tests for ``""``. Projects
        saved before this invariant existed may still hold a relative
        path; they load exactly as they did.
    :ivar page_index: zero-based index within that file. ``-1`` for an
        inserted blank.
    :ivar sha256: the content hash of the whole file at import time. This
        is what lets ``deckle.core.project_io.load_project`` tell "the
        source moved" apart from "the source changed underneath us".
    :ivar width_pt: the page's upright width in PDF points.
    :ivar height_pt: the page's upright height in PDF points.
    :ivar managed_import: a generated image PDF that travels with user-saved projects.
    """

    path: str
    page_index: int
    sha256: str
    width_pt: float
    height_pt: float
    # Normalized image PDFs are copied beside user-saved projects for portability.
    managed_import: bool = False


BLANK_SOURCE_PATH = ""
"""``SourceRef.path`` for a blank the user inserted, as opposed to imported.

A blank references no file. It is not the same thing as the filler the
imposer appends to round a signature out: that one is ``source_ref=None``
and ``is_filler=True``, produced by the layout, and never appears in
``Project.pages``. This marker identifies a page the *user* asked for and
that therefore has a position in the document they can move and delete.

The two converge at the imposer, which turns an inserted blank into exactly
the same filler an appended one produces -- see
:func:`deckle.core.layout.is_blank_page`. Everything downstream then handles
one concept instead of two.
"""


def is_blank_page(page: "SourcePage") -> bool:
    """Whether ``page`` is a blank the user inserted.

    :param page: the page to test.
    :returns: ``True`` for an inserted blank.

    Lives in the core rather than the app because the imposer has to know:
    a blank carries no file to open and no dimensions worth measuring, and
    treating it as an ordinary page breaks both export and scaling.
    """
    return page.ref.path == BLANK_SOURCE_PATH


@dataclass(frozen=True)
class SourcePage:
    """A page as it exists in the input, before placement is decided.

    :ivar ref: where the page's content comes from.
    :ivar rotate_deg: the user's own rotation for this page, in degrees
        clockwise, applied on top of whatever the source file says.
        Distinct from ``Placement.rotate_deg``, which is this value
        composed with the imposer's ``landscape_policy`` decision.
    :ivar skipped: whether the page is excluded from imposition entirely.
        A skipped page keeps its position in ``Project.pages`` so
        un-skipping restores it where it was.
    """

    ref: SourceRef
    rotate_deg: int
    skipped: bool


@dataclass(frozen=True)
class OutputPage:
    """A source page (or blank filler) assigned a placement on a sheet.

    :ivar source_ref: the content placed here, or ``None`` for a filler.
    :ivar placement: the exact geometry the exporter will reproduce.
    :ivar is_filler: whether this slot is padding rather than content.
        Filler pages exist so signature arithmetic works out; the exporter
        leaves their page blank.
    """

    source_ref: SourceRef | None
    placement: Placement
    is_filler: bool
    crop_pt: tuple[float, float, float, float] | None = None
    """Insets removed from the source page before placing it, or ``None``.

    Carried here because the imposer decides it and the exporter only
    reproduces it -- the exporter is never handed ``LayoutSettings``, and
    working the crop out for itself would make it a second implementation
    of a layout decision, free to disagree with the plan the preview and
    the schedule were built from.

    ``placement.scale_x`` and ``tx``/``ty`` already describe the *cropped*
    content, so a consumer that ignores this field draws the whole source
    page scaled as though it were cropped -- which is why it is part of
    the export cache key.
    """

    card: "CardDecoration | None" = None


@dataclass(frozen=True)
class CardAsset:
    id: str
    label: str
    original_path: str
    original_sha256: str
    page: SourcePage


@dataclass(frozen=True)
class CardFace:
    asset_id: str
    rotate_deg: int = 0


@dataclass(frozen=True)
class CardEntry:
    id: str
    front: CardFace
    back: CardFace | None = None
    copies: int = 1
    skipped: bool = False


@dataclass(frozen=True)
class CardSettings:
    width_pt: float = 180.0
    height_pt: float = 252.0
    margin_x_pt: float = 18.0
    margin_y_pt: float = 18.0
    gap_x_pt: float = 0.0
    gap_y_pt: float = 0.0
    border_enabled: bool = True
    border_width_pt: float = 9.0
    bleed_pt: float = 3.0
    fit: Literal["contain", "cover"] = "contain"
    cut_marks: bool = False
    corner_guide: Literal["none", "rounded", "punch"] = "none"
    corner_radius_pt: float = 9.0


@dataclass(frozen=True)
class CardDeck:
    assets: tuple[CardAsset, ...]
    cards: tuple[CardEntry, ...]
    settings: CardSettings
    back_mode: Literal["shared", "individual"] = "individual"
    shared_back: CardFace | None = None


@dataclass(frozen=True)
class CardDecoration:
    card_id: str
    copy_index: int
    trim_rect_pt: tuple[float, float, float, float]
    art_rect_pt: tuple[float, float, float, float]
    bleed_rect_pt: tuple[float, float, float, float]
    black_border: bool


@dataclass(frozen=True)
class Mark:
    """A single line-segment mark drawn on a sheet, in sheet points.

    Origin is bottom-left, matching PDF page-coordinate conventions. Every
    mark is a line segment regardless of ``kind`` -- no colour, no width, no
    fill. Stroke styling is entirely the renderer's concern.

    :ivar kind: what the segment means to a binder. ``fold_line`` is where
        the sheet folds, ``sewing_station`` where a needle goes through,
        ``signature_order`` the staircase bar that makes a miscollated
        stack visible before a single stitch. ``corner_round`` and
        ``corner_punch`` are short ticks pointing at a card corner.
    :ivar x0: start of the segment, in sheet points.
    :ivar y0: start of the segment, in sheet points.
    :ivar x1: end of the segment, in sheet points.
    :ivar y1: end of the segment, in sheet points.
    """

    kind: Literal["sewing_station","signature_order","fold_line","cut_line","corner_round","corner_punch"]
    x0: float
    y0: float
    x1: float
    y1: float


@dataclass(frozen=True)
class Side:
    """One printable face of a sheet: its output pages plus any marks.

    :ivar pages: the leaves imposed onto this face -- one under gutter
        shift, two under folio. Never empty: an absent side is ``None``,
        never ``Side(pages=())``, which is what keeps "this face does not
        exist" distinct from "this face carries only filler". See
        ``deckle.core.print_session`` for why that distinction is
        load-bearing.
    :ivar marks: bindery marks drawn on this face.
    :raises ValueError: if ``pages`` is empty.
    """

    pages: tuple[OutputPage, ...]
    marks: tuple[Mark, ...] = ()

    def __post_init__(self) -> None:
        if not self.pages:
            raise ValueError(
                "Side.pages must not be empty -- an absent side is None, "
                "never Side(pages=())"
            )


@dataclass(frozen=True)
class Sheet:
    """One physical piece of paper with an optional front and back.

    :ivar index: the sheet's position in the plan, and the identifier every
        pass, export subset and cache key refers to it by.
    :ivar front: the first face through the printer, or ``None``.
    :ivar back: the second face, or ``None`` for a face that does not
        exist -- as distinct from one carrying only filler, which is a
        ``Side`` whose pages are all blank. See ``Side.pages``.

        **No strategy currently produces ``None`` here.** This previously
        claimed an odd final sheet under gutter shift has no back, which
        is not true: ``layout._pad_to_even`` rounds the slot count up
        before sheets are built, so every gutter-shift sheet gets both
        faces and the last back is filler rather than absent. Saddle
        stitch pads to a multiple of four for the same reason.

        The field stays because the distinction is real and the exporter
        has to honour it either way -- and the two consumers want opposite
        things. A both-faces export omits an absent face; a manual-duplex
        pass pads it with a blank, because a pass's pages map one-to-one
        onto the sheets being fed and dropping one shifts every later back
        onto the wrong front.
    """

    index: int
    front: Side | None
    back: Side | None


@dataclass(frozen=True)
class LayoutWarning:
    """A non-fatal issue surfaced while planning a sheet's layout.

    Advisory by construction: a warning never stops an imposition and never
    changes an exit code. It is said out loud so the user can decide, which
    is why every consumer -- the CLI, the preview badge -- surfaces them
    rather than filtering them.

    :ivar sheet_index: the sheet the warning is about, so a viewer can show
        it beside that sheet instead of as a global modal. ``-1`` for a
        warning raised at import time, before sheets exist.
    :ivar kind: a stable identifier for the class of problem.
    :ivar detail: the user-facing explanation.
    """

    sheet_index: int
    kind: Literal[
        "clipped_by_page",
        "clipped_by_imageable_area",
        "mixed_orientation",
        "mixed_dpi",
        "sheet_orientation",
        "signature_padding",
        "creep_advisory",
        "grain_direction",
        # Emitted by `loader.load_image_dir` and, until 2026-09-11, absent
        # from this list -- so the one kind a *user* sees most often was
        # the one the contract did not admit.
        "skipped_non_image_files",
        # Removed by B31 (2026-09-11) because a `PrinterProfile` then held
        # one border for both orientations, so nothing could emit it.
        # Back with F12 §B, which gave the profile a landscape border:
        # emitted by `preview_view.landscape_imageable_warnings` for a
        # measured printer, landscape paper, and no landscape measurement.
        "landscape_imageable_unverified",
    ]
    detail: str


@dataclass(frozen=True)
class Signature:
    """A group of sheets folded and nested together as one signature.

    :ivar index: the signature's position in binding order, and what the
        ``signature_order`` mark encodes as its staircase step.
    :ivar sheet_indices: the ``Sheet.index`` values in this signature,
        contiguous and in binding order. Concatenating every signature's
        indices reproduces the plan's sheets exactly once each -- an
        invariant ``SaddleStitchStrategy`` asserts rather than assumes.
    :ivar blank_count: how many of this signature's slots are padding.
    """

    index: int
    sheet_indices: tuple[int, ...]
    blank_count: int


@dataclass(frozen=True)
class SheetPlan:
    """The full set of sheets produced by imposing a project's pages.

    :ivar sheets: every sheet, in print order.
    :ivar paper_pt: the paper size the sheets were laid out for, as
        ``(width, height)`` in points.
    :ivar warnings: everything non-fatal noticed while planning. Advisory,
        never a failure -- but callers are expected to surface them.
    :ivar signatures: the signature grouping, empty under
        ``fold_scheme="none"`` where there is nothing to gather.
    """

    sheets: tuple[Sheet, ...]
    paper_pt: tuple[float, float]
    warnings: tuple[LayoutWarning, ...]
    signatures: tuple[Signature, ...] = ()

    def __post_init__(self) -> None:
        # Coerced rather than required. `frozen=True` stops a caller rebinding
        # these and says nothing about `plan.sheets.append(...)`, and a plan is
        # shared by the undo stack, the preview, the schedule and the exporter.
        # Every producer builds a local list, which is the right way to build
        # one, so the conversion belongs here.
        object.__setattr__(self, "sheets", tuple(self.sheets))
        object.__setattr__(self, "warnings", tuple(self.warnings))
        object.__setattr__(self, "signatures", tuple(self.signatures))


@dataclass(frozen=True)
class LayoutSettings:
    """User-configurable layout and binding options for imposition.

    The three margin fields, ``gutter_pt`` and ``slack_to`` carry their own
    extended documentation below -- they are the settings whose behaviour
    is not recoverable from their names.

    :ivar paper: sheet size as ``(width, height)`` in points.
    :ivar gutter_pt: the spine margin. See ``margin_outer_pt`` for why this
        is the fourth margin and not a separate concept.
    :ivar binding_edge: which edge the book is bound on. Under
        ``fold_scheme="folio"`` this changes meaning to *reading
        direction* -- see ``deckle.core.layout.SaddleStitchStrategy``.
    :ivar start_on_recto: whether the first content page is a right-hand
        page. Honoured for free in the one-page-per-side layout, where
        output index 0 is a recto by definition.
    :ivar landscape_policy: what to do with a landscape page in a portrait
        cell. ``rotate`` turns it 90 degrees so it fills the cell, and
        warns. ``scale`` leaves it upright, which -- because content is
        always fitted to the box in both dimensions -- means it fills the
        box's width and sits centred vertically, with bands above and
        below.

        There used to be a third value, ``letterbox``, whose promised
        behaviour was that last sentence. It never branched on anything:
        the only comparison in the imposer is ``== "rotate"``, so
        ``scale`` and ``letterbox`` produced byte-identical placements. A
        ``.deckle`` carrying it loads as ``scale``.
    :ivar margin_top_pt: head margin, in points.
    :ivar margin_bottom_pt: tail margin, in points.
    :ivar fold_scheme: ``none`` for one page per side, ``folio`` for
        saddle-stitch signatures.
    :ivar sheets_per_signature: how many sheets are nested into one
        gathering under ``folio``.
    :ivar paper_thickness_pt: stock thickness, used **only** to predict
        fore-edge creep as an advisory. No placement Deckle emits ever
        differs because of this value.
    :ivar sewing_stations: how many sewing-station marks per signature.
        ``0`` disables them.
    :ivar blank_mode: where padding blanks land -- all in the final
        signature (``end``), or spread so no gathering is more than one
        sheet thinner than its neighbours (``balanced``).
    """

    paper: tuple[float, float]
    gutter_pt: float
    binding_edge: Literal["left", "right"]
    # There is deliberately no scale mode. Content is always scaled to the
    # largest size fitting the content box in BOTH dimensions -- which fills
    # the page height whenever height is the binding constraint, and scales
    # down when width is. The earlier "fill height" mode differed from this
    # only by overflowing the page, and once margins existed its sole
    # distinct behaviour was producing output that could not be printed.
    start_on_recto: bool = True
    landscape_policy: Literal["rotate", "scale"] = "rotate"
    margin_top_pt: float = 0.0
    margin_bottom_pt: float = 0.0
    margin_outer_pt: float = 0.0
    """Margins on the three non-spine edges: head, tail, and fore-edge.

    The **fourth** edge is the spine, and its margin is ``gutter_pt`` -- the
    gutter *is* the inner margin, so these four fields describe all four
    sides of the page. Each is honoured exactly: any slack left over after
    scaling lands on the fore-edge, never on the spine, so the gutter you
    ask for is the gutter you get.

    All default to 0.0, which reproduces edge-to-edge behaviour -- rarely
    what you want on a real printer. Content scaled to full page height has
    no head or tail margin at all, so it necessarily falls inside the
    printer's non-printable border and triggers
    ``clipped_by_imageable_area``.
    """

    slack_to: Literal["gutter", "outer", "split"] = "gutter"
    """Where spare horizontal width goes when content is narrower than its box.

    Source pages of differing widths produce differing slack, and this
    decides which margin absorbs the difference -- i.e. which one stays
    constant through the book and which one varies.

    ``gutter`` (default) -- all slack to the spine. The fore-edge is exact
    and identical on every page; the gutter varies and is a **minimum**.
    Good default because the fore-edge is the edge you see when the book is
    closed, and gutter variation disappears into the binding.

    ``outer`` -- all slack to the fore-edge. The gutter is exact and
    identical on every page; the fore-edge varies. Prefer this when a
    consistent spine margin matters more, e.g. a fixed punch or sewing
    template.

    ``split`` -- half each. Both vary, but their requested difference is
    preserved and the content sits visually centred between them.

    Vertical slack is always split: neither head nor tail has a binding to
    accommodate, so there is nothing to bias toward.
    """

    margins_linked: bool = True
    """Whether the UI edits the three margins as one value or individually.

    Persisted with the project so reopening restores how you were working,
    not just the numbers. Purely presentational -- the imposer always reads
    the three fields independently.
    """

    fold_scheme: Literal["none","folio"] = "none"
    sheets_per_signature: int = 4
    grain: Literal["long", "short", "unknown"] = "unknown"
    """Which way the paper's fibres run. Defaults to ``"unknown"``, silent.

    Grain is the material property bookbinding literature treats as most
    consequential, and no imposition tool models it. Fibres align during
    manufacture, and paper folds cleanly *along* them and cracks *across*
    them. A book folded against the grain will not open flat, cockles when
    glue introduces moisture, and warps as humidity changes.

    ``"long"`` means the fibres run along the sheet's longer edge, which is
    what ordinary office letter and A4 stock is. ``"short"`` means the
    shorter edge -- binders buy short-grain stock specifically so a
    half-folded sheet folds with the grain rather than across it.

    The rule this exists to check is simply: **grain should run parallel to
    the spine.** Deckle knows the sheet size, its orientation and where the
    spine falls, which is everything the check needs.

    Default ``"unknown"`` because most people do not know their paper's
    grain and a warning they cannot act on is noise. Set it and Deckle will
    tell you when a fold is going to fight the paper.
    """

    paper_thickness_pt: float = 0.0
    sewing_stations: int = 3

    sewing_station_positions_pt: tuple[float, ...] | None = None
    """Exact station positions, measured up from the tail, or ``None``.

    ``sewing_stations`` says "this many, evenly spaced", which describes a
    pamphlet stitch and nothing else. It cannot say what the three
    commonest structures need: sewing on tapes wants a *pair* of stations
    either side of each tape at the tape's width, kettle stitches sit at a
    fixed inset from head and tail with the rest spread between them, and a
    long-stitch pattern is chosen for the cover. No integer produces any of
    those, so the printed marks were wrong lines on the fold of every
    signature and a binder pierced against a jig instead.

    When set, this wins over ``sewing_stations`` entirely -- the same
    relationship ``signature_lengths`` has with ``sheets_per_signature``:
    both describe how to *derive* a layout, and the user has instead stated
    one.

    Positions are in points from the tail (``y = 0``), matching every other
    coordinate in :mod:`deckle.core.marks`. Stored sorted and
    de-duplicated by whoever accepts them, so the imposer never has to
    decide what two identical stations mean. Whether they FIT the sheet is
    checked at imposition, where the sheet height is finally known.

    The ``int`` above stays, and stays the default, so this is not a
    ``.deckle`` migration: ``_layout_from_dict`` defaults a missing key and
    warns on an unknown one, so projects open in both directions unchanged.
    """

    blank_mode: Literal["end","balanced"] = "end"

    signature_lengths: tuple[int, ...] | None = None
    """Explicit sheet counts per signature, or ``None`` for uniform ones.

    ``sheets_per_signature`` says "make them all this big and let the last
    one be whatever is left", which cannot express either job a binder
    actually has. A page count that divides badly: ``7,7,6,6`` beats
    ``4,4,4,4,4,4,2`` and six blank leaves at the end. And chapter-aligned
    gatherings, where a chapter break should fall on a signature boundary
    so the book opens flat there.

    When set, this wins over ``sheets_per_signature`` and over
    ``blank_mode`` -- both describe how to *derive* a grouping, and the
    user has instead stated one. The lengths must sum to the document's
    sheet count exactly; see
    :func:`deckle.core.signatures.split_signatures_at` for why that is
    refused rather than reconciled.
    """

    crop_odd_pt: tuple[float, float, float, float] | None = None
    crop_even_pt: tuple[float, float, float, float] | None = None
    """Space removed from each source page before it is imposed.

    ``(left, bottom, right, top)`` insets in points, or ``None`` for no
    crop. Every other setting here *adds* space; this is the only one that
    takes it away, and without it there is no way to remove whitespace
    already baked into the source.

    That matters more than it sounds. The usual source for a hand-bound
    book is a scan or a public-domain PDF typeset for a different trim
    size, carrying an inch or more of white on every edge. Scaling it into
    a small cell scales the margins too, so the type comes out tiny and
    the page mostly empty. Cropping first is the only way to get readable
    type at a small trim size.

    **Insets, not an absolute rectangle.** One document can hold pages of
    different sizes -- the book that motivated ``document_scale`` has 264
    pages at one width and two outliers -- and a fixed rectangle means
    something different on each of them. "Half an inch off the left" means
    the same thing on all of them.

    ``crop_odd_pt`` applies to odd-numbered pages as a reader counts them
    (page 1 is ``page_index`` 0), ``crop_even_pt`` to even. Setting only
    ``crop_odd_pt`` crops the whole document; setting both handles a scan
    whose gutter swaps sides every leaf, which one rectangle cannot fit.
    """

    trim_pt: float = 0.0
    """How deep the finished block is trimmed on its three non-spine edges.

    ``0.0`` (the default) draws no cut lines at all -- the same shape as
    ``sewing_stations = 0``, rather than a second boolean whose off-state
    duplicates a number that can already say it.

    Cutting and folding are different physical operations, so a cut line
    is a distinct ``Mark`` kind and not a fold line somewhere else. After
    sewing, the block is trimmed square on head, tail and fore-edge; a
    line printed at the trim depth is where the plough goes, and it shows
    you *before* cutting whether any text falls inside it.

    The spine is never trimmed, and which edge that is changes per face:
    the gutter alternates between recto and verso, so the fore-edge
    alternates with it. Under ``fold_scheme="folio"`` the fold is in the
    middle and **both** outer edges are fore-edges.
    """


@dataclass(frozen=True)
class Project:
    """The document model: source pages plus layout and printer settings.

    :ivar pages: the ordered page list, including skipped pages and
        inserted blanks. Plain Python value objects -- never a
        ``pikepdf.Pdf.pages`` proxy; see
        ``deckle.app.views.arrange_view`` for why that boundary matters.
    :ivar layout: the imposition settings.
    :ivar printer: the printer name recorded with the project, or ``None``.
    """

    pages: tuple[SourcePage, ...]
    layout: LayoutSettings
    printer: str | None
    kind: Literal["book", "cards"] = "book"
    card_deck: CardDeck | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "pages", tuple(self.pages))
