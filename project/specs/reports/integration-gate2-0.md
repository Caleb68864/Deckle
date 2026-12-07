## Result

partial. Added the missing API page for `deckle.core.card_presets` and listed it in the core API toctree. The README architecture inventory still omits `card_presets`; the standing rules prohibit editing `README.md`, so that acceptance issue remains.

## Files

- `docs/api/core.card_presets.rst` — new module page.
- `docs/api/core.rst` — added the new page to the toctree.

## Tests

- Focused: `QT_QPA_PLATFORM=offscreen PYTHONPATH=/home/caleb/Projects/Deckle-luna PYTHONDONTWRITEBYTECODE=1 /home/caleb/Projects/Deckle/.venv/bin/python -m pytest tests/test_docs_are_current.py tests/test_docs_coverage.py -q --tb=short --no-header -p no:cacheprovider` — 1 failed, 19 passed. Remaining failure: README architecture inventory.
- Full suite: `QT_QPA_PLATFORM=offscreen PYTHONPATH=/home/caleb/Projects/Deckle-luna PYTHONDONTWRITEBYTECODE=1 /home/caleb/Projects/Deckle/.venv/bin/python -m pytest -q --tb=short --no-header -p no:cacheprovider` — 1 failed, 3064 passed, 23 skipped, 7 warnings in 211.52s. Remaining failure: `tests/test_docs_are_current.py::test_the_readme_lists_every_core_module`.
- Supplied pre-repair integration run baseline: 2 failed, 3063 passed, 23 skipped, 7 warnings in 231.65s. Failures were the README module inventory and missing API page.

## Decisions

- Decided by agent (owner may revisit): Keep the result partial because the explicit standing restriction on `README.md` overrides the integration repair request; repair the API docs that were editable. Reverse by: restore the two API docs changes and resolve the README restriction with its owner.

## Verified facts

- The full suite now passes the generated API documentation build and module coverage checks; only the README inventory assertion remains.

## Needs from others

- Update the README architecture list to include `card_presets` when an authorized owner can edit `README.md`.

## Not verified

No output was checked on paper, with a guillotine, a corner punch, or a printer.
