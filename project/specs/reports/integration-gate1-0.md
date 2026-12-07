## Result

partial: the two reported failures remain. Both require documentation edits outside this integration gate's allowed files: the README architecture list and the API docs page/toctree. No source or test change can correctly supply those documentation entries.

## Files

- `project/specs/reports/integration-gate1-0.md` (this report only)

## Tests

- Import-path proof, run from `/tmp`: `cd /tmp && PYTHONPATH=/home/caleb/Projects/Deckle-luna /home/caleb/Projects/Deckle/.venv/bin/python -c "import deckle,tests;print(deckle.__file__,tests.__file__)"` — both paths resolved under `/home/caleb/Projects/Deckle-luna/`.
- Focused command: `QT_QPA_PLATFORM=offscreen PYTHONPATH=/home/caleb/Projects/Deckle-luna PYTHONDONTWRITEBYTECODE=1 /home/caleb/Projects/Deckle/.venv/bin/python -m pytest tests/test_docs_are_current.py::test_the_readme_lists_every_core_module tests/test_docs_coverage.py::test_every_module_has_a_documentation_page -q --tb=short --no-header -p no:cacheprovider` — `2 failed in 1.81s`, same missing `card_presets` entries as the supplied full-suite output.
- Baseline full suite supplied with the task: `2 failed, 3051 passed, 23 skipped, 7 warnings in 354.91s (0:05:54)`.
- No final full-suite run: the confirmed documentation blockers are outside the allowed edit paths.

## Decisions

- Decided by agent (owner may revisit): treat the gate's explicit allowed-file list as binding, so do not edit `README.md`, `docs/api/core.card_presets.rst`, or `docs/api/core.rst`. Reverse by authorizing those documentation paths for the integration repair.
- Decided by agent (owner may revisit): make no source workaround because it cannot satisfy the tests' file-based documentation inventory and would misrepresent the docs. Reverse by making the required documentation edits within an authorized scope.

## Verified facts

- `deckle` and `tests` both import from the Deckle-luna worktree when run from `/tmp`.
- The focused failures are caused by the README architecture list omitting `card_presets` and the API docs inventory omitting `deckle.core.card_presets`.

## Needs from others

- Authorize or assign the README and API docs updates: add `card_presets` to the README's `deckle/core/` list; create `docs/api/core.card_presets.rst`; and add it to the `docs/api/core.rst` toctree.

## Not verified

No output was checked on paper, with a guillotine, a corner punch, or a printer.
