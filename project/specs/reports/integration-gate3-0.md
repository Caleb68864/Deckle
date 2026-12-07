## Result

partial — the two documentation inventory failures remain because the required documentation files are outside this integration gate's allowed files.

## Files

- `project/specs/reports/integration-gate3-0.md`

## Tests

- Focused command: `QT_QPA_PLATFORM=offscreen PYTHONPATH=/home/caleb/Projects/Deckle-luna PYTHONDONTWRITEBYTECODE=1 /home/caleb/Projects/Deckle/.venv/bin/python -m pytest tests/test_docs_are_current.py::test_the_readme_lists_every_core_module tests/test_docs_coverage.py::test_every_module_has_a_documentation_page -q --tb=short --no-header -p no:cacheprovider`
- Focused summary: `2 failed in 1.28s` (same two documentation inventory failures).
- Full suite supplied at task start: `2 failed, 3087 passed, 23 skipped, 7 warnings in 433.36s`; failures are the same two documentation inventory checks. No new full-suite run was made.
- Baseline: no independent pre-change baseline was available; task supplied the failing full-suite run.

## Decisions

- Decided by agent (owner may revisit): Do not edit README or `docs/api` because neither is in the file ownership list permitted by the integration gate; reverse by assigning these documentation paths to this repair or a follow-up owner. This is the smaller, reversible interpretation of the explicit file limit.

## Verified facts

- `README.md` architecture inventory omits `card_presets`, `card_cuts`, and `card_utilisation`.
- `docs/api/core.rst` lists `core.card_presets` but has no entries for `core.card_cuts` or `core.card_utilisation`.
- Focused checks reproduce both supplied failures.

## Needs from others

- An authorized docs owner should add the three core module names to the README architecture inventory and add `core.card_cuts` and `core.card_utilisation` API pages to `docs/api`, listing both in `docs/api/core.rst`'s toctree. These paths are outside the integration gate's allowed files.

## Not verified

- No output was checked on paper, with a guillotine, a corner punch, or a printer.
