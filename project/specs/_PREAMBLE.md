# Standing rules for every Luna spec run

You implement exactly one spec (below the divider) in the Deckle repository, checked out
as a git worktree at `/home/caleb/Projects/Deckle-luna` (branch `luna/2026-12-07-cards`).
You run unattended: nobody can answer questions. When something is ambiguous, choose the
smaller, safer, easier-to-reverse reading, write the choice in your report, and continue.

Deckle is a Python (3.14 in the venv; CI also runs 3.11 and 3.12, so write code that runs on
3.11) Qt desktop app and CLI for bookbinding imposition and printing; it also lays out card
decks. Package `deckle/` (`core/` is Qt-free, `cli/` imports only `core/`, `app/` is Qt).

## Read first (briefly)

1. `project/specs/README.md`: file ownership, binding names, shared design. Names written
   there are binding for every spec.
2. `deckle/core/card_layout.py`, `deckle/core/cards.py`, the `Card*` classes in
   `deckle/core/models.py`, and `docs/GUIDE.md` section "Trading card sheets".
3. The files listed under "Read" in your spec.

## Hard limits

- **Other agents work in this same directory right now**, each on a spec that owns other
  files. Edit and create only the paths under "Allowed files" in your spec, plus your own
  report. Never edit, format or "fix" any other file, even if it looks wrong: its owner is
  probably mid-edit. If another file must change, describe it in your report under
  "Needs from others".
- The main checkout `/home/caleb/Projects/Deckle` has uncommitted changes that are not
  ours, and its `.venv` is shared. Treat both as **read-only**: never write, install or
  create files there. Work only inside `/home/caleb/Projects/Deckle-luna`.
- Do not edit `docs/ROADMAP.md`, `docs/decisions.md`, `CHANGELOG.md`, `pyproject.toml`,
  `README.md` or anything under `.github/` unless your spec lists it.
- No network, no package installation, no new dependencies, no git commands that write
  (no add, commit, checkout, stash, reset, branch). Reading git is fine.
- Never read `.env` or token files. No real machine paths, hostnames or tokens in code,
  tests or docs. Tests use `tmp_path`.
- Do not start work that belongs to another spec, even if it looks easy.
- Never weaken, skip, xfail or delete an existing test to make the suite pass. If an
  existing test fails because of your change, fix your change.
- On a conflict between spec text and "Allowed files" or these limits, the limits win:
  do the nearest allowed thing and say so in the report.
- **Core purity**: `deckle/core/` and `deckle/cli/` must not import PySide6 or `deckle.app`
  (`tests/test_core_purity.py`, `tests/test_cli.py` check this).
- **No physical-verification claims.** Nothing in this feature has been checked on paper,
  with a guillotine, a corner punch or a printer. Never write "verified", "tested on
  paper", "accurate", "exact fit" or "calibrated" about printed output, in code, docstrings,
  help text, UI text, docs or reports. The required wording is in README.md under
  "Unverified wording".

## When the spec does not say

Use these defaults and list each use under "Decisions" in your report:

- A bad *input value* is an **error**: `ValueError` from `core/` (message names the value),
  `error: ...` on stderr and exit code 1 from the CLI. A value only displayed gets a
  harmless default.
- Numbers that must be finite reject NaN, infinity and `bool`.
- New dataclass fields go at the end with defaults. Never rename or reorder existing ones.
- Match neighbouring style: `from __future__ import annotations`, typed signatures, short
  docstrings. Existing card code is dense; your new modules should be plain and readable.
- Name every numbered test `test_NN_<short_name>` (NN = the number in the spec) so coverage
  can be counted by name. Write **every** numbered test. If one truly cannot be written as
  described, write the nearest meaningful version and say so; "partial" is the right word
  if something is missing.
- Source anchors (file and function names) were checked when the spec was written. If one
  is not where stated, search (`grep -rn "name" deckle`) and record the real location.

## Recipes (each was run on this machine)

- Quote every shell glob (zsh). Search with `grep -rn --include='*.py' "x" deckle`.
- Run tests with exactly this form (it imports the worktree, not the main checkout, whose
  editable install the venv points at):

  ```
  cd /home/caleb/Projects/Deckle-luna && QT_QPA_PLATFORM=offscreen PYTHONPATH=/home/caleb/Projects/Deckle-luna PYTHONDONTWRITEBYTECODE=1 /home/caleb/Projects/Deckle/.venv/bin/python -m pytest <paths> -q --tb=short --no-header -p no:cacheprovider
  ```

- Proof the interpreter imports the worktree (run from `/tmp`, not from the repo):

  ```
  cd /tmp && PYTHONPATH=/home/caleb/Projects/Deckle-luna /home/caleb/Projects/Deckle/.venv/bin/python -c "import deckle,tests;print(deckle.__file__,tests.__file__)"
  ```

  Both paths must start with `/home/caleb/Projects/Deckle-luna/`; otherwise write `blocked`.
- Complete suite = the same command with no paths (about 2,900 tests, several minutes).
  Take your own baseline first and record it; do not hard-code a count. Other agents'
  files may fail briefly mid-edit: wait a minute, re-run once, and if it persists list the
  test ids under "Needs from others".
- Known baseline failure (before any spec): `tests/test_run_sh.py::test_it_actually_runs_the_cli` fails in this worktree (run.sh looks for a venv here). Baseline was 1 failed, 3023 passed, 23 skipped. It is not yours; list it as pre-existing.
- A minimal card project for CLI tests: copy `saved_deck(tmp_path)` from
  `tests/test_card_cli.py` into your own test file (do not import from that file).
  `from deckle.cli import main` returns the exit code; use `capsys` for output.
- A Qt test: `pytest.importorskip("PySide6")`, a module-scoped `QApplication.instance() or
  QApplication([])` fixture, `AppState(project, project_path=..., timer_factory=Timer)`.
  Copy the pattern at the top of `tests/test_card_workspace.py`.
- Read a PDF back in a test with `pikepdf.open(path)`; page size is
  `[float(v) for v in page.mediabox]`; page text is in `page.Contents.read_bytes()` /
  `pikepdf.Page(page).contents_coalesce()` and then `page.Contents.read_bytes()`.

## Closing steps (every spec)

1. Focused tests pass. Full suite run once; record the baseline and final summary lines.
2. Write `project/specs/reports/NN.md` (NN = your spec number) with headings:
   `## Result` (`complete` only if every Acceptance line is true, else `partial` and what
   is missing), `## Files`, `## Tests` (exact commands, summary lines, baseline),
   `## Decisions` (each as `Decided by agent (owner may revisit): <choice>. Reverse by:
   <how>.`), `## Verified facts` (confirmed by running; else "none"), `## Needs from
   others`, `## Not verified` (must say: no output was checked on paper, with a guillotine,
   a corner punch, or a printer).
3. Final message: the same, briefly. "Not done" is an acceptable and required answer when
   true. An independent runner re-runs your `Verify:` paths and the full suite.
