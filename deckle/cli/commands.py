"""The subcommands, and the glue they share.

Every ``_cmd_*`` here has the same shape and it is worth stating once:
check the destination before doing any work, resolve the input, impose,
say what was noticed, write, and say what was written. The order is not
arbitrary -- validating ``-o`` first is why imposing a 300-page book and
*then* discovering the output folder does not exist is not something
Deckle does.

The ``*_or_report`` wrappers live here rather than in
:mod:`deckle.cli.report` because each of them performs the operation as
well as reporting it, and the operation is what decides where it belongs.

Three imports are deliberately function-local rather than at the top of
this module: :mod:`deckle.core.render` pulls in ``pypdfium2``, and ``PIL``
and :mod:`deckle.core.dummy` are similarly heavy. Hoisting them would make
every ``deckle-cli info`` pay for the rasteriser.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import sys
from pathlib import Path
import warnings

from deckle.core.diagnostics import log_event, log_exception
from deckle.core.export import export as export_plan
from deckle.core.layout import (
    GutterShiftStrategy,
    LayoutStrategy,
    SaddleStitchStrategy,
)
from deckle.core.loader import (
    ImportedPages,
    SourceLoadError,
    apply_page_selection,
    load_image_dir,
    load_pdf,
)
from deckle.core.models import LayoutSettings, Project, SourcePage
from deckle.core.models import is_blank_page
from deckle.core.card_layout import card_grid, impose_cards
from deckle.core.cards import active_copy_count, card_output_problems, project_source_pages
from deckle.core.outputs import describe_write_failure, output_path_problem
from deckle.core.paper import (
    GRADE_BASIS_SIZES_IN, caliper_from_weight,
)
from deckle.core.paths import atomic_output, write_text_atomic
from deckle.core.printing import pass_export, plan_passes
from deckle.core.profiles import BUILTIN_PRESETS, PrinterProfile, saved_profiles
from deckle.core.project_io import (
    SourceChangedWarning,
    SourceMissingError,
    load_project,
    save_project,
)
from deckle.core.report import (
    info_report,
    print_plan_report,
    profile_entry,
    profile_list_report,
    profile_report,
    schedule_report,
)
from deckle.core.schedule import build_schedule, format_schedule_text

from deckle.cli import report, values


def _cmd_card_presets(args: argparse.Namespace) -> int:
    """List the available card size presets."""
    from deckle.core.card_presets import CARD_PRESETS, UNVERIFIED_NOTICE

    if args.json:
        presets = []
        for preset in CARD_PRESETS:
            width_in, height_in = preset.width_pt / 72, preset.height_pt / 72
            width_mm, height_mm = preset.width_pt * 25.4 / 72, preset.height_pt * 25.4 / 72
            presets.append({
                "key": preset.key, "label": preset.label,
                "width_pt": preset.width_pt, "height_pt": preset.height_pt,
                "width_in": width_in, "height_in": height_in,
                "width_mm": width_mm, "height_mm": height_mm,
                "source": preset.source,
            })
        report._emit_json({"presets": presets, "verified_on_paper": False, "notice": UNVERIFIED_NOTICE})
        return 0
    for preset in CARD_PRESETS:
        width_in, height_in = preset.width_pt / 72, preset.height_pt / 72
        width_mm, height_mm = preset.width_pt * 25.4 / 72, preset.height_pt * 25.4 / 72
        print(f"{preset.key:<10} {width_in:g} x {height_in:g} in   "
              f"{preset.width_pt:g} x {preset.height_pt:g} pt   "
              f"({width_mm:.1f} x {height_mm:.1f} mm)")
    print()
    print("Sizes are trade conventions, not a formal standard. Sources: see docs/GUIDE.md.")
    print(UNVERIFIED_NOTICE)
    return 0


def _cmd_card_apply(args: argparse.Namespace) -> int:
    """Apply card settings and save a new card project."""
    import math
    from dataclasses import replace
    from deckle.core.card_presets import apply_preset, UNVERIFIED_NOTICE
    from deckle.core.card_utilisation import card_utilisation, rotated_deck, utilisation_text
    from deckle.core.cards import active_copy_count, project_source_pages, validate_card_deck
    from deckle.core.models import CardDeck

    if not _is_project_file(args.source):
        print("error: card-apply works on card projects", file=sys.stderr)
        return 1
    if report._report_output_problem(args.output, args.source):
        return 1
    project = _load_project_or_report(args.source)
    if project is None:
        return 1
    if project.kind != "cards" or not isinstance(project.card_deck, CardDeck):
        print("error: card-apply works on card projects", file=sys.stderr)
        return 1
    deck = project.card_deck
    try:
        if args.preset:
            deck = replace(deck, settings=apply_preset(deck.settings, args.preset))
        settings = deck.settings
        if args.cut_marks:
            settings = replace(settings, cut_marks=True)
        if args.corner_radius_mm is not None:
            if not math.isfinite(args.corner_radius_mm) or args.corner_radius_mm <= 0:
                raise ValueError("corner radius mm must be a finite number greater than zero")
            settings = replace(settings, corner_radius_pt=args.corner_radius_mm * 72 / 25.4)
        if args.corner_guide is not None:
            settings = replace(settings, corner_guide=args.corner_guide)
        deck = replace(deck, settings=settings)
        validate_card_deck(deck)
        if args.rotate_cards:
            deck = rotated_deck(deck)
            validate_card_deck(deck)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    for source in project_source_pages(project):
        problem = output_path_problem(args.output, source.ref.path)
        if problem:
            print(f"error: {problem}", file=sys.stderr)
            return 1
    updated = dataclasses.replace(project, card_deck=deck)
    try:
        save_project(updated, args.output)
    except OSError as exc:
        report._report_write_failure(args.output, exc)
        return 1
    print(f"wrote {args.output}")
    print(f"size: {deck.settings.width_pt:g} x {deck.settings.height_pt:g} pt")
    print(f"corner guides: {deck.settings.corner_guide}")
    print(f"rotated: {'yes' if args.rotate_cards else 'no'}")
    if args.rotate_cards:
        print("note: the back side's orientation after rotating is not verified on paper.")
    print(utilisation_text(card_utilisation(deck.settings, updated.layout.paper, copies=active_copy_count(deck))))
    print(UNVERIFIED_NOTICE)
    return 0


def _cmd_card_cuts(args: argparse.Namespace) -> int:
    """Write a numbered cut-order sheet for a card project."""
    from deckle.core.card_cuts import cut_order_summary, cut_plan, write_cut_order_pdf
    from deckle.core.card_presets import UNVERIFIED_NOTICE
    from deckle.core.models import CardDeck

    if not _is_project_file(args.source):
        print("error: card-cuts works on card projects", file=sys.stderr)
        return 1
    if report._report_output_problem(args.output, args.source):
        return 1
    project = _load_project_or_report(args.source)
    if project is None:
        return 1
    if project.kind != "cards" or not isinstance(project.card_deck, CardDeck):
        print("error: card-cuts works on card projects", file=sys.stderr)
        return 1
    for source in project_source_pages(project):
        problem = output_path_problem(args.output, source.ref.path)
        if problem:
            print(f"error: {problem}", file=sys.stderr)
            return 1
    deck = project.card_deck
    try:
        cuts = cut_plan(deck.settings, project.layout.paper)
        count = write_cut_order_pdf(deck.settings, project.layout.paper, args.output)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        report._report_write_failure(args.output, exc)
        return 1
    summary = cut_order_summary(cuts)
    if args.json:
        report._emit_json({
            "output": args.output,
            "cuts": [dataclasses.asdict(cut) for cut in cuts],
            "summary": summary,
            "verified_on_paper": False,
            "notice": UNVERIFIED_NOTICE,
        })
    else:
        print(f"wrote {args.output}")
        print(f"cuts: {count} ({summary['horizontal']} horizontal, then {summary['vertical']} vertical)")
        print(UNVERIFIED_NOTICE)
    return 0



def _paper_thickness_from_args(args) -> float:
    """One sheet's caliper, from whichever way the user stated the paper.

    Two ways to say one thing is fine; a silent precedence between them is
    not, so giving both is refused rather than resolved. Someone who sets
    a weight and forgets an old `--paper-thickness` in a script would
    otherwise get a book bound to a number they did not give.

    :param args: the parsed arguments.
    :returns: the caliper in points, or ``0.0`` when unset.
    :raises ValueError: both forms were given, or pounds without a grade.
    """
    weight = getattr(args, "paper_weight", None)
    thickness = getattr(args, "paper_thickness", 0.0)
    if weight is None:
        return thickness
    if thickness:
        raise ValueError(
            "give either --paper-weight or --paper-thickness, not both: "
            "they are two ways to describe the same sheet, and there is no "
            "sensible rule for which one wins"
        )
    value, unit = weight
    grade = None
    if unit == "lb":
        grade = getattr(args, "paper_grade", None)
        if grade is None:
            raise ValueError(
                "--paper-weight in pounds also needs --paper-grade: a US "
                "basis weight means nothing without one, and 20lb is 75gsm "
                "as bond but 54gsm as cover. Expected one of "
                + ", ".join(sorted(GRADE_BASIS_SIZES_IN))
            )
    return caliper_from_weight(value, unit, args.paper_type, grade)



def _source_kind(path: str) -> str:
    """What ``source`` is, in the vocabulary the reports use.

    :param path: the path the user named.
    :returns: ``"project"``, ``"images"`` or ``"pdf"``.
    """
    if _is_project_file(path):
        return "project"
    return "images" if os.path.isdir(path) else "pdf"



def _load_source(path: str) -> list[SourcePage]:
    """Load a PDF file or a directory of images.

    The image-directory result is returned as-is rather than copied into a
    plain ``list``: ``load_image_dir`` returns an ``ImportedPages``, whose
    ``.warnings`` are what tell the user about mixed DPI or files that were
    skipped. Wrapping it in ``list()`` dropped every one of them on the
    floor before they reached :func:`deckle.cli.report._emit_warnings`.
    """
    if os.path.isdir(path):
        return load_image_dir(path)
    return load_pdf(path)



PROJECT_SUFFIX = ".deckle"



def _is_project_file(path: str) -> bool:
    """Whether ``path`` names a saved project rather than a source document.

    :param path: the path the user gave.
    :returns: ``True`` for a ``.deckle`` file.

    Decided by suffix, not by sniffing content: a project file is something
    Deckle wrote and the user named, and guessing would make
    ``book.pdf.deckle`` ambiguous for no benefit.
    """
    return path.lower().endswith(PROJECT_SUFFIX)



def _load_project_or_report(path: str) -> Project | None:
    """Open a ``.deckle``, or print an actionable error and return ``None``.

    :param path: the project file.
    :returns: the project, or ``None`` when it could not be opened.

    A project stores *references* to its sources, not their content, so it
    can outlive them. Both ways that goes wrong are reported plainly rather
    than as a traceback: the source has moved, or the source is still there
    but has been edited since the project was saved. The second is the
    dangerous one -- the imposition would be computed against content the
    user has not seen.
    """
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            # The directory the user is working in counts as chosen. Without
            # it, the ordinary case -- a project saved beside its output,
            # sources in Downloads -- advises on every single load, and Python
            # renders a bare warning with a file and line number that points
            # at Deckle rather than at anything the user did.
            project = load_project(path, allowed_roots=(os.getcwd(),))
        # Every one of them, not chosen classes (B23): `catch_warnings`
        # suppresses whatever it records, so a filter here is a filter on
        # what the user may find out, and it hid the warning that says this
        # file carries settings this build dropped. stderr, not stdout:
        # `--json` promises stdout carries the JSON document and nothing else.
        for warning in caught:
            print(f"note: {warning.message}", file=sys.stderr)
        return project
    except SourceMissingError as exc:
        print(
            f"error: cannot open {path}: a source file is missing -- "
            f"{exc.expected_path}. Restore it, or re-import from its new "
            "location.",
            file=sys.stderr,
        )
        log_exception("project_source_missing", exc, path=path)
        return None
    except SourceChangedWarning as exc:
        print(
            f"error: cannot open {path}: {exc.path} has changed since the "
            "project was saved. Imposing it would use content you have not "
            "reviewed. Re-import the file to accept the new version.",
            file=sys.stderr,
        )
        log_exception("project_source_changed", exc, path=path)
        return None
    except KeyError as exc:
        # `str(KeyError)` is the bare key, so the default branch below
        # produced "error: cannot open job.deckle: 'pages'" -- which names
        # the problem only to someone who already knows the file format.
        print(
            f"error: cannot open {path}: it is missing {exc} and so is not a "
            "complete Deckle project. If you edited it by hand, compare it "
            "against one Deckle wrote.",
            file=sys.stderr,
        )
        log_exception("project_open_failed", exc, path=path)
        return None
    except json.JSONDecodeError as exc:
        print(
            f"error: cannot open {path}: it is not valid JSON ({exc.msg} at "
            f"line {exc.lineno}), so it is not a Deckle project file.",
            file=sys.stderr,
        )
        log_exception("project_open_failed", exc, path=path)
        return None
    except (OSError, ValueError) as exc:
        print(f"error: cannot open {path}: {exc}", file=sys.stderr)
        log_exception("project_open_failed", exc, path=path)
        return None



def _layout_flags_given(args: argparse.Namespace) -> list[str]:
    """Which layout options the user actually typed, as flag names.

    :param args: the parsed arguments. Both things this needs are on the
        namespace, put there by :func:`build_parser`: ``_subparser`` is the
        subparser they came from, for its defaults, and ``_layout_dests``
        is the set :func:`deckle.cli.options._layout_dests` derived once.
    :returns: the flags whose value differs from the default.

    Used to warn rather than silently ignore. Comparing against defaults is
    approximate -- typing the default value looks like not typing it -- but
    it errs toward silence, which is the right direction for a warning.

    Only genuine layout flags are considered. This used to exclude three
    ``dest`` names by hand and treat everything else on the subparser as
    layout, which named the wrong flags: ``--sheets``, ``--pass``,
    ``--profile``, ``--back-offset``, ``--rule`` and ``--printer`` are not
    layout and *are* honoured beside a project -- the GUIDE says so in as
    many words -- yet each was reported as "ignored", which is a message
    telling the user the opposite of what happened. The list could only
    grow: every non-layout flag added to any of these commands, including
    ``--json`` and ``--dry-run``, would have joined it.

    This used to take a parser and be handed a **freshly built one**: six
    subparsers and every flag and help string in the program, constructed
    on every ``.deckle`` load, then walked for a private
    ``argparse._SubParsersAction`` and indexed by ``args._command`` to
    rediscover the subparser the arguments had just come out of. It then
    built a *second* throwaway parser, in ``_layout_dests``, to read
    back the dests of the flags that subparser already carried.
    ``set_defaults`` carries both instead, so ``build_parser`` runs
    exactly once per invocation and this function constructs nothing at
    all.

    That rewrite left ``_command`` behind: ten ``set_defaults`` calls
    went on naming the subcommand a second time, nothing ever read it,
    and this docstring cited it as the precedent for the fix -- a
    sentence certifying a dead value as live, in the paragraph explaining
    why it is no longer needed. The ten are gone. ``args.command`` is
    **not**: ``add_subparsers(dest="command")`` is what argparse prints
    when no subcommand is given (*"the following arguments are required:
    command"*), so it is read, by argparse, into something a user sees.
    """
    sub = getattr(args, "_subparser", None)
    if sub is None:
        return []
    layout = getattr(args, "_layout_dests", frozenset())
    given = []
    for action in sub._actions:
        if not action.option_strings or action.dest not in layout:
            continue
        if getattr(args, action.dest, action.default) != action.default:
            given.append(action.option_strings[0])
    return sorted(given)



def _apply_auto_crop(pages, settings, args):
    """Measure the crop from the pages themselves and report what it found.

    Reported rather than applied silently, and reported as the exact
    ``--crop`` values that reproduce it. A geometry change nobody typed is
    worth saying out loud, and the numbers are the useful artifact: measure
    once, then pin them and stop rasterising the document on every run.
    """
    from deckle.core.render import auto_crop_insets

    odd, even = auto_crop_insets(pages, margin_pt=args.auto_crop_margin)
    if odd is None and even is None:
        print(
            "note: --auto-crop found no content to measure, so nothing was "
            "cropped. A scan of blank pages, or a threshold that read the "
            "whole page as background.",
            file=sys.stderr,
        )
        return settings
    print(f"auto-crop: --crop {report._format_insets(odd)}" if odd else "auto-crop: odd pages not measured")
    if even is not None:
        print(f"auto-crop: --crop-even {report._format_insets(even)}")
    return dataclasses.replace(settings, crop_odd_pt=odd, crop_even_pt=even)



def _resolve_input(args: argparse.Namespace) -> tuple[list, LayoutSettings] | None:
    """Turn ``args.source`` into pages plus the layout to impose them with.

    :param args: parsed arguments carrying ``source`` and the layout flags.
    :returns: ``(pages, settings)``, or ``None`` when the input could not
        be read -- the error has already been reported.

    A ``.deckle`` carries its own layout, and that layout wins. It is the
    one the user set up, previewed and saved; silently overriding it from
    flag defaults would mean ``deckle-cli export project.deckle`` produced a
    different book from the one the project describes. Flags typed
    alongside a project are reported as ignored rather than quietly
    dropped -- and rather than applied, which would be worse.
    """
    if _is_project_file(args.source):
        project = _load_project_or_report(args.source)
        if project is None:
            return None
        ignored = _layout_flags_given(args)
        if ignored:
            print(
                "note: "
                + ", ".join(ignored)
                + f" ignored -- {args.source} carries its own layout.",
                file=sys.stderr,
            )
        return list(project.pages), project.layout

    pages = _load_source_or_report(args.source)
    if pages is None:
        return None
    pages = _select_pages_or_report(pages, args)
    if pages is None:
        return None
    try:
        settings = _build_layout_settings(args)
    except ValueError as exc:
        # How the paper was stated is the user's problem to fix, not a bug
        # report -- two conflicting ways to give a thickness, or pounds
        # without the grade that makes them mean anything. The messages
        # already name the remedy; only their presentation was missing.
        print(f"error: {exc}", file=sys.stderr)
        log_exception("layout_settings_rejected", exc)
        return None
    if getattr(args, "auto_crop", False):
        settings = _apply_auto_crop(pages, settings, args)
    return pages, settings



def _select_pages_or_report(pages, args: argparse.Namespace):
    """Apply ``--pages``, or print an actionable error and return ``None``.

    Applied **before** the layout, and so before ``--auto-crop``,
    deliberately: a scanner target's black calibration bar must not widen
    the measured ink extent of a book it is not part of.
    ``auto_crop_insets`` already excludes skipped pages.

    One function rather than a block in each caller, because ``export``
    and ``crop-preview`` have to exclude *the same* pages from *the same*
    measurement. ``crop-preview`` is where a person looks at what
    ``--auto-crop`` found before committing to it, so a picture drawn over
    a different set of pages than the crop was measured on is the one
    thing that command must not produce.

    :param pages: what the loader returned.
    :param args: parsed arguments; ``page_selection`` may be absent.
    :returns: the pages, with the excluded ones marked skipped, or
        ``None`` when the selection was refused.
    """
    selection = getattr(args, "page_selection", None)
    if selection is None:
        return pages
    try:
        selected = apply_page_selection(pages, keep=selection)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        log_exception("page_selection_rejected", exc)
        return None
    # `apply_page_selection` returns a plain list, which drops
    # `ImportedPages.warnings` -- and with them every mixed-DPI advisory
    # an image-directory import raised.
    pages = ImportedPages(selected, list(getattr(pages, "warnings", [])))
    if all(page.skipped for page in pages):
        print(
            "error: --pages kept no pages, so there would be nothing left",
            file=sys.stderr,
        )
        return None
    return pages



def _load_source_or_report(path: str) -> list[SourcePage] | None:
    """Load the source, or print an actionable error and return ``None``.

    Every refusal from the loader is a :class:`SourceLoadError` whose
    message already names the file and the remedy, so the CLI's job is only
    to route it to stderr and record it. Nothing else is caught here: an
    unexpected exception should still produce a traceback, because a
    traceback is a bug report and a swallowed one is not.
    """
    try:
        return _load_source(path)
    except SourceLoadError as exc:
        print(f"error: {exc}", file=sys.stderr)
        log_exception("source_load_failed", exc, path=path)
        return None



def _build_layout_settings(args: argparse.Namespace) -> LayoutSettings:
    paper = args.paper
    if getattr(args, "landscape", False):
        # Turn whatever was asked for, rather than assuming the preset came
        # out portrait: `--paper 792x612pt --landscape` must stay landscape
        # instead of being flipped back.
        short, long = sorted(paper)
        paper = (long, short)
    thickness_pt = _paper_thickness_from_args(args)
    return LayoutSettings(
        paper=paper,
        gutter_pt=args.gutter,
        binding_edge=args.binding_edge,
        margin_top_pt=args.margin_top_pt,
        margin_bottom_pt=args.margin_bottom_pt,
        margin_outer_pt=args.margin_outer_pt,
        slack_to=args.slack_to,
        # The flag is the negative because store_true cannot clear a
        # default-True field, and a store_false flag would never be reported
        # as ignored against a .deckle source.
        start_on_recto=not args.start_on_verso,
        landscape_policy=args.landscape_policy,
        fold_scheme=args.fold_scheme,
        sheets_per_signature=args.sheets_per_signature,
        blank_mode=args.blank_mode,
        sewing_stations=args.sewing_stations,
        sewing_station_positions_pt=args.sewing_station_positions_pt,
        paper_thickness_pt=thickness_pt,
        grain=args.grain,
        trim_pt=args.trim_pt,
        crop_odd_pt=args.crop,
        crop_even_pt=args.crop_even,
        signature_lengths=args.signature_lengths,
    )



def _strategy_for(settings: LayoutSettings) -> LayoutStrategy:
    """Pick the imposition strategy named by ``settings.fold_scheme``.

    ``"folio"`` is the v2 saddle-stitch path; anything else (``"none"``,
    the default) keeps the MVP one-page-per-side behavior.
    """
    if settings.fold_scheme == "folio":
        return SaddleStitchStrategy()
    return GutterShiftStrategy()



_NOT_CARD_PROJECT = object()


def _card_project_for_args(args):
    """Load a card project for card-aware CLI commands, if this is one."""
    if not _is_project_file(args.source): return _NOT_CARD_PROJECT
    project = _load_project_or_report(args.source)
    if project is None: return None
    if project.kind != "cards": return _NOT_CARD_PROJECT
    given = _layout_flags_given(args)
    if getattr(args, "page_selection", None) is not None:
        given.append("--pages")
    if getattr(args, "rule", False):
        given.append("--rule")
    unsupported = [flag for flag in given if flag != "--paper"]
    if unsupported:
        print("error: these options do not apply to card decks: " + ", ".join(unsupported), file=sys.stderr)
        return None
    if "--paper" in given:
        project = dataclasses.replace(project, layout=dataclasses.replace(project.layout, paper=args.paper))
    return project


def _card_info_data(project):
    from deckle.core.card_cuts import cut_order_summary, cut_plan
    from deckle.core.card_presets import UNVERIFIED_NOTICE
    from deckle.core.card_utilisation import card_utilisation

    deck = project.card_deck
    problems = card_output_problems(deck)
    grid = None
    try: grid = card_grid(deck.settings, project.layout.paper)
    except ValueError as exc: problems = tuple(problems) + (str(exc),)
    slot_mappings=[]
    if not problems and grid:
        try:
            plan=impose_cards(deck,project.layout.paper)
            labels={a.id:a.label for a in deck.assets}
            for sheet in plan.sheets:
                for side_name,side in (("front",sheet.front),("back",sheet.back)):
                    for slot,page in enumerate(side.pages):
                        dec=page.card
                        slot_mappings.append({"sheet":sheet.index,"side":side_name,"slot":slot,
                            "card_id":dec.card_id if dec else None,"copy_index":dec.copy_index if dec else None,
                            "front":labels.get(next((c.front.asset_id for c in deck.cards if dec and c.id==dec.card_id), "")),
                            "back":labels.get(next(((deck.shared_back if deck.back_mode=="shared" else c.back).asset_id for c in deck.cards if dec and c.id==dec.card_id and (deck.shared_back if deck.back_mode=="shared" else c.back)), ""))})
        except ValueError: pass
    data = {
        "kind": "cards", "status": "incomplete" if problems else "ready", "entry_count": len(deck.cards),
        "active_copy_count": active_card_copy_count(deck),
        "unresolved_count": sum(1 for card in deck.cards if not card.skipped and (deck.shared_back if deck.back_mode == "shared" else card.back) is None),
        "columns": grid.columns if grid else None, "rows": grid.rows if grid else None,
        "sheets": ((active_card_copy_count(deck)+grid.capacity-1)//grid.capacity) if grid and active_card_copy_count(deck) else 0,
        "problems": list(problems), "slot_mappings": slot_mappings,
    }
    if grid:
        utilisation = dataclasses.asdict(card_utilisation(
            deck.settings, project.layout.paper, copies=active_card_copy_count(deck),
        ))
        data.update({
            "utilisation": utilisation,
            "corner_guide": deck.settings.corner_guide,
            "corner_radius_pt": deck.settings.corner_radius_pt,
            "cut_count": cut_order_summary(cut_plan(deck.settings, project.layout.paper))["total"],
            "verified_on_paper": False,
        })
    else:
        data.update({"utilisation": None, "corner_guide": None, "corner_radius_pt": None,
                     "cut_count": None, "verified_on_paper": False})
    data["notice"] = UNVERIFIED_NOTICE
    return data


def active_card_copy_count(deck):
    return active_copy_count(deck)


def _cmd_card_info(args, project):
    data = _card_info_data(project)
    if not getattr(args,"json",False):
        print(f"project: {args.source}")
        print("kind: cards")
        print(f"entry count: {data['entry_count']}")
        print(f"active card copies: {data['active_copy_count']}")
        print(f"unresolved cards: {data['unresolved_count']}")
        print(f"grid: {data['columns']} x {data['rows']}" if data["columns"] else "grid: unavailable")
        print(f"sheet count: {data['sheets']}")
        if data["utilisation"] is not None:
            from deckle.core.card_utilisation import CardUtilisation, utilisation_text
            print(f"utilisation: {utilisation_text(CardUtilisation(**data['utilisation']))}")
            print(f"rotation suggested: {'yes' if data['utilisation']['suggest_rotate'] else 'no'}")
            print(f"corner guides: {data['corner_guide']}")
            print(f"cut count: {data['cut_count']}")
            print(f"note: {data['notice']}")
        print("status: incomplete" if data["problems"] else "status: ready")
        for issue in data["problems"]: print(f"problem: {issue}", file=sys.stderr)
    else:
        report._emit_json(data)
    return 0


def _cmd_export_cards(args, project):
    problems = card_output_problems(project.card_deck)
    if problems:
        print("error: " + " ".join(problems), file=sys.stderr); return 1
    try: plan = impose_cards(project.card_deck, project.layout.paper)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr); return 1
    selection=args.sheets
    if selection is not None and report._report_missing_sheets(plan,selection,len(plan.sheets)): return 1
    profile=None; back_offset=(0.0,0.0); offset_source=""; print_pass=None; side=None; rotate=False
    if args.profile is not None:
        profile=report._resolve_profile(args.profile)
        if profile is None:return 1
        back_offset=(profile.back_offset_x_pt,profile.back_offset_y_pt); offset_source=f"profile {args.profile!r}"
    if args.pass_side is not None:
        if profile is None:
            print("error: card pass export requires --profile",file=sys.stderr);return 1
        print_pass=pass_export(plan,profile,args.pass_side,selection); side=args.pass_side
        selection=print_pass.sheets; rotate=print_pass.rotate_180
    if args.back_offset is not None:back_offset=args.back_offset;offset_source="--back-offset"
    for asset in project_source_pages(project):
        problem=output_path_problem(args.output,asset.ref.path)
        if problem:print(f"error: {problem}",file=sys.stderr);return 1
    if getattr(args,"dry_run",False):
        report._report_export_dry_run(args,plan,selection,side,rotate,back_offset,offset_source,print_pass);return 0
    try:export_plan(plan,args.output,sheets=selection,rule=args.rule,side=side,rotate_180=rotate,back_offset_pt=back_offset)
    except (OSError,ValueError) as exc:print(f"error: cannot write {args.output}: {exc}",file=sys.stderr);return 1
    print(f"wrote {args.output}")
    if back_offset!=(0.0,0.0):report._report_registration(back_offset,offset_source)
    if print_pass is not None:print(print_pass.reload_instruction)
    return 0


def _cmd_info(args: argparse.Namespace) -> int:
    as_json = getattr(args, "json", False)
    card_project = _card_project_for_args(args)
    if card_project is None: return 1
    if card_project is not _NOT_CARD_PROJECT: return _cmd_card_info(args, card_project)
    with report._json_stdout(as_json):
        resolved = _resolve_input(args)
        if resolved is None:
            return 1
        pages, settings = resolved

        if not as_json:
            if _is_project_file(args.source):
                print(f"project: {args.source}")
            print(f"page count: {len(pages)}")
            sizes = sorted({(p.ref.width_pt, p.ref.height_pt) for p in pages})
            print("detected page sizes (pt):")
            for w, h in sizes:
                print(f"  {w:.2f} x {h:.2f}")

        import_warnings = list(getattr(pages, "warnings", []))
        plan = _impose_or_report(pages, settings)
        if plan is None:
            return 1

        all_warnings = import_warnings + list(plan.warnings)
        if not as_json:
            # Signature breakdown -- always printed, even under the MVP
            # (fold_scheme="none") path, where there are simply zero
            # signatures.
            blank_total = sum(sig.blank_count for sig in plan.signatures)
            print(f"signature count: {len(plan.signatures)}")
            print(f"sheet count: {len(plan.sheets)}")
            print(f"blank count: {blank_total}")

            if all_warnings:
                print("layout warnings:")
                for w in all_warnings:
                    print(f"  [{w.kind}] sheet {w.sheet_index}: {w.detail}")
            else:
                print("layout warnings: none")

    if as_json:
        report._emit_json(
            info_report(
                args.source, _source_kind(args.source), pages, plan, all_warnings
            )
        )
    return 0



def _impose_or_report(pages, settings):
    """Impose, or print why the settings cannot produce a book.

    A handful of settings can only be judged once the pages have been
    read -- ``--signatures`` that do not add up to the sheet count the
    document actually makes, a ``--trim`` deep enough that opposing cuts
    cross, a ``--crop`` that consumes the page. Each already raises a
    ``ValueError`` naming the numbers involved, but the raise happens
    inside ``impose()``, which sits outside every try block the commands
    had -- so a plain typo produced a traceback.

    That is the wrong side of the line this CLI draws: a traceback is a
    bug report, and these are the user telling Deckle to do something
    arithmetically impossible. The message was always right; only its
    presentation was wrong.

    :param pages: the source pages.
    :param settings: the layout to impose them with.
    :returns: the plan, or ``None`` when the settings cannot work -- the
        error is already on stderr.
    """
    try:
        return _strategy_for(settings).impose(pages, settings)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        log_exception("impose_failed", exc)
        return None



def _signature_sheets(plan, args: argparse.Namespace) -> list[int] | None:
    """The sheet indices ``--signature`` names, refusing what it cannot mean.

    1-based, unlike ``--sheets``, because it names the number printed on the
    schedule in front of the binder.

    :param plan: the imposed plan.
    :param args: the parsed arguments.
    :returns: the indices, or ``None`` when a message has been printed.
    """
    total = len(plan.signatures)
    if not 1 <= args.signature <= total:
        print(
            f"error: no signature {args.signature} in this document -- it has "
            f"{total}, numbered 1 to {total}.",
            file=sys.stderr,
        )
        return None
    return list(plan.signatures[args.signature - 1].sheet_indices)


def _signature_request_problem(plan, args: argparse.Namespace) -> str | None:
    """Why ``--signature``/``--split`` cannot be honoured, or ``None``.

    :param plan: the imposed plan.
    :param args: the parsed arguments.
    :returns: the refusal, without its ``error:`` prefix.
    """
    if args.signature is None and not args.split:
        return None
    if args.signature is not None and args.split:
        return (
            "give either --signature or --split, not both: one writes a chosen "
            "gathering, the other writes all of them."
        )
    if args.sheets is not None:
        chosen = "--signature" if args.signature is not None else "--split"
        return f"give either --sheets or {chosen}, not both."
    if not plan.signatures:
        return (
            "this document has no signatures -- add --fold-scheme folio, or "
            "use --sheets to pick sheets."
        )
    return None


def _split_paths(output: str, count: int) -> list[str]:
    """The file for each signature under ``--split``.

    :param output: the ``-o`` value.
    :param count: how many signatures.
    :returns: ``<stem>-sig-NN<suffix>``, zero-padded so ``ls`` sorts them.
    """
    from deckle.core.outputs import signature_split_paths

    return signature_split_paths(output, count)


def _export_split(plan, args, profile, back_offset, offset_source) -> int:
    """Write every signature to its own file.

    Every path is checked before the first is written, so a run that would
    fail on file 9 of 17 fails before file 1.

    :param plan: the imposed plan.
    :param args: the parsed arguments.
    :param profile: the printer profile, for ``--pass``.
    :param back_offset: the registration correction.
    :param offset_source: where that correction came from.
    :returns: a process exit code.
    """
    paths = _split_paths(args.output, len(plan.signatures))
    for path in paths:
        if report._report_output_problem(path, args.source):
            return 1
        # Source paths come from the resolved project pages, not its .deckle wrapper.
        for page in getattr(args, "_resolved_pages", ()):
            if not page.skipped and not is_blank_page(page) and report._report_output_problem(path, page.ref.path):
                return 1
    print_pass = None
    for path, signature in zip(paths, plan.signatures):
        selection = list(signature.sheet_indices)
        side = None
        rotate_180 = False
        if args.pass_side is not None:
            print_pass = pass_export(plan, profile, args.pass_side, selection)
            side = args.pass_side
            selection = print_pass.sheets
            rotate_180 = print_pass.rotate_180
        if getattr(args, "dry_run", False):
            report._report_export_dry_run(
                argparse.Namespace(**{**vars(args), "output": path}),
                plan, selection, side, rotate_180, back_offset, offset_source, print_pass,
            )
            continue
        try:
            export_plan(
                plan, path, sheets=selection, rule=args.rule, side=side,
                rotate_180=rotate_180, back_offset_pt=back_offset,
            )
        except OSError as exc:
            report._report_write_failure(path, exc)
            return 1
        except ValueError as exc:
            print(f"error: cannot write {path}: {exc}", file=sys.stderr)
            log_exception("export_failed", exc, path=path)
            return 1
        print(f"wrote {path}")
    if getattr(args, "dry_run", False):
        return 0
    if back_offset != (0.0, 0.0):
        report._report_registration(back_offset, offset_source)
    if print_pass is not None:
        print(print_pass.reload_instruction)
    if args.rule:
        report._report_rule(plan.paper_pt[0])
    return 0


def _cmd_export(args: argparse.Namespace) -> int:
    if report._report_output_problem(args.output, args.source):
        return 1
    card_project = _card_project_for_args(args)
    if card_project is None: return 1
    if card_project is not _NOT_CARD_PROJECT: return _cmd_export_cards(args, card_project)
    resolved = _resolve_input(args)
    if resolved is None:
        return 1
    pages, settings = resolved
    args._resolved_pages = pages

    plan = _impose_or_report(pages, settings)
    if plan is None:
        return 1
    if not plan.sheets and not getattr(args, "dry_run", False):
        print("error: nothing to print: every page is skipped or the project has no pages", file=sys.stderr)
        return 1
    for page in pages:
        if not page.skipped and not is_blank_page(page) and report._report_output_problem(args.output, page.ref.path):
            return 1
    report._emit_warnings(pages, plan)

    problem = _signature_request_problem(plan, args)
    if problem is not None:
        print(f"error: {problem}", file=sys.stderr)
        return 1

    selection = args.sheets
    if selection is not None and report._report_missing_sheets(
        plan, selection, len(plan.sheets)
    ):
        return 1
    if args.signature is not None:
        selection = _signature_sheets(plan, args)
        if selection is None:
            return 1

    side = None
    rotate_180 = False
    print_pass = None
    back_offset = (0.0, 0.0)
    offset_source = ""
    profile = None
    # Resolved whenever it is given, not only alongside `--pass`. The back
    # offset is the most expensive datum in the project -- it comes from
    # printing a target, measuring it by hand and reprinting when the
    # numbers are wrong -- and it was being parsed and then dropped on the
    # floor for anyone who asked for a profile without also asking for a
    # single pass. B22.
    if args.profile is not None:
        profile = report._resolve_profile(args.profile)
        if profile is None:
            return 1
        back_offset = (profile.back_offset_x_pt, profile.back_offset_y_pt)
        offset_source = f"profile {args.profile!r}"
    if args.pass_side is not None:
        if profile is None:
            print(
                f"error: --pass {args.pass_side} needs --profile, because "
                "neither the sheet order nor the half turn has a safe "
                "default -- guessing wrong prints every back onto the wrong "
                "front. Built-in profiles: "
                f"{', '.join(sorted(BUILTIN_PRESETS))}",
                file=sys.stderr,
            )
            return 1
        print_pass = pass_export(plan, profile, args.pass_side, selection)
        side = args.pass_side
        selection = print_pass.sheets
        rotate_180 = print_pass.rotate_180

    if args.back_offset is not None:
        back_offset = args.back_offset
        offset_source = "--back-offset"

    if args.split:
        return _export_split(plan, args, profile, back_offset, offset_source)

    if getattr(args, "dry_run", False):
        report._report_export_dry_run(
            args, plan, selection, side, rotate_180, back_offset,
            offset_source, print_pass,
        )
        log_event("export_dry_run", path=args.output, sheets=len(plan.sheets))
        return 0

    try:
        export_plan(
            plan,
            args.output,
            sheets=selection,
            rule=args.rule,
            side=side,
            rotate_180=rotate_180,
            back_offset_pt=back_offset,
        )
    except OSError as exc:
        report._report_write_failure(args.output, exc)
        return 1
    except ValueError as exc:
        # A `.deckle` carries its own paper and never passes through the
        # flag parser, so an out-of-range sheet can still arrive here.
        # Without this it surfaces as a bare pikepdf traceback.
        print(f"error: cannot write {args.output}: {exc}", file=sys.stderr)
        log_exception("export_failed", exc, path=args.output)
        return 1
    print(f"wrote {args.output}")
    if back_offset != (0.0, 0.0):
        report._report_registration(back_offset, offset_source)
    if print_pass is not None:
        print(print_pass.reload_instruction)
    if args.rule:
        report._report_rule(plan.paper_pt[0])
    return 0



def _cmd_impose(args: argparse.Namespace) -> int:
    if report._report_output_problem(args.output, args.source):
        return 1
    card_project = _card_project_for_args(args)
    if card_project is None: return 1
    if card_project is not _NOT_CARD_PROJECT:
        try: plan = impose_cards(card_project.card_deck, card_project.layout.paper)
        except ValueError as exc:
            print(f"error: {exc}",file=sys.stderr); return 1
        if getattr(args,"dry_run",False):
            print(f"dry run: would write {args.output}\n  cards: {active_copy_count(card_project.card_deck)}\n  sheets: {len(plan.sheets)}\nnothing was written.");return 0
        for source in project_source_pages(card_project):
            problem=output_path_problem(args.output,source.ref.path)
            if problem:print(f"error: {problem}",file=sys.stderr);return 1
        try: save_project(dataclasses.replace(card_project, printer=args.printer or card_project.printer),args.output)
        except OSError as exc: report._report_write_failure(args.output,exc);return 1
        print(f"wrote {args.output}");return 0
    resolved = _resolve_input(args)
    if resolved is None:
        return 1
    pages, settings = resolved
    args._resolved_pages = pages

    plan = _impose_or_report(pages, settings)
    if plan is None:
        return 1
    if not plan.sheets and not getattr(args, "dry_run", False):
        print("error: nothing to print: every page is skipped or the project has no pages", file=sys.stderr)
        return 1
    for page in pages:
        if not page.skipped and not is_blank_page(page) and report._report_output_problem(args.output, page.ref.path):
            return 1
    report._emit_warnings(pages, plan)

    if getattr(args, "dry_run", False):
        width, height = plan.paper_pt
        skipped = sum(1 for page in pages if page.skipped)
        print(f"dry run: would write {args.output}")
        print(
            f"  pages: {len(pages)}"
            + (f" ({skipped} skipped)" if skipped else "")
        )
        print(f"  paper: {width:g} x {height:g}pt")
        print(f"  sheets: {len(plan.sheets)}")
        print(
            f"  fold scheme: {settings.fold_scheme}"
            + (
                f", {settings.sheets_per_signature} sheet(s) per signature"
                if settings.fold_scheme != "none"
                else ""
            )
        )
        if args.printer:
            print(f"  printer recorded: {args.printer}")
        print("nothing was written.")
        log_event("impose_dry_run", path=args.output, sheets=len(plan.sheets))
        return 0

    project = Project(pages=list(pages), layout=settings, printer=args.printer)
    try:
        save_project(project, args.output)
    except OSError as exc:
        report._report_write_failure(args.output, exc)
        return 1
    print(f"wrote {args.output}")
    return 0



def _cmd_schedule(args: argparse.Namespace) -> int:
    """Print the binding schedule for a source document.

    :param args: parsed arguments.
    :returns: a process exit code.

    Goes to stdout by default so it can be piped or redirected; ``-o``
    writes a file. Layout warnings still go to stderr, so a redirected
    schedule stays clean while the warnings remain visible in the terminal.

    ``--json`` swaps the bench sheet for the machine-readable report, in
    whichever destination was chosen. It applies to ``-o`` too rather than
    only to stdout: the flag says what the schedule *is*, not where it
    goes, and a ``--json -o`` that quietly wrote prose would be the worse
    of the two possible surprises.
    """
    as_json = getattr(args, "json", False)
    with report._json_stdout(as_json):
        card_project = _card_project_for_args(args)
        if card_project is None: return 1
        if card_project is not _NOT_CARD_PROJECT:
            print("error: binding schedules are not available for card decks", file=sys.stderr); return 1
        # Before the source is loaded: `_resolve_input` hashes the document,
        # and a bad output path is knowable before that starts.
        if args.output is not None and report._report_output_problem(
            args.output, args.source
        ):
            return 1

        resolved = _resolve_input(args)
        if resolved is None:
            return 1
        pages, settings = resolved

        plan = _impose_or_report(pages, settings)
        if plan is None:
            return 1
        report._emit_warnings(pages, plan)

        schedule = build_schedule(plan, settings)

    if as_json:
        document = schedule_report(args.source, schedule)
        if args.output is None:
            report._emit_json(document)
            return 0
        text = json.dumps(document, indent=2) + "\n"
    else:
        text = format_schedule_text(schedule, os.path.basename(args.source))

    if args.output is None:
        print(text, end="")
        return 0

    try:
        # Atomic, so a failed write leaves the previous schedule intact --
        # the same guarantee `export` already gives for a PDF. Two commands
        # of one program writing a file the user named should not differ on
        # whether a full disk destroys what was there.
        write_text_atomic(args.output, text)
    except OSError as exc:
        print(f"error: {describe_write_failure(args.output, exc)}", file=sys.stderr)
        log_exception("output_write_failed", exc, path=args.output)
        return 1
    print(f"wrote {args.output}")
    return 0



def _cmd_crop_preview(args: argparse.Namespace) -> int:
    """Write a composite of every page, with the proposed crop drawn on it."""
    from PIL import Image

    from deckle.core.render import auto_crop_insets, composite_pages

    if report._report_output_problem(args.output, args.source):
        return 1
    pages = _load_source_or_report(args.source)
    if pages is None:
        return 1
    # Before the measurement, not after: the same order `_resolve_input`
    # uses, and the reason `crop-preview` needed `--pages` at all.
    pages = _select_pages_or_report(pages, args)
    if pages is None:
        return 1

    crop = args.crop
    if args.auto_crop:
        # The rectangle has to be measured over exactly the pages the
        # picture shows. Measuring odd and even separately -- the
        # default, and right when cropping -- and then drawing the odd
        # answer over a composite of every page produces a confidently
        # wrong picture: it shows the even pages' ink beside a
        # rectangle never measured against it, so a crop that clips
        # them looks safe.
        odd, even = auto_crop_insets(
            pages,
            margin_pt=args.auto_crop_margin,
            split_parity=args.parity is not None,
        )
        crop = even if args.parity == "even" else odd
        if crop is None:
            print(
                "note: --auto-crop found no content to measure, so no crop "
                "is drawn.",
                file=sys.stderr,
            )
        else:
            print(f"auto-crop: --crop {report._format_insets(crop)}")

    try:
        composite = composite_pages(
            pages, dpi=args.dpi, parity=args.parity, crop_pt=crop
        )
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        log_exception("composite_failed", exc)
        return 1

    image = Image.frombytes(
        "RGBA", (composite.width, composite.height), composite.rgba
    )
    try:
        # Written beside the target and renamed, so an encoder that fails
        # partway leaves the previous overlay rather than a truncated PNG.
        with atomic_output(args.output) as scratch:
            image.save(scratch)
    except (OSError, ValueError) as exc:
        report._report_write_failure(args.output, exc)
        return 1

    counted = sum(1 for page in pages if not page.skipped)
    which = f" ({args.parity})" if args.parity else ""
    print(f"wrote {args.output} -- {counted} page(s) superimposed{which}")
    print(
        "Every page's ink in one picture. Anything outside the red "
        "rectangle is what the crop would remove."
    )
    return 0



def _cmd_dummy(args: argparse.Namespace) -> int:
    """Write a numbered document for checking how an imposition folds."""
    from deckle.core.dummy import make_numbered_pdf

    if report._report_output_problem(args.output):
        return 1
    if args.pages > 10000:
        print("error: pages must be at most 10000", file=sys.stderr)
        return 1
    try:
        make_numbered_pdf(args.output, args.pages, args.page_size)
    except OSError as exc:
        report._report_write_failure(args.output, exc)
        return 1
    except ValueError as exc:
        # `make_numbered_pdf` refuses a page count below 1 with a message
        # naming the number it got -- which was reaching the user as a
        # traceback, because nothing here caught it. Same shape as the
        # three settings `_impose_or_report` was written for: the message
        # was always right, only its presentation was wrong, and asking
        # for zero pages is a user's typo rather than a bug report.
        print(f"error: {exc}", file=sys.stderr)
        log_exception("dummy_failed", exc, pages=args.pages)
        return 1
    print(f"wrote {args.output} -- {args.pages} numbered page(s)")
    print(
        "Impose it, print it on scrap, fold it, and read the numbers. An "
        "eight-page folio puts 8 and 1 on the outside of the sheet and 4 "
        "and 5 at the centre."
    )
    return 0



def _cmd_calibration_sheet(args: argparse.Namespace) -> int:
    """Write the duplex calibration sheet, one file per orientation.

    The printed half of the calibration wizard the README records as not
    built. ``PrinterProfile``'s four paper-behaviour fields -- ``flip_axis``,
    ``reverse_stack``, ``output_face``, ``feed_edge`` -- are not reported
    by any driver, and until now the only way to set them was to guess a
    built-in preset and find out on a finished book.

    **Both orientations by default, and that is not padding.** The flip
    rule inverts between portrait and landscape: a portrait sheet's
    vertical edge is its long one, a landscape sheet's is its short one.
    An operator who calibrates portrait alone and generalises gets the
    other half backwards, which is the defect the README and the GUIDE
    both carried until 2026-09-11.
    """
    from deckle.core.calibration_sheet import make_calibration_pdf

    wanted = (
        ("portrait", "landscape")
        if args.orientation == "both"
        else (args.orientation,)
    )
    targets = [(name, _pass_output_path(args.output, name)) for name in wanted]
    if args.sheets > 10000:
        print("error: sheets must be at most 10000", file=sys.stderr)
        return 1

    # Every path checked before anything is written, so a mistyped second
    # destination does not leave one orientation on disk and the other
    # not -- a half-written pair is worse than none, because the operator
    # has no way to see which half is missing.
    for _name, path in targets:
        if report._report_output_problem(path):
            return 1

    for name, path in targets:
        try:
            make_calibration_pdf(
                path, args.paper, landscape=(name == "landscape"), sheets=args.sheets
            )
        except OSError as exc:
            report._report_write_failure(path, exc)
            return 1
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            log_exception("calibration_sheet_failed", exc, sheets=args.sheets)
            return 1
        print(f"wrote {path} -- {name}, {args.sheets} sheet(s), {args.sheets * 2} faces")

    print(
        "Page 1 tells you what to do and holds the grid to fill in. Print "
        "the front pages, turn the stack over the way you normally would, "
        "print the back pages, then read the paper."
    )
    print(
        "Nothing in these files is imposed -- the pages come out in plain "
        "order, so what you observe is evidence about the printer rather "
        "than a check of Deckle against itself."
    )
    if args.orientation == "both":
        print(
            "Do both files: the rule that turns the answers into a profile "
            "inverts between portrait and landscape."
        )
    print("Then record what you found with: deckle-cli profile set NAME ...")
    # F3: the two numbers off the back's scales are already the correction,
    # sign included, so they go in as typed -- no conversion, no sign flip.
    print(
        "Question F's two numbers (X, Y) are the registration correction as "
        "read: deckle-cli profile set NAME --back-offset Xmm,Ymm"
    )
    return 0



def _cmd_profile_list(args: argparse.Namespace) -> int:
    """List every printer profile this machine can resolve.

    Saved and built-in are listed apart, and labelled, because they are
    not the same kind of thing. A saved profile came from printing a
    target and measuring it; a built-in is a generic stand-in for a
    measurement nobody has made. Presenting them as one list would let
    someone pick the stand-in believing they had the measurement -- and
    the difference is not visible until a stack of backs comes out
    upside down.
    """
    saved = saved_profiles()
    # (name, profile-or-None, path-or-None, error-or-None), saved first.
    rows: list[tuple[str, PrinterProfile | None, str | None, str | None]] = []
    for name in sorted(saved):
        try:
            rows.append((name, PrinterProfile.load(name), str(saved[name]), None))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            # Listed with its failure rather than skipped. A calibration
            # that has become unreadable is the single thing about that
            # printer its owner most needs to be told, and a listing that
            # silently omitted it would read as "you never calibrated
            # this" -- sending them to re-measure something they had
            # already measured.
            rows.append(
                (name, None, str(saved[name]), f"{type(exc).__name__}: {exc}")
            )
    builtin = [
        (name, BUILTIN_PRESETS[name], None, None)
        for name in sorted(BUILTIN_PRESETS)
        if name not in saved  # a saved profile of the same name shadows it
    ]

    if getattr(args, "json", False):
        report._emit_json(
            profile_list_report(
                [
                    profile_entry(name, profile, origin, path=path, error=error)
                    for origin, group in (("saved", rows), ("builtin", builtin))
                    for name, profile, path, error in group
                ]
            )
        )
        return 0

    if rows:
        print("saved profiles -- calibrated on this machine:")
        for name, profile, path, error in rows:
            if profile is None:
                print(f"  {name}: unreadable -- {error}")
                print(f"    {path}")
                continue
            print(f"  {name}: {report._profile_summary(profile)}")
            print(
                f"    calibrated {profile.calibrated_at or 'date not recorded'}"
                f" -- {path}"
            )
    else:
        # Not "calibrate a printer in the desktop app": there is no
        # calibration path in the app, and both README and GUIDE say the
        # wizard is not built. Sending someone to look for a screen that
        # does not exist is worse than telling them the measuring is
        # theirs to do.
        print(
            "saved profiles: none. Measure your printer with a proof sheet "
            "and record it with `deckle-cli profile set NAME --back-offset "
            "X,Y`, or start from a built-in with `deckle-cli profile set "
            "NAME --from PRESET`."
        )
    print("built-in profiles -- generic stand-ins, not measured:")
    for name, profile, _path, _error in builtin:
        print(f"  {name}: {report._profile_summary(profile)}")
    return 0



def _cmd_profile_show(args: argparse.Namespace) -> int:
    """Print one profile's stored values in full.

    A corrupt saved file is reported here rather than silently falling
    through to a built-in of the same name, which is what ``--profile``
    does on the export path. The two want opposite things: an export
    should keep working from a generic preset when a calibration cannot
    be read, while someone who typed ``profile show`` is asking about
    that file specifically and is owed the reason it did not open.
    """
    name = args.name
    saved = saved_profiles()
    profile = None
    origin = "builtin"
    path = None
    if name in saved:
        path = str(saved[name])
        origin = "saved"
        try:
            profile = PrinterProfile.load(name)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(
                f"error: {name}'s saved calibration cannot be read: {exc}. "
                f"The file is {path}. Compare it against one Deckle wrote, or "
                "delete it and calibrate again.",
                file=sys.stderr,
            )
            log_exception("profile_unreadable", exc, name=name)
            return 1
    else:
        profile = BUILTIN_PRESETS.get(name)
        if profile is None:
            print(
                f"error: no printer profile {name!r}. "
                + (
                    f"Saved: {', '.join(sorted(saved))}. "
                    if saved
                    else "Nothing is saved on this machine. "
                )
                + f"Built-in: {', '.join(sorted(BUILTIN_PRESETS))}.",
                file=sys.stderr,
            )
            return 1

    if getattr(args, "json", False):
        report._emit_json(profile_report(name, profile, origin, path=path))
        return 0

    print(f"name: {name}")
    print(
        "origin: "
        + (
            f"saved calibration ({path})"
            if origin == "saved"
            else "built-in preset -- a generic stand-in, not measured"
        )
    )
    print(f"behaviour: {report._profile_summary(profile)}")
    print(f"flip axis: {profile.flip_axis}")
    print(f"output face: {profile.output_face}")
    print(f"feed edge: {profile.feed_edge}")
    print(f"reverse stack: {'yes' if profile.reverse_stack else 'no'}")
    left, top, right, bottom = profile.imageable_area_pt
    print(
        f"imageable area (margins, pt): left {left:g}, top {top:g}, "
        f"right {right:g}, bottom {bottom:g}"
    )
    landscape = profile.landscape_imageable_area_pt
    if landscape is None:
        print("landscape imageable area: not measured -- landscape jobs use the one above")
    else:
        l_left, l_top, l_right, l_bottom = landscape
        print(
            f"landscape imageable area (margins, pt): left {l_left:g}, top {l_top:g}, "
            f"right {l_right:g}, bottom {l_bottom:g}"
        )
    print(
        f"back offset: {profile.back_offset_x_pt:+g}, "
        f"{profile.back_offset_y_pt:+g}pt -- the correction applied, not the "
        "error measured. Constant offset only, not skew or scale."
    )
    print(f"calibrated at: {profile.calibrated_at or '(never)'}")
    print(f"calibration version: {profile.calibration_version}")
    print(f"file format version: {profile.version}")
    return 0



def _profile_changes(args: argparse.Namespace) -> dict:
    """The fields ``profile set`` was actually asked to change.

    Every flag defaults to ``None`` -- including the boolean, which is why
    it is a ``BooleanOptionalAction`` rather than a ``store_true``. A
    ``store_true`` cannot distinguish "set this to false" from "do not
    touch it", and on a calibration those are very different requests.
    """
    changes: dict = {}
    for flag, field in (
        ("flip_axis", "flip_axis"),
        ("output_face", "output_face"),
        ("feed_edge", "feed_edge"),
        ("reverse_stack", "reverse_stack"),
        ("imageable_area", "imageable_area_pt"),
    ):
        value = getattr(args, flag, None)
        if value is not None:
            changes[field] = value
    if args.back_offset is not None:
        changes["back_offset_x_pt"], changes["back_offset_y_pt"] = args.back_offset
    landscape = getattr(args, "landscape_imageable_area", None)
    if landscape is not None:
        changes["landscape_imageable_area_pt"] = (
            None if landscape == values.CLEAR_LANDSCAPE_AREA else landscape
        )
    return changes



def _cmd_profile_set(args: argparse.Namespace) -> int:
    """Create or edit a saved printer profile, never silently.

    A saved profile is the most expensive data Deckle holds -- so says
    :meth:`PrinterProfile.save`'s own docstring, and it is right: a
    calibration is not derived from anything. It comes from printing a
    target, measuring it with a ruler, and reprinting when the numbers
    were wrong. Nothing else in the program costs paper to reproduce.

    So this command will not overwrite one on its own. Editing an existing
    profile prints the exact before-and-after of every field that would
    change and exits 1; ``--force`` is what applies it. That is
    deliberately a two-step: the diff turns the guard into something
    useful rather than merely obstructive, and someone who reads it and
    still wants the change is one flag away, while someone who typed the
    wrong printer name has been shown their mistake instead of losing an
    afternoon's measuring to it.

    Creating a profile requires ``--from PRESET`` because a
    :class:`PrinterProfile` has no partial form: ``flip_axis``,
    ``output_face``, ``feed_edge`` and ``reverse_stack`` all have to say
    something, and defaulting them would be Deckle guessing a printer's
    reload behaviour. That is the same guess ``--pass`` refuses to make
    without a profile, for the same reason -- getting it wrong prints
    every back onto the wrong front, and it is not visible until the
    paper is already used.
    """
    name = args.name
    changes = _profile_changes(args)

    if name in BUILTIN_PRESETS:
        print(
            f"error: {name!r} is a built-in profile name, and saving over it "
            "would hide the built-in everywhere without removing it. Give the "
            "profile your printer's own name -- that is the name --profile and "
            f"the desktop app look it up by -- and use --from {name} to start "
            "from this one.",
            file=sys.stderr,
        )
        return 1

    saved = saved_profiles()
    if name in saved:
        path = saved[name]
        if args.from_preset is not None:
            print(
                f"error: {name} already has a saved profile, so --from "
                f"{args.from_preset} has nothing to say: either it starts from "
                "the preset and discards the saved values, or it starts from "
                "the saved profile and is ignored, and there is no sensible "
                "rule for which. Drop --from to edit what is saved, or delete "
                f"{path} first to start over.",
                file=sys.stderr,
            )
            return 1
        try:
            current = PrinterProfile.load(name)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(
                f"error: {name} has a saved profile at {path} that cannot be "
                f"read ({exc}), so there is nothing to edit and no way to show "
                "you what would change. Deckle will not overwrite a "
                "calibration it cannot read -- inspect the file, and delete it "
                "if it is beyond saving.",
                file=sys.stderr,
            )
            log_exception("profile_unreadable", exc, name=name)
            return 1
        if not changes:
            print(
                f"error: nothing to change. Give at least one of --flip-axis, "
                "--output-face, --feed-edge, --reverse-stack/--no-reverse-stack, "
                "--back-offset, --imageable-area or --landscape-imageable-area.",
                file=sys.stderr,
            )
            return 1
        updated = dataclasses.replace(current, **changes)
        if updated == current:
            print(f"{name} already has those values; nothing was written.")
            return 0
        differences = [
            (field, getattr(current, field), getattr(updated, field))
            for field in changes
            if getattr(current, field) != getattr(updated, field)
        ]
        if not args.force:
            print(
                f"error: {name} has a saved calibration and these values "
                "would change:",
                file=sys.stderr,
            )
            for field, was, now in differences:
                print(f"  {field}: {was} -> {now}", file=sys.stderr)
            print(
                f"A calibration is measured by hand, not derived, so Deckle "
                f"will not overwrite one without being told to. The file is "
                f"{path} -- copy it if you want the old numbers back -- then "
                "repeat this command with --force.",
                file=sys.stderr,
            )
            return 1
        try:
            updated.save(name)
        except OSError as exc:
            report._report_write_failure(str(path), exc)
            return 1
        print(f"updated {name} -- overwrote a saved calibration.")
        for field, was, now in differences:
            print(f"  {field}: {was} -> {now}")
        # `calibrated_at` is left exactly as it was, on purpose. It records
        # when a calibration *run* measured this printer, and typing a
        # number in is not that run. Clearing it would throw away the date
        # of a measurement most of which is still standing; setting it to
        # today would claim a measurement that never happened.
        log_event("profile_set", name=name, fields=sorted(changes))
        return 0

    if args.from_preset is None:
        print(
            f"error: no saved profile called {name}, so this would create one "
            "-- and a printer profile has no partial form. Say which behaviour "
            "to start from with --from: "
            f"{', '.join(sorted(BUILTIN_PRESETS))}. Deckle will not guess a "
            "printer's reload behaviour; guessing wrong prints every back onto "
            "the wrong front.",
            file=sys.stderr,
        )
        return 1
    base = BUILTIN_PRESETS.get(args.from_preset)
    if base is None:
        print(
            f"error: no built-in profile {args.from_preset!r}. Built-in "
            f"profiles: {', '.join(sorted(BUILTIN_PRESETS))}.",
            file=sys.stderr,
        )
        return 1
    created = dataclasses.replace(base, **changes)
    try:
        created.save(name)
    except OSError as exc:
        print(f"error: cannot save profile {name}: {exc}", file=sys.stderr)
        log_exception("profile_save_failed", exc, name=name)
        return 1
    print(f"wrote profile {name}, from the built-in {args.from_preset}.")
    print(f"  {report._profile_summary(created)}")
    print(
        "note: this is a hand-set profile, not a measurement -- its "
        "calibration date is still empty. --profile now prefers it over the "
        "built-in of the same behaviour."
    )
    log_event("profile_created", name=name, base=args.from_preset)
    return 0



def _pass_output_path(output: str, side: str) -> str:
    """Where one manual-duplex pass is written, given the base name.

    ``job.pdf`` becomes ``job.front.pdf`` and ``job.back.pdf``. The side
    goes in the name rather than in a folder or a suffix number because
    the two files are handled minutes apart by a person standing at a
    printer, and "which of these is the backs" must be answerable from the
    filename alone.

    :param output: the base path the user gave.
    :param side: ``"front"`` or ``"back"``.
    :returns: the path for that pass.
    """
    root, extension = os.path.splitext(output)
    return f"{root}.{side}{extension or '.pdf'}"


def _card_pass_output_path(output: str, side: str) -> str:
    root, extension = os.path.splitext(output)
    return f"{root}-{side}s{extension or '.pdf'}"



def _cmd_print(args: argparse.Namespace) -> int:
    """Plan a manual-duplex print run, and optionally write its passes.

    **This does not send anything to a printer, and says so.** Submission
    is the one part of the print path that is not Qt-free: the pass
    planner (``deckle.core.printing``) and the resumable session
    (``deckle.core.print_session``) are pure, but ``PrintBackend`` is a
    ``Protocol`` whose only implementation is ``QtPrintBackend`` in
    ``deckle.app.backend``. Reaching it from here would make
    ``deckle.cli`` import ``deckle.app`` -- inverting the dependency the
    CLI exists to keep, and breaking the promise in this module's own
    docstring that it runs on a machine with no display libraries at all.
    See ``docs/decisions.md``.

    What is genuinely headless is everything up to the spooler, and that
    is what this does: the pass order, the half turn, the reload
    instruction, and -- with ``-o`` -- one PDF per pass with the profile's
    registration correction already applied. That is the whole manual
    duplex workflow in one command, ending at two files to send to the
    printer instead of two invocations of ``export --pass``.

    Every number comes from ``plan_passes``, never from a second ordering
    table here: one free to disagree with the desktop app about the same
    printer would make the paper wrong while both halves looked right.
    """
    as_json = getattr(args, "json", False)
    with report._json_stdout(as_json):
        resolved_profile = report._resolve_profile_origin(args.profile)
        if resolved_profile is None:
            return 1
        profile, origin = resolved_profile

        card_project = _card_project_for_args(args)
        if card_project is None: return 1
        if card_project is not _NOT_CARD_PROJECT:
            pages, settings = [], card_project.layout
            if card_output_problems(card_project.card_deck):
                print("error: " + " ".join(card_output_problems(card_project.card_deck)), file=sys.stderr); return 1
            try: plan = impose_cards(card_project.card_deck, settings.paper)
            except ValueError as exc: print(f"error: {exc}",file=sys.stderr); return 1
        else:
            resolved = _resolve_input(args)
            if resolved is None: return 1
            pages, settings = resolved
            plan = _impose_or_report(pages, settings)
            if plan is None: return 1
            report._emit_warnings(pages, plan)

        if not plan.sheets and not getattr(args, "dry_run", False):
            print("error: nothing to print: every page is skipped or the project has no pages", file=sys.stderr)
            return 1

        selection = args.sheets
        if selection is not None and report._report_missing_sheets(
            plan, selection, len(plan.sheets)
        ):
            return 1

        passes = plan_passes(plan, profile, sheets=selection)
        back_offset = (profile.back_offset_x_pt, profile.back_offset_y_pt)
        outputs: list[str | None] = [None] * len(passes)

        if args.output is not None:
            planned = [
                (_card_pass_output_path(args.output, print_pass.side) if card_project is not _NOT_CARD_PROJECT else _pass_output_path(args.output, print_pass.side))
                for print_pass in passes
            ]
            # Both destinations are checked before either is written. A
            # run that produces the fronts and then fails on the backs
            # leaves the operator holding half a job with no way to tell
            # from the directory which half.
            sources = project_source_pages(card_project) if card_project is not _NOT_CARD_PROJECT else ()
            for path in planned:
                if any(report._report_output_problem(path, asset.ref.path) for asset in sources): return 1
                if report._report_output_problem(path, args.source): return 1
                for page in pages:
                    if not page.skipped and not is_blank_page(page) and report._report_output_problem(path, page.ref.path):
                        return 1
            for print_pass, path in zip(passes, planned):
                try:
                    export_plan(
                        plan,
                        path,
                        sheets=print_pass.sheet_order,
                        side=print_pass.side,
                        rotate_180=(
                            print_pass.side == "back" and print_pass.rotate_backs
                        ),
                        back_offset_pt=back_offset,
                    )
                except OSError as exc:
                    report._report_write_failure(path, exc)
                    return 1
                except ValueError as exc:
                    print(f"error: cannot write {path}: {exc}", file=sys.stderr)
                    log_exception("export_failed", exc, path=path)
                    return 1
                outputs[print_pass.index] = path

        if not as_json:
            width, height = plan.paper_pt
            print(
                f"printer profile: {args.profile} "
                + (
                    "(saved calibration)"
                    if origin == "saved"
                    else "(built-in preset -- generic, not measured)"
                )
            )
            print(f"paper: {width:g} x {height:g}pt, {len(plan.sheets)} sheet(s)")
            if back_offset != (0.0, 0.0):
                report._report_registration(back_offset, f"profile {args.profile!r}")
            for print_pass in passes:
                turned = (
                    ", each turned 180 degrees"
                    if print_pass.side == "back" and print_pass.rotate_backs
                    else ""
                )
                print()
                print(
                    f"pass {print_pass.index + 1} of {len(passes)} -- "
                    f"{print_pass.side}s, {len(print_pass.sheet_order)} sheet(s) "
                    f"in order {report._format_sheet_list(print_pass.sheet_order)}{turned}"
                )
                print(f"  {print_pass.reload_instruction}")
                if outputs[print_pass.index] is not None:
                    print(f"  wrote {outputs[print_pass.index]}")
            print()
            print(
                "Deckle sent nothing to a printer: submission needs the Qt "
                "backend, which lives in the desktop app, and this CLI is the "
                "half that runs without a display. Send each pass above to "
                "your printer in order, doing what its reload line says in "
                "between."
            )

    if as_json:
        report._emit_json(
            print_plan_report(
                args.source, plan, settings, passes, args.profile, profile,
                origin, outputs=outputs,
            )
        )
    return 0
