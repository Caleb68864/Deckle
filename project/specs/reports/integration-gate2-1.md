## Result

partial — the reported full-suite failure is caused by `README.md` omitting the new `card_presets` core module from its architecture inventory. The smallest fix is to add `card_presets` to that list. The integration repair permits edits only to the listed feature-owned files and explicitly excludes `README.md`, so the failure cannot be repaired within the authorized paths.

## Files

- `project/specs/reports/integration-gate2-1.md` — recorded the cause and the path limitation.

## Tests

- Focused command: `QT_QPA_PLATFORM=offscreen PYTHONPATH=/home/caleb/Projects/Deckle-luna PYTHONDONTWRITEBYTECODE=1 /home/caleb/Projects/Deckle/.venv/bin/python -m pytest tests/test_docs_are_current.py::test_the_readme_lists_every_core_module -q --tb=short --no-header -p no:cacheprovider`
- Focused result: `1 failed in 1.06s`; missing README inventory entry is `card_presets`.
- Full suite: the supplied run reports `1 failed, 3064 passed, 23 skipped, 7 warnings in 333.34s`; failure is `tests/test_docs_are_current.py::test_the_readme_lists_every_core_module`.
- Baseline: not run for this integration repair; the supplied failure is after the specs landed.

## Decisions

- Decided by agent (owner may revisit): leave `README.md` unchanged because it is outside the explicitly allowed integration-repair paths. Reverse by: authorize the README architecture-list edit, then add `card_presets` to the existing core module list.

## Verified facts

- Confirmed by running the focused test: README module inventory misses `card_presets`.
- The failure does not identify a behavioral defect in the feature code; it directly reports a documentation inventory mismatch.

## Needs from others

- An authorized owner must add `card_presets` to the README architecture list so the complete suite can pass.

## Not verified

No full suite rerun was performed. No output was checked on paper, with a guillotine, a corner punch, or a printer.
