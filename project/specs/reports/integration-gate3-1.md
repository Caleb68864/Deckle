## Result

partial — the two reported failures reproduce, but fixing them requires files outside the allowed paths. No source or documentation inventory files were changed.

## Files

- `project/specs/reports/integration-gate3-1.md` — records the reproduced failures and the required follow-up.

## Tests

- Focused command: `QT_QPA_PLATFORM=offscreen PYTHONPATH=/home/caleb/Projects/Deckle-luna PYTHONDONTWRITEBYTECODE=1 /home/caleb/Projects/Deckle/.venv/bin/python -m pytest tests/test_docs_are_current.py::test_the_readme_lists_every_core_module tests/test_docs_coverage.py::test_every_module_has_a_documentation_page -q --tb=short --no-header -p no:cacheprovider`
- Summary: `2 failed in 1.25s`; failures match the supplied full-suite output.
- Supplied full-suite baseline: `2 failed, 3087 passed, 23 skipped, 7 warnings in 391.86s`.
- No full-suite rerun: both reproduced failures require edits forbidden by this repair's allowed-path list, so a rerun would retain those known failures.
- Import proof from `/tmp`: `deckle` and `tests` both resolve under `/home/caleb/Projects/Deckle-luna/`.

## Decisions

- Decided by agent (owner may revisit): Treat the integration repair's explicit allowed-path list and the standing README prohibition as controlling, so do not edit the root README or `docs/api` pages. Reverse by authorizing those documentation paths for this repair or assigning their updates to the relevant documentation owner.

## Verified facts

- The focused tests report README modules missing: `card_cuts`, `card_presets`, and `card_utilisation`.
- The focused tests report API pages missing: `deckle.core.card_cuts` and `deckle.core.card_utilisation`.
- `docs/api/core.card_presets.rst` already exists; the failing API inventory does not report it missing.
- The requested import proof resolves both packages from this worktree.

## Needs from others

- Update the root `README.md` architecture list to name `card_cuts`, `card_presets`, and `card_utilisation`.
- Add `docs/api/core.card_cuts.rst` and `docs/api/core.card_utilisation.rst`, and list both in `docs/api/core.rst`'s toctree.

## Not verified

No output was checked on paper, with a guillotine, a corner punch, or a printer.
