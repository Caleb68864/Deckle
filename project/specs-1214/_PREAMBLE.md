# Standing rules for every Luna spec run

You implement exactly one spec (below the divider) in the Deckle repository, a git worktree at
`/home/caleb/Projects/Deckle-wt-1214` (branch `harden/2026-12-14`). You run unattended: nobody can answer questions. When
something is ambiguous, choose the smaller, safer reading, write the choice in your report, continue.

Deckle is a Python Qt desktop app and CLI for bookbinding imposition and printing. CI also runs
Python 3.11 and 3.12: write code that runs on 3.11. `deckle/core/` is Qt-free, `deckle/cli/` imports
only core (never PySide6 or `deckle.app`).

## Hard limits
- Other agents work in this directory now, on specs that own other files. Edit and create only the
  paths under "Allowed files", plus your report. Never edit or "fix" any other file. If another file
  must change, describe it in your report under "Needs from others".
- The main checkout `/home/caleb/Projects/Deckle` is read-only (uncommitted owner changes; its
  `.venv` is shared). Never write there. Work only inside `/home/caleb/Projects/Deckle-wt-1214`.
- Do not edit `docs/ROADMAP.md`, `docs/decisions.md`, `CHANGELOG.md`, `pyproject.toml`, `README.md`, `.github/`.
- No network, no installs, no git commands that write. Never read .env or token files. Tests use `tmp_path`.
- Never weaken, skip, xfail or delete an existing test. Fix your change instead.
- Every fix needs a test that FAILS on the old code and passes on the new. Write the test first,
  run it, see it fail, then fix.
- No claims about output verified on paper or a printer.
- Do not start work that belongs to another spec.

## Defaults when the spec does not say
- A bad input value is an error: `ValueError` from core (message names the value); CLI prints
  `error: ...` on stderr, exit 1, and writes no output file.
- Number-must-be-finite: reject NaN, inf, and bool.
- Name numbered tests `test_NN_<short_name>`. Quote shell globs (zsh).

## Running tests (it imports the worktree, not the main checkout)
```
cd /home/caleb/Projects/Deckle-wt-1214 && QT_QPA_PLATFORM=offscreen PYTHONPATH=/home/caleb/Projects/Deckle-wt-1214 PYTHONDONTWRITEBYTECODE=1 /home/caleb/Projects/Deckle/.venv/bin/python -m pytest <paths> -q --tb=short --no-header -p no:cacheprovider
```
Full suite: same with no paths (about 2,750 tests, ~7 minutes; run it once at the end). Known
pre-existing failure: `tests/test_run_sh.py::test_it_actually_runs_the_cli` (no .venv in worktree).
`from deckle.cli import main` returns the exit code; use `capsys`. Read PDFs with `pikepdf.open`.
A tiny source PDF: `tests/fixtures/sample.pdf` (copy it into tmp_path).

## Closing steps
Write `project/specs-1214/reports/NN.md` with headings `## Result` (`complete` only if every
acceptance line is true, else `partial`), `## Files`, `## Tests` (commands, summary lines),
`## Decisions` ("Decided by agent (owner may revisit): ..."), `## Not verified` (say: nothing was
checked on a printer). Final message: same, briefly.
