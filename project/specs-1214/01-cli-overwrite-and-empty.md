Depends: none
Locks: commands
Verify: tests/test_cli_overwrite_sources.py
Requires: tests/test_cli_overwrite_sources.py

# 01 - CLI: never overwrite a project's source PDF; refuse zero-sheet output; unbounded counts

## Allowed files
Edit `deckle/cli/commands.py` only. Create `tests/test_cli_overwrite_sources.py`; report `reports/01.md`.

## Problems (all reproduced)
A. `_cmd_export`, `_cmd_impose`, `_cmd_print` (book projects) check `-o` only against `args.source` (the `.deckle`).
`deckle-cli export p.deckle -o a.pdf`, where `p.deckle` references `a.pdf`, rewrites `a.pdf`. The card paths
already do the right thing (see `_cmd_export_cards`, `output_path_problem(args.output, asset.ref.path)`); the GUI
does it in `deckle/app/exporting.py`. Fix: after the project's pages are known, for every non-blank page
(`is_blank_page`) call `output_path_problem(out, page.ref.path)` and report like the existing message path does.
Apply to `-o`, every `--split` output path and the `--pass` output path in those commands (find them; some are
already checked against args.source via `report._report_output_problem(path, args.source)`).
B. A project that imposes to zero sheets (`"pages": []` or every page `skipped: true`) exports a 0-page PDF, exit 0.
Fix: in `export`, `impose` and `print` (real runs, not `--dry-run`), if the plan has no sheets print
`error: nothing to print: every page is skipped or the project has no pages` and return 1, writing no file.
C. `dummy --pages N` and `calibration-sheet --sheets N` take any integer (`--pages 100000000` runs for minutes,
`--sheets 100000000` raises MemoryError). Fix: refuse values above 10000 with `error: ... must be at most 10000`
(exit 1, no file), and values below 1 as they already are.
D. `_cmd_card_cuts` (about line 166-185) tells a non-card project "card-apply works on card projects"; the message
must say `card-cuts`. Check how the text is built and fix only that command's wording.

## Tests (`tests/test_cli_overwrite_sources.py`)
1. `test_01_export_refuses_source_pdf`: build a book `.deckle` from a tmp copy of sample.pdf (use the CLI
`impose`/`new` path or `deckle.core.project_io` helpers as other tests do; grep tests for how), run
`main(["export", proj, "-o", src_pdf])`: exit != 0, source bytes unchanged.
2. `test_02_impose_refuses_source_pdf`: same for `impose`.
3. `test_03_export_split_refuses_source_pdf`: a `--split` path equal to a source is refused (skip with a note if
`--split` takes a different form; read `--help`).
4. `test_04_all_skipped_refused`: all pages skipped -> exit 1, no output file. Also empty pages list.
5. `test_05_dummy_pages_bounded`, `test_06_calibration_sheets_bounded`: 100000000 -> exit 1, no file, fast.
6. `test_07_card_cuts_message_names_command`: `card-cuts` on a book project: stderr contains `card-cuts`.
7. `test_08_normal_export_still_works`: ordinary export to a fresh path exits 0 with a PDF.

## Acceptance
All tests pass; tests 01,02,04,05,06,07 demonstrably fail on the old code; full suite no new failures.
