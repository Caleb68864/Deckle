# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

Nothing released yet. The gutter-shift path is functional and hardened.
Saddle-stitch signature imposition is implemented but **experimental** --
see the README. The calibration wizard is built and has not yet been confirmed
against a real printer.

### Added

- **Card presets and cut aids:** presets, corner guides, utilisation, and a cut-order sheet, with the `card-presets`, `card-apply` and `card-cuts` CLI commands. Not verified on paper.

- **Linux packaging checked end to end.** `./run.sh package` built and audited a Linux
  bundle and now archives it as a tarball after the audit passes. `./run.sh doctor`
  no longer waits indefinitely on an unreachable network printer, and it reports the
  display Qt would use.

- **Save a folding dummy** (File menu): the open book's imposition with each page
  replaced by its number, ready to print on scrap and fold.

- **Save signatures as separate PDFs** (File menu): one file per gathering, named as
  `export --split` names them.

- **A separate printer border for landscape sheets (F12 §B).** Edit profile... and
  `profile set --landscape-imageable-area` take the border measured on a landscape
  sheet, which folio uses. The preview's red guide, the clipping warnings and Use
  printer margins follow it. Profiles that do not set it are unchanged on disk.

- **Keep back from the ink, in the app.** The Crop & trim tab has the margin
  `--auto-crop-margin` sets, read by *Measure crop from the ink*. Until now the
  app always measured with none.

- **A registration target you read numbers off (F3).** The calibration sheet's
  backs now carry two numbered millimetre scales, and its fronts a plain heavy
  cross. Held to a light, back towards you, the cross lands on the two numbers
  that are the registration correction. The calibration wizard's measure screen
  takes them. This has not yet been confirmed on paper.

- **Calibration wizard** — File > Calibrate a printer... writes the sheets, asks
  what you saw on each orientation, and saves a measured profile.
- **Printer profile editor** — Edit profile... in the Print dialog sets a
  printer's reload behaviour, printable border and registration offset by hand.
- **Printing part of a job** — a Sheets box in the print dialog, taking the
  `--sheets` grammar.
- **Custom paper sizes in the app** — Custom... at the end of the Paper list.
- **Read it back** — the schedule and the Signatures tab say what each gathering
  reads once folded, from the fold simulator.
- **CLI** — `--margin-top`, `--margin-bottom`, `--margin-outer`, `--slack-to`,
  `--start-on-verso`, `--landscape-policy`; `export --signature N` and `--split`;
  `--paper a3` and `--paper tabloid`.
- **Trading card sheets** — New card-deck workspace with folder-imported
  fronts, shared or individually paired backs, filename/order pairing,
  per-face rotation, copies and skips, configurable card size and sheet
  layout, black trim border with outside bleed allowance, cut marks, PDF
  preview/export, project persistence, CLI info/export, and printer-profile
  duplex passes. Physical front/back alignment has not yet been verified on
  paper.
- Project scaffold: repository layout, packaging metadata, and the core
  pure-data models (`Placement`, `SourceRef`, `SourcePage`, `OutputPage`,
  `Sheet`, `SheetPlan`, `LayoutSettings`, `LayoutWarning`, `Project`).
- **Import** — PDFs and image folders, interleaved. Natural filename order,
  EXIF orientation, DPI inference, lossless embedding via `img2pdf`.
  Metadata-only, so a 300-page PDF opens without rasterising anything.
- **Arrange** — reorder, rotate, skip, insert blanks. Snapshot undo bounded
  to 50 steps, debounced autosave, virtualised thumbnails.
- **Layout** — four independent margins (gutter/spine, fore-edge, head,
  tail) in pt/in/cm/mm, with a link toggle; `slack_to` choosing which margin
  absorbs width variation; left or right binding edge; landscape policy.
- **Preview** — rasterises the actual exported PDF. Fit-to-window, zoom
  (buttons and Ctrl+wheel), side-by-side front/back spread, and two distinct
  guides for the printer's imageable area and your content box.
- **Export** — Save PDF via pikepdf Form XObject placement, verified to emit
  pure translations with no scale drift. Bounded LRU cache for preview
  renders; batched assembly for large documents.
- **Print** — manual-duplex pass splitting, per-printer profiles, reload
  instructions, test-one-sheet, chunked submission, sheet-granular resume,
  and a session log.
- **CLI** — installed as `deckle-cli` (`deckle` is the desktop app), or
  `python -m deckle.cli`. Nine subcommands: `impose`, `export`, `info`,
  `schedule`, `crop-preview`, `dummy`, `print`, `profile` and
  `calibration-sheet`, plus `--version`. Imports only `deckle.core`, so it
  runs headlessly.
  `export` additionally takes `--sheets` (a subset, for proofs),
  `--rule` (a printed ruler to check the printer's scaling), and
  `--pass`/`--profile`/`--back-offset` for manual duplex. Every command
  accepts a saved `.deckle` as its source, whose stored layout wins over any
  layout flag typed beside it.
- **`print`** — plans a manual-duplex run without submitting anything: the
  pass order, the reload instruction between them, and optionally one PDF
  per pass. `--profile` is required, because neither the sheet order nor
  the half turn has a safe default.
- **`profile`** — `list`, `show` and `set` for the calibrated printer
  profiles on this machine. `set` will not overwrite a hand-measured
  calibration without `--force`.
- **`--json`** on `info`, `schedule`, `print` and the `profile`
  subcommands — one JSON document with stable key names instead of prose,
  with everything else moved to stderr, so a script can read the answer.
- **`--dry-run`** on `impose` and `export` — says what would be written
  (destination, paper, sheets, faces, registration) and writes nothing.
  Every check still runs, so a plan that would fail fails here rather than
  after the paper has gone through.
- `run.bat` dev launcher with a `doctor` subcommand.
- **Signature imposition (experimental)** — `--fold-scheme folio` imposes
  two-up saddle-stitch signatures with fold lines, sewing-station marks and
  per-signature printing. Marked experimental because the page *ordering* is
  hand-written arithmetic whose only real check is folding a physical dummy,
  which has not been done. The default gutter-shift path is unaffected.
- **Binding schedules** — `deckle-cli schedule`, and Save schedule on the
  Signatures tab. A printable work order derived from the imposed plan:
  gathering order per signature, which pages land on each sheet side, where
  padding blanks fall, sewing-station guidance, and a fore-edge creep
  estimate. It reads the plan the exporter used and never recomputes the
  imposition, so it cannot disagree with the PDF in your hands.
- **Diagnostic log** — `deckle.core.diagnostics`: rotating JSON Lines under
  the OS data dir, following the existing session-log conventions. Every
  path that degrades instead of failing now records why. The module is
  total: it can never raise, because a diagnostic that throws while
  reporting a problem turns a degraded app into a crashed one.
- **Actionable failures** — every I/O and malformed-input path now names
  what failed, which file, and the remedy: unavailable drive letters, output
  paths that are folders, missing parent folders, files that are not PDFs
  despite their name, corrupt and zero-page PDFs, empty image directories.
  Errors go to stderr with exit 1; stdout stays empty so it remains
  scriptable.
- **Bounded printer enumeration** — a 5-second deadline, after which the app
  proceeds as it does with no printers rather than waiting on the spooler.
- `export` and `impose` now print layout warnings to stderr. Previously only
  `info` did.

- **Paper by weight** — `deckle.core.paper` turns what is printed on the
  ream wrapper into a caliper, so nobody has to own calipers. A stock
  dropdown in the app, `--paper-weight 80gsm` (or `24lb` with
  `--paper-grade`) on the command line. Bulk varies about 10% between
  manufacturers, so the caliper is an estimate and is used only to predict
  fore-edge creep and spine width, never to place a page.
- **Signature size suggested from the paper** — how many sheets a
  gathering should hold, from the caliper and the planned trim, naming
  which constraint decided it: fore-edge creep, or a fold too thick to lie
  flat. Creep alone is not enough — 80gsm with a quarter-inch trim
  tolerates 62 sheets before creep shows, and nobody hand-sews that.
- **Crash recovery** — autosave has always been written on every edit and
  was never offered back. Reopening a project Deckle did not close cleanly
  now asks whether to recover the unsaved changes.
- **Crop, trim and explicit gatherings in the desktop app** — the last
  four layout settings that were reachable only from the command line,
  including a *Measure crop from the ink* button.

### Fixed

- Tests: fixed an intermittent crash at the end of a run (exit 134), caused by a thumbnail
  render thread outliving its test.

- An inserted blank shows in the page list as "page 2 (blank page)" rather than
  "page 2 _blank".

- Card artwork more than 14400 pixels on a side is scaled to fit a PDF page instead of
  being stored at a tenth of its real size.

- Every control in the app has a tooltip, including the crop boxes, zoom buttons, card
  list, calibration wizard and custom paper dialog.
- Pressing Enter in the Print dialog no longer opens Edit profile... (and does not start
  printing either).

- The File menu's Alt-key letters no longer clash. Alt+F then P prints, and Import PDF
  is now Alt+F then I.

- The Binding edge tooltip and `--binding-edge` help say what the setting means under
  signatures (reading direction), not only what it does to the gutter.

- An image too large for the image library to open safely is reported by name, with
  what to do, instead of ending the command with a traceback.

- The command line says a negative length is negative, rather than that it is not a number,
  and refuses an empty `-o` by name instead of reporting a device error.

- Closing the window while *Measure crop from the ink* is running stops the measurement
  instead of leaving it rasterising pages while the app shuts down.

- The page list's Rotate, Skip and Remove buttons are greyed out with nothing selected,
  and Skip range with no pages.

- A printer profile file that is not a profile (an empty list, `null`) is reported as
  unreadable instead of crashing `profile list` and the Print dialog.

- A damaged print-resume file with a mistyped field is skipped, instead of stopping the
  Print dialog from opening.

- The card layout panel has a tooltip on every control, offers centimetres like the book
  layout panel, and its labels match the rest of the app.

- The card list's Remove, Move and Rotate buttons are greyed out when they would do nothing.

- Moving through the card layout boxes without changing them no longer adds undo steps,
  clears redo, marks the project unsaved, or (in mm and inches) nudges the stored size.

- `crop-preview --dpi` takes 1 to 600 and says so, rather than passing 0 or a negative
  to the renderer for a confusing error, or a huge value that ran out of memory.
- `--sewing-stations` refuses a negative count instead of quietly dropping the marks.

- A card size so small that thousands fit on a sheet is refused with a message
  instead of freezing the app while every empty slot is planned.

- A project file missing its paper, gutter or binding edge is reported as an incomplete
  project, naming the field, instead of crashing the command line with a traceback.

- Importing the same image folder again reuses the stored PDF. The stored file's name
  depended on the time of the import, so each later import kept another full copy.
  Copies already in the store are left alone.
- Three real-window tests no longer hang CI at random. Their subprocess shared the
  suite's data directory, so an autosave left there by an earlier test opened the
  recovery prompt with nobody to answer it. The app itself did not change.

- Print-session state moved out of the temp dir, which on Linux does not survive
  the crash it is kept for. A state file that cannot be written now stops the
  run with a message rather than a traceback.
- Saving no longer makes a shared project or PDF owner-only.
- Save PDF, single-pass export, Auto-crop and opening a project no longer freeze
  the window.
- A printer turned on after launch is noticed without a restart.
- Two quick imports no longer apply in completion order, and an import running
  while a project is opened no longer announces pages that are nowhere.
- Importing no longer blocks previews while the file is hashed, and an image
  folder no longer holds every image in memory.
- A project carrying settings this build does not know now says so.
- Accepting an autosave recovery no longer asks again on the next open.

Defects found during development, each with a full write-up in
`docs/decisions.md`:

- Gutter placed on the wrong side of the verso, so switching scale modes
  looked like the binding edge flipped.
- The gutter was derived from leftover width rather than the value set, so
  asking for 0.75in silently produced 1.17in.
- Placement used two different rules per axis — anchored horizontally,
  centred vertically — making margins behave inconsistently.
- Per-page scaling reproduced a narrower cover 2.5% larger than the body.
- `imageable_area_pt` read as a rect rather than margins, yielding a 3in
  margin from a 0.25in printer border.
- Path-traversal validation refused any source outside the project
  directory, which would have broken every real project on reopen.
- Preview and thumbnail renders were never cancelled, so rapid scrubbing let
  a stale render repaint over a newer one and leaked a thread per step.
- Printer enumeration ran synchronously in `MainWindow.__init__`; with an
  unreachable network printer the Windows spooler blocks per printer, so the
  app hung on launch.
- **The default `fold_scheme="none"` path was broken** by a half-applied
  refactor: the imposer emitted bare output pages into an exporter that
  expected sides, so every export, preview and print on the default path
  raised. The test suite stayed green because the tests asserted the
  un-migrated shape.
- `_hash_plan` read an attribute that no longer existed, and recorded only
  one page per sheet side, so two different page orderings hashed
  identically.
- **Resuming a print run never checked whether the document had changed.**
  The layout fingerprint was stored and never compared, so resuming after a
  re-imposition printed the new layout's sheets at the old cursor — backs
  onto the wrong fronts, discovered only once the paper was ruined. Resume
  now refuses, and says why.
- **A non-ASCII output filename crashed Deckle after the export succeeded.**
  The PDF was written correctly, then reporting its name raised
  `UnicodeEncodeError` on the Windows console's legacy code page, producing
  a traceback and a failure exit code for a job that had worked.
- Exporting onto the source file was refused, but blamed a PDF viewer
  holding the file rather than the actual cause.
- 25 acceptance criteria described behaviour that no test asserted,
  including the front/back page-index mapping — nothing would have caught a
  transposition, the failure that ruins a manual-duplex print run.
- **`--crop` cut the wrong edge of any page a scanner had straightened.**
  A `/Rotate` flag means the stored left edge may be what you see at the
  top, and the exporter was the one layer working in stored rather than
  displayed coordinates — so it took the inset off the wrong side and
  scaled the placement from a width and height the wrong way round.
  `--auto-crop` measured in the displayed frame, so it was guaranteed to
  produce numbers that would be applied to the wrong edges.
- **A saved layout could ask for something this build cannot do, and get
  it.** `binding_edge: "middle"` is outside its declared `Literal` and
  nothing enforced it, so it imposed a book bound on the *right* — the
  opposite of the default — while `deckle-cli info` reported no warnings.
  `flip_axis: "diagonal"` planned the back pass as though the operator
  flipped about the sheet's horizontal edge, printing every back side
  upside down on any printer that flips about the vertical one.
  `page_index: -2` is a valid Python index and printed the
  second-from-last page instead.
- Every JSON store — project files, printer profiles, the recent list, the
  print session — was written by truncating the target first, so a write
  that died partway destroyed the previous copy. Worst for autosave, whose
  whole promise is surviving a killed process, and for a calibration, which
  is measured by hand and derived from nothing.
- A `.deckle` that was valid JSON but not a project object printed a
  traceback rather than a message, on a file type that may be shared.
- Print sessions hashed `time.time()` into their id, which steps ~15ms on
  Windows, so runs of one document to one printer collided and shared a
  state file — one job silently overwriting another's resume point.
- **Two render threads could take the whole app down.** pdfium's rendering
  is not thread-safe and fails as a native access violation, not an
  exception — no traceback, nothing in the log, the process simply gone.
  Scrubbing the preview reached it on its own, because both rendering
  views start a new thread without waiting for the one they just
  cancelled; so did printing, which rasterises on the GUI thread. Every
  pdfium call is now serialised.
- The same source page used twice was cropped twice — the second copy lost
  double the insets, the fourth quadruple, with the numeral on a test
  document clipped in half by the fourth.
- A print chunk that reached paper but could not be written to the session
  log threw past the print dialog, and left the resume cursor reading
  zero — so the sheets printed, the user got a traceback, and resuming
  reprinted every one of them.
- Autosave's debounce timer and its shutdown flush could write the same
  file at once, which on Windows fails the rename outright rather than
  picking a winner.
- `schedule -o` and `crop-preview -o` truncated their output before
  writing, so a failed write destroyed the previous file. `export` had
  always written to a scratch file and renamed it; now all five commands
  that take `-o` do, and all five validate the path before doing any work
  and report a write failure rather than raising it.
- The single-sheet render cache grew without limit in the system temp
  directory — 8,297 files on one development machine — because its
  in-memory bound governs what it hands back, not what a killed process
  leaves behind, and the cleanup function its own docstring told callers
  to use had no callers.
- `deckle-cli dummy --pages 0` answered a typo with a traceback, wrapping a
  message that already said exactly what was wrong.
- Resuming a print run with a negative sheet count silently reprinted one
  sheet and treated the rest of the pass as finished.
- **Every back side printed upside down on the default preset's most
  common job.** The half turn a manual-duplex back pass needs was decided
  by `profile.flip_axis == "long"` — the printer's *measured* flip
  behaviour, read as though it were the job's geometry. What the sheet
  actually needs is to turn about its **vertical** edge, which is the long
  edge on portrait paper and the short edge on landscape; `flip_axis`
  names an edge but says nothing about which one that is. The rule was
  therefore correct for landscape (folio) and exactly inverted for
  portrait (gutter shift), including for `generic_face_down_reversed`, the
  preset `resolve_profile` falls back to. `plan_passes` now compares the
  two — `flip_axis != duplex_flip_edge(paper)` — and all four combinations
  are pinned by test, in unit form and end-to-end through `deckle-cli export
  --pass back`.

### Removed

- The `scale_mode` setting. "Fill the height, then shrink until it fits" is
  the same operation as "fit", so the two modes were identical once the
  margin model existed; the only distinct behaviour was producing output
  that could not be printed.
