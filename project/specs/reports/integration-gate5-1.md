# Integration gate 5.1

## Result

Partial: the two reported failures are confirmed, but cannot be repaired within the permitted file set. No source or test files were changed.

## Files

- `project/specs/reports/integration-gate5-1.md` — records the gate findings.

## Tests

- Focused command: `QT_QPA_PLATFORM=offscreen PYTHONPATH=/home/caleb/Projects/Deckle-luna PYTHONDONTWRITEBYTECODE=1 /home/caleb/Projects/Deckle/.venv/bin/python -m pytest tests/test_docs_are_current.py::test_the_changelog_names_every_cli_command tests/test_settings_exposure.py::test_every_cli_flag_is_either_exposed_or_exempt -q --tb=short --no-header -p no:cacheprovider`
- Result: `2 failed in 1.39s`.
- The supplied full-suite run reports `2 failed, 3133 passed, 23 skipped, 7 warnings in 312.42s`.

## Decisions

- Decided by agent (owner may revisit): make no source/test edits because both failures require files barred by the integration instructions. Reverse by: authorize changes to `CHANGELOG.md` and `tests/test_settings_exposure.py`, then add the three command names and classify the five card flags.

## Verified facts

- The CLI command test reads `CHANGELOG.md` and reports `card-apply`, `card-cuts`, and `card-presets` absent.
- The settings exposure test computes its accepted flags from `GUI_FLAGS` and `EXEMPT` in `tests/test_settings_exposure.py`; those static lists do not include the five card flags.
- `deckle/app/views/card_layout_panel.py` currently provides controls for card preset, cut marks, corner guide, corner radius, and card rotation.
- The focused command reproduced both failures.

## Needs from others

- The integration owner must update `CHANGELOG.md` with the three CLI command names; this file is expressly prohibited here.
- The owner of `tests/test_settings_exposure.py` must add the card flags to its GUI audit (or document explicit exemptions). The card panel already exposes the relevant settings, and this test file is outside the allowed set.

## Not verified

No output was checked on paper, with a guillotine, a corner punch, or a printer.
